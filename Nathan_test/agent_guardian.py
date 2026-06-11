#!/usr/bin/env python3
"""
agent_guardian.py  —  Headless Agent Guardian Engine
=====================================================
Runs silently in the background, executing scheduled Gemini tasks
and watching over the main agent process.

NO UI. NO tkinter. Safe to run as a windowless subprocess.

Modes
-----
  python agent_guardian.py               # same as --headless
  python agent_guardian.py --headless    # explicit headless
  pythonw agent_guardian.py --headless   # Windows: truly invisible

IPC (when companion UI is also running)
---------------------------------------
  guardian_status.json  — written every 5 s  (UI reads this)
  guardian_cmd.json     — UI writes commands, guardian polls & executes

Can also be imported as a module by agent_companion_ui.py for
integrated (single-process) operation — all public functions and
globals are available after import.

Place in the same folder as agent_ui_w_voice_models.py & python_agent.py.
"""
from __future__ import annotations
import io, json, os, queue, re, sqlite3, subprocess, sys
import threading, time, datetime
from pathlib import Path

# ── Self-bootstrap ─────────────────────────────────────────────────────────
def _bootstrap():
    need = []
    for mod, pkg in [("psutil", "psutil"), ("schedule", "schedule")]:
        try:
            __import__(mod)
        except ImportError:
            need.append(pkg)
    try:
        from google import genai  # noqa
    except ImportError:
        need.append("google-genai")
    if need:
        print(f"[guardian] Installing: {', '.join(need)} …")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--quiet", *need],
            check=True,
        )

_bootstrap()

import psutil, schedule                  # noqa: E402
from google import genai                 # noqa: E402
from google.genai import types as gt    # noqa: E402

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# ── Paths ───────────────────────────────────────────────────────────────────
AGENT_DIR     = Path(__file__).resolve().parent
HEARTBEAT_MD  = AGENT_DIR / "HEARTBEAT.md"
HEARTBEAT_LOG = AGENT_DIR / "heartbeat_log.txt"
MEMORY_DB     = AGENT_DIR / "memory.db"
STATUS_FILE   = AGENT_DIR / "guardian_status.json"
CMD_FILE      = AGENT_DIR / "guardian_cmd.json"

if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

# ── Registry env loader (Windows) ───────────────────────────────────────────
def _load_env():
    if sys.platform != "win32":
        return
    try:
        import winreg
        for root, sub in [
            (winreg.HKEY_CURRENT_USER, r"Environment"),
            (winreg.HKEY_LOCAL_MACHINE,
             r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        ]:
            try:
                with winreg.OpenKey(root, sub) as k:
                    i = 0
                    while True:
                        try:
                            n, v, _ = winreg.EnumValue(k, i); i += 1
                            if n not in os.environ:
                                os.environ[n] = v
                        except OSError:
                            break
            except OSError:
                continue
    except Exception:
        pass

_load_env()

# ── Runtime config ──────────────────────────────────────────────────────────
_cfg: dict = {
    "interval_minutes": 30,
    "gemini_model":     "gemini-3.1-flash-lite-preview",
    "max_tokens":       2048,
    "main_process":     "agent_ui_w_voice_models.py",
}

# ── Log queue  (drained by UI if imported; ignored in headless) ─────────────
_log_q: "queue.Queue[tuple[str, str]]" = queue.Queue()
_last_run_str: str = "never"   # updated after each successful cycle

def _log(msg: str, level: str = "dim") -> None:
    """Write to log file AND push onto the in-process queue for the UI."""
    ts   = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    try:
        with open(HEARTBEAT_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    try:
        _log_q.put_nowait((line + "\n", level))
    except queue.Full:
        pass

# ── HEARTBEAT.md task helpers ───────────────────────────────────────────────
TYPE_RECURRING = "recurring"
TYPE_ONESHOT   = "oneshot"
TYPE_DONE      = "done"

_PREFIX = {
    TYPE_RECURRING: "- [~]",
    TYPE_ONESHOT:   "- [ ]",
    TYPE_DONE:      "- [x]",
}
TYPE_LABELS = {
    TYPE_RECURRING: "🔁 Recurring",
    TYPE_ONESHOT:   "▶  One-shot",
    TYPE_DONE:      "✓  Done",
}

def _md_lines() -> list[str]:
    if not HEARTBEAT_MD.exists():
        HEARTBEAT_MD.write_text("# Heartbeat Tasks\n", encoding="utf-8")
    return HEARTBEAT_MD.read_text(encoding="utf-8").splitlines()

def parse_tasks() -> list[dict]:
    out = []
    for i, line in enumerate(_md_lines()):
        s = line.strip()
        if   s.startswith("- [~]"): out.append({"type": TYPE_RECURRING, "text": s[5:].strip(), "line_num": i})
        elif s.startswith("- [ ]"): out.append({"type": TYPE_ONESHOT,   "text": s[5:].strip(), "line_num": i})
        elif s.startswith("- [x]"): out.append({"type": TYPE_DONE,      "text": s[5:].strip(), "line_num": i})
    return out

def add_task(text: str, tt: str) -> None:
    with open(HEARTBEAT_MD, "a", encoding="utf-8") as f:
        f.write(f"{_PREFIX[tt]} {text}\n")

def update_task(ln: int, text: str, tt: str) -> None:
    lines = _md_lines()
    if 0 <= ln < len(lines):
        lines[ln] = f"{_PREFIX[tt]} {text}"
    HEARTBEAT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

def delete_task(ln: int) -> None:
    lines = _md_lines()
    if 0 <= ln < len(lines):
        lines.pop(ln)
    HEARTBEAT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

def mark_done(ids: list[int]) -> None:
    lines = _md_lines()
    for i in sorted(ids, reverse=True):
        if 0 <= i < len(lines):
            lines[i] = lines[i].replace("- [ ]", "- [x]", 1)
    HEARTBEAT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

# ── Memory reader ────────────────────────────────────────────────────────────
def read_memories(limit: int = 50) -> list[dict]:
    if not MEMORY_DB.exists():
        return []
    try:
        con = sqlite3.connect(str(MEMORY_DB))
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT key, value, tags, hits, updated FROM memories "
            "ORDER BY hits DESC, updated DESC LIMIT ?",
            (limit,),
        ).fetchall()
        con.close()
        return [dict(r) for r in rows]
    except Exception:
        return []

# ── Tool dispatch ────────────────────────────────────────────────────────────
def _dispatch(name: str, args: dict) -> str:
    try:
        from python_agent import run_command, run_python  # type: ignore
    except ImportError:
        return "Error: python_agent.py not found."
    if name == "run_command":
        return run_command(args.get("command", ""))
    if name == "run_python":
        return run_python(args.get("code", ""))
    return f"Unknown tool: {name}"

# ── Watchdog ─────────────────────────────────────────────────────────────────
def agent_status() -> str:
    """Return 'RUNNING', 'NOT FOUND', or 'UNKNOWN'."""
    try:
        for p in psutil.process_iter(["cmdline"]):
            if any(
                _cfg["main_process"] in (a or "")
                for a in (p.info.get("cmdline") or [])
            ):
                return "RUNNING"
        return "NOT FOUND"
    except Exception:
        return "UNKNOWN"

# ── Gemini task engine ───────────────────────────────────────────────────────

def write_result_to_handoff(task_id: str, result: str):
    handoff_file = AGENT_DIR / "agent_handoff.json"
    results = {}
    
    # Use a try block to handle potential Windows file locks
    try:
        if handoff_file.exists():
            content = handoff_file.read_text(encoding="utf-8").strip()
            if content:
                results = json.loads(content)
        
        results[task_id] = {
            "result": result, 
            "ts": time.time(),
            "status": "completed"
        }
        
        handoff_file.write_text(json.dumps(results, indent=2), encoding="utf-8")
        # Add a local log so we know for SURE it wrote
        _log(f"   → Written to handoff key: {task_id}", "dim")
    except Exception as e:
        _log(f"❌ Handoff write failed: {e}", "err")


def _run_cycle() -> None:
    _log("=" * 50, "dim")
    _log("HEARTBEAT CYCLE START", "start")

    active = [t for t in parse_tasks() if t["type"] != TYPE_DONE]
    if not active:
        _log("No pending tasks.", "dim")
        _log("HEARTBEAT CYCLE COMPLETE", "ok")
        return

    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        _log("❌ GEMINI_API_KEY not set.", "err")
        return

    client   = genai.Client(api_key=key)
    status   = agent_status()
    _log(f"Main Agent: {status}  |  Tasks: {len(active)}", "dim")

    task_str = "\n".join(f"Task {t['line_num']}: {t['text']}" for t in active)
    sys_inst = (
        f"You are a System Guardian AI. Main Agent UI: {status}.\n"
        "Process #TASK_REQ entries in PENDING TASKS.\n"
        "Format your output for tools as: {\"tool\":\"run_command\",\"args\":{\"command\":\"\"}}\n"
        "After tools, write a summary. If the task has an ID, include it in your final summary text."
    )
    history: list = []
    prompt = f"PENDING TASKS:\n{task_str}"
    reply  = ""

    for _ in range(8):
        try:
            resp = client.models.generate_content(
                model=_cfg["gemini_model"],
                contents=history + [gt.Content(role="user", parts=[gt.Part(text=prompt)])],
                config=gt.GenerateContentConfig(
                    system_instruction=sys_inst,
                    max_output_tokens=_cfg["max_tokens"],
                ),
            )
            reply = resp.text.strip()
            history += [
                gt.Content(role="user",  parts=[gt.Part(text=prompt)]),
                gt.Content(role="model", parts=[gt.Part(text=reply)]),
            ]
            m = re.search(r'\{"tool"\s*:.*?\}', reply, re.DOTALL)
            if m:
                try:
                    call   = json.loads(m.group())
                    tname  = call.get("tool", "")
                    targs  = call.get("args", {})
                    _log(f"🛠  {tname}({targs})", "tool")
                    result = _dispatch(tname, targs)
                    _log(f"   → {str(result)[:240]}", "dim")
                    prompt = f"Tool result:\n{result}"
                    continue
                except Exception as e:
                    prompt = f"Tool parse error: {e}"
                    continue
            break
        except Exception as e:
            _log(f"❌ Gemini error: {e}", "err")
            return

    _log(f"✅ Summary:\n{reply}", "ok")
    # Force write to handoff
    for t in active:
        write_result_to_handoff(str(t['line_num']), reply)

    # Save results to handoff
    for t in active:
        write_result_to_handoff(str(t['line_num']), reply)

    done_ids = [t["line_num"] for t in active if t["type"] == TYPE_ONESHOT]
    if done_ids:
        mark_done(done_ids)
        _log(f"   Marked {len(done_ids)} one-shot task(s) done.", "dim")

    _log("HEARTBEAT CYCLE COMPLETE", "ok")

def _safe_cycle() -> None:
    global _last_run_str
    try:
        _run_cycle()
        _last_run_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    except Exception as e:
        _log(f"❌ Unhandled error: {e}", "err")

# ── Scheduler ────────────────────────────────────────────────────────────────
_sched_running = False
_next_run_ts   = 0.0

def _sched_loop() -> None:
    global _next_run_ts
    while _sched_running:
        schedule.run_pending()
        _poll_cmd_file()        # check for commands from UI
        if schedule.jobs:
            nxt = min(
                (j.next_run for j in schedule.jobs if j.next_run),
                default=None,
            )
            _next_run_ts = nxt.timestamp() if nxt else 0.0
        _write_status()
        time.sleep(5)

def start_scheduler() -> None:
    global _sched_running
    if _sched_running:
        return
    _sched_running = True
    schedule.clear()
    schedule.every(_cfg["interval_minutes"]).minutes.do(_safe_cycle)
    threading.Thread(target=_sched_loop, daemon=True).start()
    _log(f"▶ Guardian started — interval: {_cfg['interval_minutes']}m", "ok")
    _write_status()

def stop_scheduler() -> None:
    global _sched_running
    _sched_running = False
    schedule.clear()
    _log("⏹ Guardian stopped.", "warn")
    _write_status()

def run_once_bg() -> None:
    """Fire one cycle immediately in a background thread."""
    threading.Thread(target=_safe_cycle, daemon=True).start()

def reload_interval(mins: int) -> None:
    """Hot-reload the schedule interval without restarting."""
    _cfg["interval_minutes"] = mins
    if _sched_running:
        schedule.clear()
        schedule.every(mins).minutes.do(_safe_cycle)
    _log(f"⚙ Interval updated → {mins}m", "dim")

# ── System stats ─────────────────────────────────────────────────────────────
def get_stats() -> dict:
    cpu  = psutil.cpu_percent(interval=None)
    ram  = psutil.virtual_memory()
    try:
        disk = psutil.disk_usage("C:\\" if sys.platform == "win32" else "/")
    except Exception:
        disk = psutil.disk_usage("/")
    up_s    = time.time() - psutil.boot_time()
    h, rem  = divmod(int(up_s), 3600)
    m, _    = divmod(rem, 60)
    return {
        "cpu":      cpu,
        "ram_pct":  ram.percent,
        "ram_gb":   f"{ram.used // (1 << 30)}/{ram.total // (1 << 30)}",
        "disk_pct": disk.percent,
        "disk_free": disk.free // (1 << 30),
        "uptime":   f"{h}h {m}m",
    }

# ── IPC: Status file (written by guardian, read by UI subprocess) ────────────
def _write_status() -> None:
    """Write current runtime state to guardian_status.json."""
    try:
        status = {
            "pid":         os.getpid(),
            "running":     _sched_running,
            "next_run_ts": _next_run_ts,
            "last_run":    _last_run_str,
            "interval":    _cfg["interval_minutes"],
            "model":       _cfg["gemini_model"],
            "ts":          time.time(),            # freshness stamp
        }
        STATUS_FILE.write_text(json.dumps(status), encoding="utf-8")
    except Exception:
        pass

# ── IPC: Command file (written by UI, polled by guardian subprocess) ─────────
_last_cmd_ts: float = 0.0   # avoid re-executing the same command

def _poll_cmd_file() -> None:
    """Check guardian_cmd.json for commands written by the UI."""
    global _last_cmd_ts
    try:
        if not CMD_FILE.exists():
            return
        data   = json.loads(CMD_FILE.read_text(encoding="utf-8"))
        cmd    = data.get("cmd", "")
        cmd_ts = float(data.get("ts", 0))

        # Skip stale (>10 s old) or already-processed commands
        if not cmd or cmd_ts <= _last_cmd_ts or time.time() - cmd_ts > 10:
            return

        _last_cmd_ts = cmd_ts   # mark processed

        if cmd == "start":
            start_scheduler()
        elif cmd == "stop":
            stop_scheduler()
        elif cmd == "run_now":
            run_once_bg()
        elif cmd == "set_interval":
            try:
                reload_interval(int(data.get("value", 30)))
            except (ValueError, TypeError):
                pass
        elif cmd == "quit":
            _log("Received quit command from UI.", "warn")
            stop_scheduler()
            STATUS_FILE.unlink(missing_ok=True)
            sys.exit(0)

    except Exception:
        pass

# ── Headless entry point ─────────────────────────────────────────────────────
def run_headless() -> None:
    """
    Run the guardian with no UI.
    Logs go to heartbeat_log.txt.
    Status is written to guardian_status.json every 5 s.
    Commands are read from guardian_cmd.json.
    """
    _log("=" * 50, "dim")
    _log("Guardian started in HEADLESS mode.", "ok")
    _log(f"  PID:      {os.getpid()}", "dim")
    _log(f"  Log:      {HEARTBEAT_LOG}", "dim")
    _log(f"  Status:   {STATUS_FILE}", "dim")
    _log(f"  Commands: {CMD_FILE}", "dim")
    _log("=" * 50, "dim")

    _write_status()
    start_scheduler()

    # Run one immediate cycle on startup so the guardian isn't idle
    threading.Thread(target=_safe_cycle, daemon=True).start()

    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        pass
    finally:
        stop_scheduler()
        _write_status()
        STATUS_FILE.unlink(missing_ok=True)
        _log("Guardian shut down cleanly.", "warn")


# ── Entry ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        print("⚠️  GEMINI_API_KEY not set — task engine will fail if tasks are pending.")
    run_headless()