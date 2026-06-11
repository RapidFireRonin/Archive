#!/usr/bin/env python3
"""
heartbeat.py — OpenClaw-inspired System Guardian (New Gemini SDK)
================================================================
Upgraded to use the new 'google-genai' package.
"""
from __future__ import annotations
import os, sys, time, datetime, json, re, subprocess
from pathlib import Path

# ── Self-Repair: Auto-install missing libraries ──────────────────────────────
def _ensure_dependencies():
    try:
        from google import genai
        import psutil
        import schedule
    except ImportError:
        print("Installing dependencies (psutil, schedule, google-genai)...")
        # Install 'google-genai' (the new library) instead of 'google-generativeai'
        subprocess.run([sys.executable, "-m", "pip", "install", "psutil", "schedule", "google-genai"], check=True)

_ensure_dependencies()

import psutil
import schedule
from google import genai
from google.genai import types

# ── Windows Unicode Fix ──────────────────────────────────────────────────────
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# ── Config ───────────────────────────────────────────────────────────────────
AGENT_DIR          = Path(__file__).resolve().parent
HEARTBEAT_MD       = AGENT_DIR / "HEARTBEAT.md"
HEARTBEAT_LOG      = AGENT_DIR / "heartbeat_log.txt"
HEARTBEAT_INTERVAL = 30          # minutes between cycles
GEMINI_MODEL       = "gemini-3.1-flash-lite-preview" # Recommended modern flash model
MAX_TOKENS         = 2048
MAIN_PROCESS_NAME  = "agent_ui_w_voice_models.py" 

# ── Env ───────────────────────────────────────────────────────────────────────
def _load_env_from_registry():
    if sys.platform != "win32": return
    try:
        import winreg
        for root, sub in [(winreg.HKEY_CURRENT_USER, r"Environment"),
                          (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")]:
            try:
                with winreg.OpenKey(root, sub) as k:
                    i = 0
                    while True:
                        try:
                            n, v, _ = winreg.EnumValue(k, i); i += 1
                            if n not in os.environ: os.environ[n] = v
                        except OSError: break
            except OSError: continue
    except Exception: pass

_load_env_from_registry()

# ── Logging ───────────────────────────────────────────────────────────────────
def _log(msg: str):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(HEARTBEAT_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# ── Watchdog ──────────────────────────────────────────────────────────────────
def _check_main_agent_status() -> str:
    """Check if the main agent UI is running."""
    try:
        for proc in psutil.process_iter(['cmdline']):
            cmdline = proc.info.get('cmdline') or []
            if cmdline and any(MAIN_PROCESS_NAME in arg for arg in cmdline):
                return "RUNNING"
        return "NOT_FOUND"
    except Exception:
        return "UNKNOWN"

# ── Task Management ───────────────────────────────────────────────────────────
def _read_tasks() -> list[dict]:
    if not HEARTBEAT_MD.exists(): return []
    lines = HEARTBEAT_MD.read_text(encoding="utf-8").splitlines()
    tasks = []
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("- [ ]"): tasks.append({"id": i, "text": s[5:].strip(), "recurring": False})
        elif s.startswith("- [~]"): tasks.append({"id": i, "text": s[5:].strip(), "recurring": True})
    return tasks

def _mark_tasks_done(task_ids: list[int]):
    lines = HEARTBEAT_MD.read_text(encoding="utf-8").splitlines()
    for tid in sorted(task_ids, reverse=True):
        if 0 <= tid < len(lines):
            lines[tid] = lines[tid].replace("- [ ]", "- [x]", 1)
    HEARTBEAT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

# ── The Batch Engine ──────────────────────────────────────────────────────────
def _run_batch_cycle(tasks: list[dict]):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        _log("❌ ERROR: GEMINI_API_KEY not found.")
        return

    # New Client instantiation
    client = genai.Client(api_key=api_key)
    status = _check_main_agent_status()
    
    _log(f"System Pulse: Main Agent is {status}")
    _log(f"Processing {len(tasks)} tasks in batch...")

    task_list_str = "\n".join([f"Task {t['id']}: {t['text']}" for t in tasks])

    system_instruction = (
        "You are the OpenClaw-inspired System Guardian.\n"
        f"Current System Status: Main Agent UI is {status}.\n\n"
        "Execute all pending tasks. If a task requires checking stats, use tools.\n"
        "Output ONLY the JSON tool calls if needed, followed by a summary.\n"
        "JSON Format: {\"tool\":\"run_command\",\"args\":{\"command\":\"...\"}}"
    )

    # Use a basic list for chat history in the new SDK
    history = []
    user_prompt = f"PENDING TASKS:\n{task_list_str}"

    for _ in range(5):
        try:
            # New generation logic
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=history + [types.Content(role="user", parts=[types.Part(text=user_prompt)])],
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    max_output_tokens=MAX_TOKENS
                )
            )
            
            reply = response.text.strip()
            history.append(types.Content(role="user", parts=[types.Part(text=user_prompt)]))
            history.append(types.Content(role="model", parts=[types.Part(text=reply)]))

            tool_match = re.search(r'\{"tool".*?\}', reply, re.DOTALL)
            if tool_match:
                try:
                    call = json.loads(tool_match.group())
                    name, args = call.get("tool"), call.get("args", {})
                    _log(f"🛠 Executing: {name}")
                    
                    res = "Tool logic error."
                    sys.path.insert(0, str(AGENT_DIR))
                    try:
                        from python_agent import run_command, run_python
                        if name == "run_command": res = run_command(args.get("command", ""))
                        elif name == "run_python": res = run_python(args.get("code", ""))
                    except ImportError:
                        res = "Error: python_agent.py not found."
                    
                    user_prompt = f"Tool result:\n{res}"
                    continue
                except Exception as e:
                    user_prompt = f"Error parsing tool: {e}"
                    continue
            break 
        except Exception as e:
            _log(f"❌ Gemini API Error: {e}")
            return
    
    _log(f"✅ Summary:\n{reply}")
    
    done_ids = [t['id'] for t in tasks if not t['recurring']]
    if done_ids:
        _mark_tasks_done(done_ids)

# ── Main ──────────────────────────────────────────────────────────────────────
def run_once():
    _log("=" * 60)
    _log("HEARTBEAT CYCLE START")
    tasks = _read_tasks()
    if tasks:
        _run_batch_cycle(tasks)
    else:
        _log("No pending tasks.")
    _log("HEARTBEAT CYCLE COMPLETE")

def main():
    if "--once" in sys.argv:
        run_once()
        return

    _log("System Guardian Heartbeat Active (New Gemini SDK).")
    run_once()

    schedule.every(HEARTBEAT_INTERVAL).minutes.do(run_once)
    while True:
        schedule.run_pending()
        time.sleep(10)

if __name__ == "__main__":
    main()
