import os
import json
import re
import time
import subprocess
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, ValidationError

import anthropic
import pyautogui

# =========================
# CONFIG
# =========================

ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY")
API_TOKEN = os.getenv("RPA_TOKEN", "SUPER_SECRET_TOKEN").strip()
ALLOW_SHELL_DEFAULT = os.getenv("ALLOW_SHELL", "false").lower() == "true"
MODEL_NAME = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")

if not ANTHROPIC_KEY:
    raise RuntimeError("ANTHROPIC_API_KEY not set.")

client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.2

app = FastAPI(title="Local Claude Desktop Agent")

# =========================
# MODELS
# =========================

class Step(BaseModel):
    type: str
    text: Optional[str] = None
    keys: Optional[List[str]] = None
    key: Optional[str] = None
    command: Optional[str] = None
    duration: Optional[float] = None
    message: Optional[str] = None

class CommandRequest(BaseModel):
    task: str
    allow_shell: Optional[bool] = ALLOW_SHELL_DEFAULT

class CommandResult(BaseModel):
    success: bool
    logs: List[str]
    steps: List[Step]

# =========================
# UTILITIES
# =========================

def extract_json_array(text: str):
    try:
        return json.loads(text)
    except Exception:
        pass

    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))

    raise ValueError("Claude did not return valid JSON array.")

def run_shell(command: str):
    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True
    )
    return result.stdout, result.stderr, result.returncode

# Known apps (you can expand this)
KNOWN_APPS = {
    "chrome.exe": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "notepad.exe": "notepad.exe",
    "calc.exe": "calc.exe"
}

# =========================
# AI CALL
# =========================

def call_claude(task: str):

    system_prompt = """
You are a Windows 11 desktop automation planner.

Return ONLY a JSON array.

Each step MUST include:
- "type": one of [log, type, press, hotkey, wait, command]

Do NOT use "action".
Do NOT rename fields.


Allowed step types:
- log
- type
- press
- hotkey
- wait
- command

Rules:
- Website tasks → use: chrome.exe <url>
- MANDATORY: (use terminal primarily command) or with pyautogui keyboard hotkeys to navigate
- never use mouse
- for writing always use docs.new on chrome - typically summarize wht you did here at the end of your process as well.
- for lists always use sheet.new on chrome
- dont use file explorer
- Notepad → notepad.exe
- Do NOT include markdown
- Do NOT include explanations
- Output raw JSON only
"""

    response = client.messages.create(
        model=MODEL_NAME,
        max_tokens=2000,
        temperature=0,
        system=system_prompt,
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": task}
                ]
            }
        ],
    )

    return response.content[0].text

# =========================
# EXECUTION ENGINE
# =========================

def execute_steps(raw_steps, allow_shell: bool):
    logs = []
    success = True
    validated = []

    def log(msg):
        logs.append(f"[{datetime.utcnow().isoformat()}] {msg}")

    for raw in raw_steps:
        try:
            step = Step(**raw)
            validated.append(step)
        except ValidationError as e:
            log(f"Invalid step schema: {e}")
            success = False
            break

        if step.type == "log":
            log(step.message or "")

        elif step.type == "type":
            pyautogui.write(step.text or "")

        elif step.type == "press":
            pyautogui.press(step.key)

        elif step.type == "hotkey":
            if step.keys:
                pyautogui.hotkey(*step.keys)

        elif step.type == "wait":
            duration_ms = step.duration or 1000
            time.sleep(duration_ms / 1000.0)


        elif step.type == "command":

            cmd = (step.command or "").strip()

            if not allow_shell:
                log(f"Shell blocked: {cmd}")
                continue

            # Split executable and arguments
            parts = cmd.split(" ", 1)
            exe = parts[0]
            args = parts[1] if len(parts) > 1 else ""

            # Map known executable path (preserve arguments)
            exe_lower = exe.lower()
            if exe_lower in KNOWN_APPS:
                exe = KNOWN_APPS[exe_lower]

            final_cmd = f'"{exe}" {args}'.strip()

            try:
                stdout, stderr, code = run_shell(final_cmd)
                log(f"Executed: {final_cmd}")

                if stdout:
                    log(stdout.strip())
                if stderr:
                    log(stderr.strip())

                if code != 0:
                    success = False

            except Exception as e:
                log(f"Command failed: {e}")
                success = False

        else:
            log(f"Unknown step type: {step.type}")
            success = False

    return success, logs, validated

# =========================
# ENDPOINT
# =========================

@app.post("/run", response_model=CommandResult)
def run(req: CommandRequest, x_token: str = Header(None)):

    if x_token != API_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        print("Received task:", req.task)

        ai_output = call_claude(req.task)
        print("Claude output:", ai_output)

        raw_steps = extract_json_array(ai_output)

        success, logs, steps = execute_steps(
            raw_steps,
            req.allow_shell
        )

        return CommandResult(
            success=success,
            logs=logs,
            steps=steps
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# =========================
# LOCALHOST ONLY
# =========================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
