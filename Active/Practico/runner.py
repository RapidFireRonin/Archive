import os
import json
import time
import subprocess
from datetime import datetime
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List

# Optional AI SDK imports
try:
    import pyautogui
except ImportError:
    pyautogui = None

try:
    import anthropic
except Exception:
    anthropic = None

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

from google import genai
from google.genai import types

# PyAutoGUI config
HEADLESS = os.getenv("HEADLESS", "1") == "1"
if pyautogui and not HEADLESS:
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.3

# API Keys
GEMINI_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY") or ""
OPENAI_KEY = os.getenv("OPENAI_API_KEY") or ""

# Clients
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None
anthropic_client = anthropic.Anthropic(api_key=ANTHROPIC_KEY) if anthropic and ANTHROPIC_KEY else None
openai_client = OpenAI(api_key=OPENAI_KEY) if OpenAI and OPENAI_KEY else None

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# FastAPI setup
app = FastAPI(title="Headless RPA AI Agent")

class CommandRequest(BaseModel):
    task: str
    model: str = DEFAULT_MODEL
    provider: str = "gemini"
    allow_commands: bool = False

class CommandResult(BaseModel):
    success: bool
    logs: List[str]
    steps: List[dict]

# --- Utility Functions ---
def _extract_steps(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in ("steps", "actions", "workflow", "plan", "instructions", "tasks"):
            val = obj.get(key)
            if isinstance(val, list):
                return val
        if "type" in obj or "action" in obj:
            return [obj]
    return None

def extract_actions_from_text(text):
    try:
        data = json.loads(text)
        steps = _extract_steps(data)
        if steps:
            return steps
    except Exception:
        pass
    return [{"type": "log", "message": text}]

# --- Action Executor ---
class Action:
    def __init__(self, action_input):
        if isinstance(action_input, str):
            self.raw = {"type": "log", "message": action_input}
        else:
            self.raw = dict(action_input)
        self.type = self.raw.get("type", "log")

    def execute(self, logger, allow_shell=False):
        msg = ""
        try:
            if self.type == "log":
                msg = self.raw.get("message", "")
                logger(msg)
            elif self.type == "type" and pyautogui and not HEADLESS:
                text = self.raw.get("text", "")
                logger(f"TYPE: {text}")
                pyautogui.write(str(text), interval=0.01)
            elif self.type == "hotkey" and pyautogui and not HEADLESS:
                keys = self.raw.get("keys", [])
                logger(f"HOTKEY: {' + '.join(keys)}")
                pyautogui.hotkey(*keys)
            elif self.type == "press" and pyautogui and not HEADLESS:
                key = self.raw.get("key", "")
                logger(f"PRESS: {key}")
                pyautogui.press(key)
            elif self.type == "wait":
                duration = float(self.raw.get("duration", 1))
                logger(f"WAIT: {duration}s")
                time.sleep(duration)
            elif self.type == "command":
                cmd = self.raw.get("command", "")
                logger(f"CMD: {cmd}")
                if allow_shell:
                    subprocess.Popen(cmd, shell=True)
            else:
                logger(f"⚠️ Unknown or skipped action: {self.raw}")
            return True
        except Exception as e:
            logger(f"❌ ERROR: {e}")
            return False

# --- AI Runner ---
def run_ai_task(task, provider="gemini", model_name=DEFAULT_MODEL, allow_commands=False, logger=None):
    logs = []
    def log(msg):
        timestamp = datetime.now().strftime("%H:%M:%S")
        logs.append(f"[{timestamp}] {msg}")
        if logger:
            print(msg)

    log(f"Starting AI task: {task} ({provider}:{model_name})")
    system_instruction = "ROLE: Windows RPA Expert. Output ONLY a JSON array of steps."

    try:
        if provider == "gemini" and gemini_client:
            config = types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                response_mime_type="application/json",
                system_instruction=system_instruction,
            )
            resp = gemini_client.models.generate_content(model=model_name, contents=task, config=config)
            text = getattr(resp, "text", "")
        elif provider == "anthropic" and anthropic_client:
            resp = anthropic_client.messages.create(
                model=model_name,
                max_tokens=2000,
                temperature=0,
                system=system_instruction,
                messages=[{"role": "user", "content": task}],
            )
            text = "".join(getattr(block, "text", "") for block in getattr(resp, "content", []))
        elif provider == "openai" and openai_client:
            resp = openai_client.chat.completions.create(
                model=model_name,
                temperature=0,
                messages=[{"role": "system", "content": system_instruction}, {"role": "user", "content": task}],
            )
            text = resp.choices[0].message.content
        else:
            log(f"⚠️ No AI client available for {provider}")
            return CommandResult(success=False, logs=logs, steps=[])
    except Exception as e:
        log(f"⚠️ AI request failed: {e}")
        return CommandResult(success=False, logs=logs, steps=[])

    steps = extract_actions_from_text(text)
    if not steps:
        log("⚠️ No steps extracted from AI output.")
        return CommandResult(success=False, logs=logs, steps=[])

    log(f"✅ Extracted {len(steps)} steps.")
    success = True
    for step in steps:
        action = Action(step)
        if not action.execute(log, allow_shell=allow_commands):
            success = False
            break

    return CommandResult(success=success, logs=logs, steps=steps)

# --- FastAPI Endpoint ---
@app.post("/run", response_model=CommandResult)
def run(req: CommandRequest):
    return run_ai_task(
        task=req.task,
        provider=req.provider,
        model_name=req.model,
        allow_commands=req.allow_commands
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("runner:app", host="0.0.0.0", port=8000, reload=True)
