#!/usr/bin/env python3
"""
agent_ui_w_voice_models.py — Floating PC Agent chat UI
Supports Claude Haiku, Gemini 3.1 Flash-Lite, Groq (tool-use model).
Voice I/O via Groq Whisper + Orpheus TTS.
Dynamic tools loaded from ./tools/*.py at startup.
"""
from __future__ import annotations
import asyncio, json, os, subprocess, sys, threading, tkinter as tk, tempfile, time

os.environ["PYDANTIC_DISABLE_PLUGINS"] = "1"
os.environ["LOGFIRE_IGNORE_NO_CONFIG"] = "1"

from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog

# ── Path / env ──────────────────────────────────────────────────────────────
AGENT_DIR = Path(__file__).resolve().parent
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

def _load_env_from_registry():
    if sys.platform != "win32": return
    try:
        import winreg
        for root, sub in [
            (winreg.HKEY_CURRENT_USER, r"Environment"),
            (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        ]:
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

# ── Dependency check ────────────────────────────────────────────────────────
for _p, _pip in [("anthropic","anthropic"),("pydantic_ai","pydantic-ai"),("pyautogui","pyautogui")]:
    try: __import__(_p)
    except ImportError: sys.exit(f"❌  Run:  pip install {_pip}")

import pyautogui; pyautogui.PAUSE = 0.05

try:
    from python_agent import UV, VENV_DIR, VENV_PYTHON, install_library, run_python, run_command, keyboard, _ensure_venv
    _ensure_venv()
except ImportError as e:
    sys.exit(f"❌ Could not import python_agent.py: {e}\n   Place agent_ui.py in the same folder.")

# ── Dynamic tools loader ─────────────────────────────────────────────────────
# Drop .py files in ./tools/ with:
#   TOOL_NAME  = "my_tool"
#   TOOL_DESC  = "What this tool does"
#   TOOL_PARAMS = {"param1": "description", "param2": "description"}  # all strings
#   def execute(args: dict) -> str: ...
#
# They auto-register on all three models at startup.

TOOLS_DIR = AGENT_DIR / "tools"
TOOLS_DIR.mkdir(exist_ok=True)

_custom_tools: list[dict] = []   # [{name, desc, params, fn}, ...]

def _load_custom_tools():
    import importlib.util
    for path in sorted(TOOLS_DIR.glob("*.py")):
        try:
            spec = importlib.util.spec_from_file_location(path.stem, path)
            mod  = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            name   = getattr(mod, "TOOL_NAME",   None)
            desc   = getattr(mod, "TOOL_DESC",   "")
            params = getattr(mod, "TOOL_PARAMS", {})
            fn     = getattr(mod, "execute",     None)
            if name and fn:
                _custom_tools.append({"name": name, "desc": desc, "params": params, "fn": fn})
                print(f"  ✅ Loaded tool: {name}")
            else:
                print(f"  ⚠️  Skipped {path.name} — missing TOOL_NAME or execute()")
        except Exception as exc:
            print(f"  ❌ Error loading {path.name}: {exc}")

_load_custom_tools()

# ── Claude pydantic-ai agent ────────────────────────────────────────────────
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModel

@dataclass
class Deps: pass

_GEMINI_MODEL = "gemini-3.1-flash-lite-preview"
_CLAUDE_MODEL = "claude-haiku-4-5-20251001"
_GROQ_MODEL   = "llama-3.1-8b-instant"

MODEL_OPTIONS = ["Gemini 3.1 Flash-Lite", "Claude Haiku 4.5", "Groq Llama 3.1 8B"]

def _build_sys_prompt():
    base = (
        f"You are a Windows PC automation assistant.\n\nPERMANENT VENV: {VENV_DIR}\nPackage manager: uv\n\n"
        "Only use tools when the user asks you to perform an action on their PC. "
        "For questions, conversation, or anything that does not require PC interaction, just reply normally.\n\n"
        "When you use a tool, do NOT narrate or describe using it — just return the result concisely.\n\n"
        "Built-in tools:\n"
        "1. install_library(library) — uv pip install\n"
        "2. run_python(code)         — run Python in venv\n"
        "3. run_command(command)     — run PowerShell command\n"
        "4. keyboard(action, value)  — action=hotkey/press/type\n"
        "5. take_screenshot()        — capture screen as image\n"
        "6. remember(key, value, tags) — save info to persistent memory\n"
        "7. recall(query)            — search persistent memory\n"
        "8. list_memories()          — show all stored memories\n"
    )
    if _custom_tools:
        base += "\nCustom tools (from ./tools/):\n"
        for i, t in enumerate(_custom_tools, 9):
            param_str = ", ".join(t["params"].keys()) if t["params"] else ""
            base += f"{i}. {t['name']}({param_str}) — {t['desc']}\n"
    base += "\nBe concise. Show relevant output. Never describe tool calls — just give results."
    return base

_SYS = _build_sys_prompt()

_claude_agent: Agent[Deps, str] = Agent(AnthropicModel(_CLAUDE_MODEL), deps_type=Deps, system_prompt=_SYS)

@_claude_agent.tool_plain
def tool_install_library(library: str) -> str: return install_library(library)
@_claude_agent.tool_plain
def tool_run_python(code: str) -> str: return run_python(code)
@_claude_agent.tool_plain
def tool_run_command(command: str) -> str: return run_command(command)
@_claude_agent.tool_plain
def tool_keyboard(action: str, value: str) -> str: return keyboard(action, value)

# Register custom tools on Claude agent dynamically
def _make_claude_tool(tool_def):
    """Wrap a custom tool so pydantic-ai can call it."""
    import inspect
    params = tool_def["params"]
    fn = tool_def["fn"]

    # Build a typed wrapper function for pydantic-ai
    # All params are strings; we pass them as **kwargs dict
    if not params:
        def _wrapper() -> str:
            return fn({})
        _wrapper.__name__ = tool_def["name"]
        _wrapper.__doc__  = tool_def["desc"]
        return _wrapper
    else:
        # Build function with explicit string params
        param_names = list(params.keys())
        # Dynamically create a function signature pydantic-ai can inspect
        exec_ns = {"fn": fn, "params": param_names}
        sig = ", ".join(f"{p}: str" for p in param_names)
        body = "return fn({" + ", ".join(f'"{p}": {p}' for p in param_names) + "})"
        exec(f"def _wrapper({sig}) -> str:\n    {body}", exec_ns)
        w = exec_ns["_wrapper"]
        w.__name__ = tool_def["name"]
        w.__doc__  = tool_def["desc"]
        return w

for _td in _custom_tools:
    try:
        _claude_agent.tool_plain(_make_claude_tool(_td))
    except Exception as _e:
        print(f"  ⚠️  Could not register '{_td['name']}' on Claude agent: {_e}")

# ── Gemini client ────────────────────────────────────────────────────────────
_gemini_client = None
def _get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        try:
            from google import genai
            key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            if not key: raise RuntimeError("No GEMINI_API_KEY found.")
            _gemini_client = genai.Client(api_key=key)
        except ImportError:
            raise RuntimeError("Run: pip install google-genai")
    return _gemini_client

# ── Screenshot helper ────────────────────────────────────────────────────────
def take_screenshot(hide_win=None):
    if hide_win: hide_win.withdraw(); time.sleep(0.18)
    try: img = pyautogui.screenshot()
    finally:
        if hide_win: hide_win.deiconify()
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name)
    with open(tmp.name, "rb") as f: png = f.read()
    return png, tmp.name

# ── Shared tool dispatch ─────────────────────────────────────────────────────
def _make_dispatch(root_win=None):
    d = {
        "install_library": lambda a: install_library(a["library"]),
        "run_python":      lambda a: run_python(a["code"]),
        "run_command":     lambda a: run_command(a["command"]),
        "keyboard":        lambda a: keyboard(a["action"], a["value"]),
        "take_screenshot": lambda a: take_screenshot(root_win),
        "remember":        lambda a: mem_remember(a["key"], a["value"], a.get("tags", "")),
        "recall":          lambda a: mem_recall(a["query"]),
        "list_memories":   lambda a: mem_list(),
    }
    # Register custom tools in dispatch
    for t in _custom_tools:
        d[t["name"]] = lambda a, fn=t["fn"]: fn(a)
    return d

def _tool_log_str(name, args):
    astr = ", ".join(f"{k}={repr(v)[:40]}" for k, v in args.items())
    return f"  🔧 {name}({astr})"

# ── Persistent memory (SQLite + FTS5) ───────────────────────────────────────
import sqlite3, datetime

_MEM_DB = AGENT_DIR / "memory.db"

def _mem_conn():
    con = sqlite3.connect(_MEM_DB)
    con.row_factory = sqlite3.Row
    return con

def _init_memory():
    with _mem_conn() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS memories (
                id      INTEGER PRIMARY KEY,
                key     TEXT NOT NULL COLLATE NOCASE,
                value   TEXT NOT NULL,
                tags    TEXT NOT NULL DEFAULT '',
                created TEXT NOT NULL,
                updated TEXT NOT NULL,
                hits    INTEGER NOT NULL DEFAULT 0
            );
            CREATE UNIQUE INDEX IF NOT EXISTS memories_key ON memories(key);
            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                key, value, tags,
                content='memories',
                content_rowid='id'
            );
            CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
                INSERT INTO memories_fts(rowid, key, value, tags)
                VALUES (new.id, new.key, new.value, new.tags);
            END;
            CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, key, value, tags)
                VALUES ('delete', old.id, old.key, old.value, old.tags);
                INSERT INTO memories_fts(rowid, key, value, tags)
                VALUES (new.id, new.key, new.value, new.tags);
            END;
            CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
                INSERT INTO memories_fts(memories_fts, rowid, key, value, tags)
                VALUES ('delete', old.id, old.key, old.value, old.tags);
            END;
        """)

def mem_remember(key: str, value: str, tags: str = "") -> str:
    now = datetime.datetime.utcnow().isoformat()
    with _mem_conn() as con:
        existing = con.execute("SELECT id FROM memories WHERE key=?", (key,)).fetchone()
        if existing:
            con.execute("UPDATE memories SET value=?, tags=?, updated=? WHERE key=?",
                        (value, tags, now, key))
            return f"✅ Updated memory: '{key}'"
        else:
            con.execute("INSERT INTO memories (key, value, tags, created, updated) VALUES (?,?,?,?,?)",
                        (key, value, tags, now, now))
            return f"✅ Saved memory: '{key}'"

def mem_recall(query: str) -> str:
    with _mem_conn() as con:
        try:
            rows = con.execute("""
                SELECT m.key, m.value, m.tags, m.hits
                FROM memories_fts f
                JOIN memories m ON m.id = f.rowid
                WHERE memories_fts MATCH ?
                ORDER BY rank
                LIMIT 10
            """, (query,)).fetchall()
        except sqlite3.OperationalError:
            q = f"%{query}%"
            rows = con.execute("""
                SELECT key, value, tags, hits FROM memories
                WHERE key LIKE ? OR value LIKE ? OR tags LIKE ?
                ORDER BY hits DESC LIMIT 10
            """, (q, q, q)).fetchall()
        if not rows:
            return f"No memories found matching '{query}'."
        for r in rows:
            con.execute("UPDATE memories SET hits=hits+1 WHERE key=?", (r["key"],))
        lines = []
        for i, r in enumerate(rows, 1):
            tag_str = f" | tags: {r['tags']}" if r["tags"] else ""
            lines.append(f"[{i}] {r['key']}: {r['value']}{tag_str} (recalled {r['hits']} times)")
        return "\n".join(lines)

def mem_list() -> str:
    with _mem_conn() as con:
        rows = con.execute("""
            SELECT key, value, tags, hits, updated FROM memories
            ORDER BY hits DESC, updated DESC
        """).fetchall()
    if not rows:
        return "No memories stored yet."
    lines = []
    for i, r in enumerate(rows, 1):
        tag_str = f" | tags: {r['tags']}" if r["tags"] else ""
        lines.append(f"[{i}] {r['key']}: {r['value']}{tag_str} (recalled {r['hits']} times, updated {r['updated'][:10]})")
    return "\n".join(lines)

_init_memory()

@_claude_agent.tool_plain
def tool_remember(key: str, value: str, tags: str = "") -> str: return mem_remember(key, value, tags)
@_claude_agent.tool_plain
def tool_recall(query: str) -> str: return mem_recall(query)
@_claude_agent.tool_plain
def tool_list_memories() -> str: return mem_list()

# ── Gemini tool declarations ─────────────────────────────────────────────────
def _gemini_tools():
    from google.genai import types as gt
    def _obj(**props): return gt.Schema(type=gt.Type.OBJECT, properties=props)
    def _s(): return gt.Schema(type=gt.Type.STRING)
    decls = [
        gt.FunctionDeclaration(name="install_library", description="uv pip install a library.",
            parameters=_obj(library=_s())),
        gt.FunctionDeclaration(name="run_python", description="Run Python in venv.",
            parameters=_obj(code=_s())),
        gt.FunctionDeclaration(name="run_command", description="Run PowerShell command.",
            parameters=_obj(command=_s())),
        gt.FunctionDeclaration(name="keyboard", description="Keyboard action: hotkey/press/type.",
            parameters=_obj(action=_s(), value=_s())),
        gt.FunctionDeclaration(name="take_screenshot",
            description="Capture full screenshot.",
            parameters=gt.Schema(type=gt.Type.OBJECT, properties={})),
        gt.FunctionDeclaration(name="remember",
            description="Save info to persistent memory.",
            parameters=_obj(key=_s(), value=_s(), tags=_s())),
        gt.FunctionDeclaration(name="recall",
            description="Search persistent memory.",
            parameters=_obj(query=_s())),
        gt.FunctionDeclaration(name="list_memories",
            description="Show all stored memories.",
            parameters=gt.Schema(type=gt.Type.OBJECT, properties={})),
    ]
    # Add custom tools
    for t in _custom_tools:
        if t["params"]:
            decls.append(gt.FunctionDeclaration(
                name=t["name"], description=t["desc"],
                parameters=_obj(**{k: _s() for k in t["params"]})))
        else:
            decls.append(gt.FunctionDeclaration(
                name=t["name"], description=t["desc"],
                parameters=gt.Schema(type=gt.Type.OBJECT, properties={})))
    return [gt.Tool(function_declarations=decls)]

# ── Groq tool schemas ────────────────────────────────────────────────────────
def _groq_tools():
    def _fn(name, desc, **props):
        req = list(props.keys())
        return {"type":"function","function":{"name":name,"description":desc,
            "parameters":{"type":"object","properties":{k:{"type":"string"} for k in props},"required":req}}}
    tools = [
        _fn("install_library","uv pip install.", library="package name"),
        _fn("run_python",     "Run Python in venv.", code="python code"),
        _fn("run_command",    "Run PowerShell command.", command="command string"),
        _fn("keyboard",       "Keyboard: hotkey/press/type.", action="hotkey/press/type", value="keys or text"),
        {"type":"function","function":{"name":"take_screenshot",
            "description":"Capture screen.",
            "parameters":{"type":"object","properties":{}}}},
        _fn("remember", "Save info to persistent memory.",
            key="short label", value="content", tags="comma-separated tags"),
        _fn("recall",   "Search persistent memory.", query="search query"),
        {"type":"function","function":{"name":"list_memories",
            "description":"Show all stored memories.",
            "parameters":{"type":"object","properties":{}}}},
    ]
    # Add custom tools
    for t in _custom_tools:
        if t["params"]:
            tools.append(_fn(t["name"], t["desc"], **{k: v for k, v in t["params"].items()}))
        else:
            tools.append({"type":"function","function":{"name":t["name"],"description":t["desc"],
                "parameters":{"type":"object","properties":{}}}})
    return tools

# ── Gemini agentic loop ──────────────────────────────────────────────────────
async def _run_gemini(prompt, history, image_paths=None, root_win=None):
    from google import genai; from google.genai import types as gt
    client = _get_gemini_client()
    dispatch = _make_dispatch(root_win)
    mime = {".jpg":"image/jpeg",".jpeg":"image/jpeg",".png":"image/png",".gif":"image/gif",".webp":"image/webp"}

    user_parts = []
    for p in (image_paths or []):
        with open(p,"rb") as f: user_parts.append(gt.Part.from_bytes(data=f.read(), mime_type=mime.get(Path(p).suffix.lower(),"image/jpeg")))
    user_parts.append(gt.Part.from_text(text=prompt))

    contents = [gt.Content(role=e["role"], parts=e["parts"]) for e in history]
    contents.append(gt.Content(role="user", parts=user_parts))
    tools = _gemini_tools()
    tool_log, loop_c, candidate = [], list(contents), None

    while True:
        resp = await asyncio.to_thread(client.models.generate_content, model=_GEMINI_MODEL, contents=loop_c,
            config=gt.GenerateContentConfig(system_instruction=_SYS, tools=tools))
        candidate = resp.candidates[0]
        calls = [p.function_call for p in candidate.content.parts if hasattr(p,"function_call") and p.function_call]
        if not calls:
            reply = "\n".join(p.text for p in candidate.content.parts if hasattr(p,"text") and p.text).strip()
            break
        resp_parts, img_parts = [], []
        for fc in calls:
            args = dict(fc.args) if fc.args else {}
            tool_log.append(_tool_log_str(fc.name, args))
            try: res = dispatch[fc.name](args)
            except Exception as e: res = f"Error: {e}"
            if isinstance(res, tuple) and fc.name == "take_screenshot":
                img_parts.append(gt.Part.from_bytes(data=res[0], mime_type="image/png"))
                resp_parts.append(gt.Part.from_function_response(name=fc.name, response={"result":"Screenshot captured."}))
            else:
                resp_parts.append(gt.Part.from_function_response(name=fc.name, response={"result": res}))
        loop_c.append(candidate.content)
        loop_c.append(gt.Content(role="user", parts=resp_parts))
        if img_parts:
            loop_c.append(gt.Content(role="user", parts=img_parts + [
                gt.Part.from_text(text="Here is the screenshot you requested.")]))

    new_hist = list(history) + [{"role":"user","parts":user_parts}, {"role":"model","parts":candidate.content.parts}]
    return reply, new_hist, tool_log

# ── Groq agentic loop ────────────────────────────────────────────────────────
async def _run_groq(prompt, history, root_win=None):
    client = _get_groq_client()
    dispatch = _make_dispatch(root_win)
    tools = _groq_tools()
    tool_log = []
    messages = [{"role":"system","content":_SYS}] + list(history) + [{"role":"user","content":prompt}]

    while True:
        resp = await asyncio.to_thread(client.chat.completions.create,
            model=_GROQ_MODEL, messages=messages, tools=tools, tool_choice="auto", max_tokens=1024)
        msg = resp.choices[0].message
        tcs = msg.tool_calls or []

        asst: dict = {"role":"assistant","content": msg.content or ""}
        if tcs:
            asst["tool_calls"] = [{"id":tc.id,"type":"function",
                "function":{"name":tc.function.name,"arguments":tc.function.arguments}} for tc in tcs]
        messages.append(asst)

        if not tcs:
            reply = (msg.content or "").strip()
            break

        for tc in tcs:
            name = tc.function.name
            try: args = json.loads(tc.function.arguments) if tc.function.arguments else {}
            except Exception: args = {}
            tool_log.append(_tool_log_str(name, args))
            try: result = dispatch[name](args)
            except Exception as e: result = f"Error: {e}"
            if name == "take_screenshot" and isinstance(result, tuple):
                _, path = result; result = f"Screenshot saved: {path}"
            messages.append({"role":"tool","tool_call_id":tc.id,"content":str(result)})

    new_hist = [m for m in messages if m.get("role") != "system"]
    new_hist = [{k:v for k,v in m.items() if not (k=="tool_calls" and v==[])} for m in new_hist]
    return reply, new_hist, tool_log

# ── Persistent asyncio loop ──────────────────────────────────────────────────
_loop = asyncio.new_event_loop()
threading.Thread(target=lambda: (asyncio.set_event_loop(_loop), _loop.run_forever()), daemon=True).start()

# ── Voice helpers ────────────────────────────────────────────────────────────
GROQ_VOICES  = ["austin", "autumn","diana","hannah","troy","daniel"]
VAD_RATE     = 16000   # sample rate for recording
VAD_CHUNK    = 1024    # frames per read
VAD_SILENCE_RMS    = 400    # RMS below this = silence  (tune up if too sensitive, down if cuts off)
VAD_SILENCE_SECS   = 1.5   # seconds of silence before stopping
VAD_MIN_SPEECH_SECS = 0.4  # minimum speech before silence detection kicks in
VAD_MAX_SECS = 30          # hard cap
_groq_client = None

def _get_groq_client():
    global _groq_client
    if _groq_client is None:
        try:
            from groq import Groq
            _groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
        except ImportError: raise RuntimeError("Run: pip install groq")
    return _groq_client

def _record_audio_vad(status_cb=None):
    """
    VAD-based recording: starts capturing immediately, stops automatically
    after VAD_SILENCE_SECS of quiet once speech has been detected.
    status_cb(str) is called with live status updates.
    Returns path to a saved .wav file.
    """
    import sounddevice as sd
    import numpy as np
    import scipy.io.wavfile as wio

    silence_chunks_needed = int(VAD_SILENCE_SECS * VAD_RATE / VAD_CHUNK)
    min_speech_chunks      = int(VAD_MIN_SPEECH_SECS * VAD_RATE / VAD_CHUNK)
    max_chunks             = int(VAD_MAX_SECS * VAD_RATE / VAD_CHUNK)

    frames: list        = []
    silent_chunks       = 0
    speech_chunks       = 0
    speech_started      = False

    if status_cb: status_cb("🎙 listening…")

    with sd.InputStream(samplerate=VAD_RATE, channels=1, dtype="int16", blocksize=VAD_CHUNK) as stream:
        while len(frames) < max_chunks:
            data, _ = stream.read(VAD_CHUNK)
            rms = float(np.sqrt(np.mean(data.astype(np.float32) ** 2)))
            frames.append(data.copy())

            if rms > VAD_SILENCE_RMS:
                speech_chunks += 1
                silent_chunks  = 0
                if not speech_started and speech_chunks >= 2:
                    speech_started = True
                    if status_cb: status_cb("🎙 recording…")
            else:
                if speech_started:
                    silent_chunks += 1
                    remaining = max(0, silence_chunks_needed - silent_chunks)
                    if status_cb:
                        status_cb(f"🎙 silence {remaining/(VAD_RATE/VAD_CHUNK):.1f}s…")
                    if silent_chunks >= silence_chunks_needed and speech_chunks >= min_speech_chunks:
                        break

    audio = np.concatenate(frames, axis=0)
    tmp   = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wio.write(tmp.name, VAD_RATE, audio)
    return tmp.name

def _transcribe(path):
    with open(path, "rb") as f:
        return _get_groq_client().audio.transcriptions.create(
            file=f, model="whisper-large-v3-turbo", language="en",
            temperature=0.0,
            prompt="This is a command for a Windows PC automation assistant."
        ).text

def _speak(text, voice):
    import io, scipy.io.wavfile as wio, sounddevice as sd
    resp = _get_groq_client().audio.speech.create(
        model="canopylabs/orpheus-v1-english", voice=voice, input=text, response_format="wav")
    rate, data = wio.read(io.BytesIO(resp.read()))
    sd.play(data, samplerate=rate); sd.wait()

# ── Design tokens ────────────────────────────────────────────────────────────
BG,BG_INPUT,BG_TRAY,BG_MODEL,BG_IMGPANEL = "#0a0a0c","#131317","#0e0e14","#0c0c12","#0d0d16"
ACCENT,ACCENT_DIM,ACCENT_HOT = "#6c5ce7","#2d2850","#a29bfe"
GEM,GEM_DIM,GEM_HOT = "#1a73e8","#0d2a4a","#74aaff"
TEXT,TEXT_DIM,TEXT_USER,TEXT_AGENT,TEXT_ERR,TEXT_WARN = "#dcd8f0","#5a566e","#b8b0e8","#98d4a0","#ff7675","#fdcb6e"
BORDER,SCROLLBAR = "#1e1c28","#252230"
FONT_MONO,FONT_SMALL,FONT_TITLE,FONT_TINY = ("Consolas",11),("Segoe UI",8),("Segoe UI Semibold",11),("Segoe UI",7)

# ── Dropdown widget ──────────────────────────────────────────────────────────
class Dropdown:
    def __init__(self, parent, variable, options, on_change=None):
        self._var, self._choices, self._on_change, self._popup = variable, options, on_change, None
        self.widget = tk.Frame(parent, bg=BG_MODEL)
        self._btn = tk.Label(self.widget, text=self._fmt(), bg=ACCENT_DIM, fg=ACCENT_HOT,
                             font=FONT_SMALL, padx=12, pady=5, cursor="hand2", anchor="w")
        self._btn.pack(fill=tk.X)
        self._btn.bind("<Button-1>", self._toggle)

    def _fmt(self): return f"  {self._var.get()}  ▾"

    def _toggle(self, _=None):
        (self._close if self._popup else self._open)()

    def _open(self):
        self._popup = tk.Toplevel(self.widget)
        self._popup.overrideredirect(True); self._popup.configure(bg=BORDER); self._popup.attributes("-topmost",True)
        x, y = self._btn.winfo_rootx(), self._btn.winfo_rooty() + self._btn.winfo_height() + 2
        w = max(self._btn.winfo_width(), 220)
        self._popup.geometry(f"{w}x{len(self._choices)*32}+{x}+{y}")
        inner = tk.Frame(self._popup, bg=BG_INPUT); inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        for opt in self._choices:
            sel = opt == self._var.get()
            row = tk.Label(inner, text=f"  {opt}", bg=ACCENT_DIM if sel else BG_INPUT,
                           fg=ACCENT_HOT if sel else TEXT, font=FONT_SMALL, anchor="w", padx=8, pady=6, cursor="hand2")
            row.pack(fill=tk.X)
            row.bind("<Button-1>", lambda e, o=opt: self._pick(o))
            row.bind("<Enter>",    lambda e, r=row: r.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))
            row.bind("<Leave>",    lambda e, r=row, o=opt: r.configure(
                bg=ACCENT_DIM if o==self._var.get() else BG_INPUT,
                fg=ACCENT_HOT if o==self._var.get() else TEXT))
        self._popup.bind("<FocusOut>", lambda e: self._close()); self._popup.focus_set()

    def _pick(self, opt):
        self._var.set(opt); self._btn.configure(text=self._fmt()); self._close()
        if self._on_change: self._on_change(opt)

    def _close(self):
        if self._popup:
            try: self._popup.destroy()
            except Exception: pass
            self._popup = None

# ── Image panel ──────────────────────────────────────────────────────────────
class ImagePanel(tk.Frame):
    def __init__(self, parent, on_change=None, **kw):
        super().__init__(parent, bg=BG_IMGPANEL, **kw)
        self._paths, self._on_change = [], on_change
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=BG_IMGPANEL, padx=10, pady=5); hdr.pack(fill=tk.X)
        tk.Label(hdr, text="📎  ATTACHED IMAGES", bg=BG_IMGPANEL, fg=GEM, font=FONT_TINY).pack(side=tk.LEFT)
        clr = tk.Label(hdr, text="clear all", bg=BG_IMGPANEL, fg=TEXT_DIM, font=FONT_TINY, cursor="hand2")
        clr.pack(side=tk.RIGHT, padx=(0,4))
        clr.bind("<Button-1>", lambda e: self.clear())
        clr.bind("<Enter>", lambda e: clr.configure(fg=TEXT_ERR))
        clr.bind("<Leave>", lambda e: clr.configure(fg=TEXT_DIM))
        body = tk.Frame(self, bg=BG_IMGPANEL, padx=10); body.pack(fill=tk.X)
        brw = tk.Label(body, text="＋  Browse…", bg=GEM_DIM, fg=GEM_HOT,
                       font=FONT_SMALL, padx=12, pady=6, cursor="hand2")
        brw.pack(side=tk.LEFT, padx=(0,8))
        brw.bind("<Button-1>", lambda e: self._browse())
        brw.bind("<Enter>",  lambda e: brw.configure(bg=GEM,     fg=TEXT))
        brw.bind("<Leave>",  lambda e: brw.configure(bg=GEM_DIM, fg=GEM_HOT))
        self._chips = tk.Frame(body, bg=BG_IMGPANEL); self._chips.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._empty = tk.Label(self._chips, text="No images attached yet.", bg=BG_IMGPANEL, fg=TEXT_DIM, font=FONT_TINY)
        self._empty.pack(side=tk.LEFT, padx=4)

    def _browse(self):
        paths = filedialog.askopenfilenames(title="Select images",
            filetypes=[("Images","*.png *.jpg *.jpeg *.gif *.webp"),("All","*.*")])
        if paths:
            for p in paths:
                if p not in self._paths: self._paths.append(p)
            self._refresh()
            if self._on_change: self._on_change(self._paths)

    def _refresh(self):
        for w in self._chips.winfo_children(): w.destroy()
        if not self._paths:
            self._empty = tk.Label(self._chips, text="No images attached yet.",
                                   bg=BG_IMGPANEL, fg=TEXT_DIM, font=FONT_TINY)
            self._empty.pack(side=tk.LEFT, padx=4); return
        for i, path in enumerate(self._paths):
            name = Path(path).name; short = name if len(name)<=16 else name[:13]+"…"
            chip = tk.Frame(self._chips, bg=GEM_DIM, padx=1, pady=1); chip.pack(side=tk.LEFT, padx=(0,6), pady=2)
            tk.Label(chip, text=f"🖼 {short}", bg=GEM_DIM, fg=GEM_HOT, font=FONT_TINY, padx=6, pady=3).pack()
            x = tk.Label(chip, text="✕", bg=GEM_DIM, fg=TEXT_DIM, font=FONT_TINY, cursor="hand2", padx=6); x.pack()
            x.bind("<Button-1>", lambda e, idx=i: self._remove(idx))
            x.bind("<Enter>", lambda e, b=x: b.configure(fg=TEXT_ERR))
            x.bind("<Leave>", lambda e, b=x: b.configure(fg=TEXT_DIM))

    def _remove(self, i):
        if 0 <= i < len(self._paths): self._paths.pop(i); self._refresh()
        if self._on_change: self._on_change(self._paths)

    def get_paths(self): return list(self._paths)

    def clear(self):
        self._paths.clear(); self._refresh()
        if self._on_change: self._on_change(self._paths)

# ── Main UI ──────────────────────────────────────────────────────────────────
class AgentUI:
    MAX_HISTORY = 40

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("PC Agent"); self.root.configure(bg=BG)
        self.root.resizable(True, True)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w, h = 490, 860
        self.root.geometry(f"{w}x{h}+{sw-w-24}+{(sh-h)//2}")
        self.root.minsize(380, 520)
        self.root.attributes("-topmost", True, "-alpha", 0.0)
        self.root.overrideredirect(True)

        self._claude_history, self._gemini_history, self._groq_history = [], [], []
        self._running = self._recording = False
        self._drag_x = self._drag_y = 0
        self._cmd_history: list[str] = []; self._cmd_idx = -1

        self._model_var      = tk.StringVar(value=MODEL_OPTIONS[0])
        self._voice_in_var   = tk.BooleanVar(value=False)
        self._voice_out_var  = tk.BooleanVar(value=False)
        self._voice_name_var = tk.StringVar(value=GROQ_VOICES[0])

        self._build_ui(); self._bind_keys(); self._fade_in()

    # ── helpers ──────────────────────────────────────────────────────────────
    def _is_gemini(self): return "Gemini" in self._model_var.get()
    def _is_groq(self):   return "Groq"   in self._model_var.get()

    # ── UI build ─────────────────────────────────────────────────────────────
    def _build_ui(self):
        self._outer = tk.Frame(self.root, bg=BORDER, padx=1, pady=1); self._outer.pack(fill=tk.BOTH, expand=True)
        self._inner = tk.Frame(self._outer, bg=BG);                   self._inner.pack(fill=tk.BOTH, expand=True)
        self._build_titlebar(self._inner)
        self._hr()
        self._build_model_bar(self._inner)
        self._hr()
        self._img_panel_div = tk.Frame(self._inner, bg=BORDER, height=1)
        self._build_image_panel()
        self._build_chat(self._inner)
        self._hr(); self._build_voice_tray(self._inner)
        self._hr(); self._build_statusbar(self._inner)
        self._hr(); self._build_input(self._inner)
        self._build_resize_grip()

    def _hr(self): tk.Frame(self._inner, bg=BORDER, height=1).pack(fill=tk.X)

    def _show_help(self):
        help_path = AGENT_DIR / "help.txt"
        try:
            text = help_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            text = f"help.txt not found at:\n{help_path}"
        except Exception as e:
            text = f"Could not open help.txt:\n{e}"

        win = tk.Toplevel(self.root)
        win.title("Help")
        win.configure(bg=BG)
        win.attributes("-topmost", True)
        win.geometry("600x500")

        # title bar
        bar = tk.Frame(win, bg=BG, height=36); bar.pack(fill=tk.X); bar.pack_propagate(False)
        tk.Frame(bar, bg=ACCENT, width=3).pack(side=tk.LEFT, fill=tk.Y)
        tk.Label(bar, text="  ? Help", bg=BG, fg=TEXT, font=FONT_TITLE).pack(side=tk.LEFT, padx=8)
        close = tk.Label(bar, text="✕", bg=BG, fg=TEXT_DIM, font=("Segoe UI",12), cursor="hand2", padx=10)
        close.pack(side=tk.RIGHT)
        close.bind("<Button-1>", lambda e: win.destroy())
        close.bind("<Enter>", lambda e: close.configure(fg=TEXT_ERR))
        close.bind("<Leave>", lambda e: close.configure(fg=TEXT_DIM))

        tk.Frame(win, bg=BORDER, height=1).pack(fill=tk.X)

        # text area + scrollbar
        frame = tk.Frame(win, bg=BG); frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        sb = tk.Scrollbar(frame, bg=BG, troughcolor=BG, width=6, activebackground=SCROLLBAR)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        txt = tk.Text(frame, bg=BG, fg=TEXT, font=FONT_MONO, wrap=tk.WORD,
                    bd=0, padx=14, pady=10, relief=tk.FLAT,
                    yscrollcommand=sb.set, state=tk.NORMAL)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.config(command=txt.yview)
        txt.insert("1.0", text)
        txt.config(state=tk.DISABLED)
    def _build_titlebar(self, p):
        bar = tk.Frame(p, bg=BG, height=40, cursor="fleur"); bar.pack(fill=tk.X); bar.pack_propagate(False)
        bar.bind("<ButtonPress-1>", self._drag_start); bar.bind("<B1-Motion>", self._drag_move)
        self._title_stripe = tk.Frame(bar, bg=ACCENT, width=3); self._title_stripe.pack(side=tk.LEFT, fill=tk.Y)
        tk.Label(bar, text="  ⬡  PC Agent", bg=BG, fg=TEXT, font=FONT_TITLE, anchor="w").pack(side=tk.LEFT, padx=(8,0), fill=tk.Y)
        self._model_badge = tk.Label(bar, text="Gemini, Grok, Haiku", bg=ACCENT_DIM, fg=ACCENT, font=FONT_SMALL, padx=6, pady=2)
        self._model_badge.pack(side=tk.LEFT, padx=10)
        help_btn = tk.Label(bar, text="?", bg=ACCENT_DIM, fg=ACCENT_HOT,
                            font=FONT_SMALL, padx=8, pady=2, cursor="hand2")
        help_btn.pack(side=tk.LEFT, padx=(0,6))
        help_btn.bind("<Button-1>", lambda e: self._show_help())
        help_btn.bind("<Enter>", lambda e: help_btn.configure(bg=ACCENT, fg=TEXT))
        help_btn.bind("<Leave>", lambda e: help_btn.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))
        for sym, fn, hfg in [("✕",self._close,TEXT_ERR),("–",self._minimize,ACCENT_HOT)]:
            lbl = tk.Label(bar, text=sym, bg=BG, fg=TEXT_DIM,
                        font=("Segoe UI",12 if sym=="✕" else 14), cursor="hand2", padx=10)
            lbl.pack(side=tk.RIGHT, fill=tk.Y)
            lbl.bind("<Button-1>", lambda e, f=fn: f())
            lbl.bind("<Enter>",    lambda e, l=lbl, c=hfg: l.configure(fg=c))
            lbl.bind("<Leave>",    lambda e, l=lbl: l.configure(fg=TEXT_DIM))
    def _build_model_bar(self, p):
        bar = tk.Frame(p, bg=BG_MODEL, pady=8, padx=12); bar.pack(fill=tk.X)
        tk.Label(bar, text="MODEL", bg=BG_MODEL, fg=TEXT_DIM, font=FONT_TINY).pack(side=tk.LEFT, padx=(0,10))
        self._dropdown = Dropdown(bar, self._model_var, MODEL_OPTIONS, self._on_model_change)
        self._dropdown.widget.pack(side=tk.LEFT)
        self._gem_caps = tk.Frame(bar, bg=BG_MODEL)
        for cap in ["🖼 image","📄 pdf","🔍 search","💡 think"]:
            tk.Label(self._gem_caps, text=cap, bg=GEM_DIM, fg=GEM, font=FONT_TINY, padx=5, pady=2).pack(side=tk.LEFT, padx=2)
        # Show custom tool count badge if any loaded
        if _custom_tools:
            tk.Label(bar, text=f"🔌 {len(_custom_tools)} custom", bg=ACCENT_DIM, fg=ACCENT_HOT,
                     font=FONT_TINY, padx=5, pady=2).pack(side=tk.RIGHT, padx=4)

    def _on_model_change(self, label):
        is_gem, is_groq = "Gemini" in label, "Groq" in label
        if   is_gem:  ac, acd, badge = GEM,     GEM_DIM,    "gemini flash-lite"
        elif is_groq: ac, acd, badge = "#f55036","#3a1a10",  "groq llama-3.1-8b"
        else:         ac, acd, badge = ACCENT,   ACCENT_DIM, "haiku"
        self._title_stripe.configure(bg=ac)
        self._model_badge.configure(bg=acd, fg=ac, text=badge)
        if is_gem:
            self._gem_caps.pack(side=tk.LEFT, padx=(14,0))
            self._img_panel_widget.pack(fill=tk.X, before=self._chat_frame)
            self._img_panel_div.pack(fill=tk.X,    before=self._chat_frame)
        else:
            self._gem_caps.pack_forget(); self._img_panel.clear()
            self._img_panel_widget.pack_forget(); self._img_panel_div.pack_forget()
        mid = _GROQ_MODEL if is_groq else (_GEMINI_MODEL if is_gem else _CLAUDE_MODEL)
        self._append("warn_text", f"⚙ Switched to: {mid}\n")
        self._append("sep", "─"*54+"\n")

    def _build_image_panel(self):
        self._img_panel_widget = tk.Frame(self._inner, bg=BG_IMGPANEL)
        self._img_panel = ImagePanel(self._img_panel_widget, on_change=lambda p: self._set_status(f"{len(p)} image(s) queued" if p else "idle"))
        self._img_panel.pack(fill=tk.X)

    def _build_chat(self, p):
        self._chat_frame = tk.Frame(p, bg=BG); self._chat_frame.pack(fill=tk.BOTH, expand=True)
        self.chat_text = tk.Text(self._chat_frame, bg=BG, fg=TEXT, font=FONT_MONO, wrap=tk.WORD,
                                 bd=0, padx=14, pady=10, relief=tk.FLAT, state=tk.DISABLED,
                                 cursor="arrow", selectbackground=ACCENT_DIM)
        self.chat_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(self._chat_frame, bg=BG, troughcolor=BG, width=6, activebackground=SCROLLBAR)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_text.config(yscrollcommand=sb.set); sb.config(command=self.chat_text.yview)
        for tag, fg, font in [
            ("you_label",ACCENT,FONT_SMALL),    ("you_text",TEXT_USER,FONT_MONO),
            ("agent_label",TEXT_DIM,FONT_SMALL), ("gem_label",GEM,FONT_SMALL),
            ("groq_label","#f55036",FONT_SMALL), ("agent_text",TEXT_AGENT,FONT_MONO),
            ("tool_text",TEXT_DIM,("Consolas",9)),("error_text",TEXT_ERR,FONT_MONO),
            ("sep",BORDER,FONT_MONO),            ("warn_text",TEXT_WARN,FONT_SMALL),
            ("voice_text",ACCENT_HOT,FONT_SMALL),
        ]:
            self.chat_text.tag_configure(tag, foreground=fg, font=font)

        # Startup info
        custom_note = f"\n🔌 {len(_custom_tools)} custom tool(s) loaded from ./tools/" if _custom_tools else ""
        self.root.after(50, lambda: self._append_batch([
            ("agent_label","AGENT\n"),
            ("agent_text", f"Ready. Ask me anything or tell me what to do on your PC.{custom_note}\n"),
            ("sep","─"*54+"\n")]))

    def _build_voice_tray(self, p):
        tray = tk.Frame(p, bg=BG_TRAY, pady=7, padx=12); tray.pack(fill=tk.X)
        tk.Label(tray, text="VOICE", bg=BG_TRAY, fg=TEXT_DIM, font=FONT_TINY).pack(side=tk.LEFT, padx=(0,10))
        for text, var, cmd in [("🎙 speech input", self._voice_in_var, self._on_vi_toggle),
                                ("🔊 speak replies", self._voice_out_var, self._on_vo_toggle)]:
            tk.Checkbutton(tray, text=text, variable=var, bg=BG_TRAY, fg=TEXT_DIM,
                           selectcolor=ACCENT_DIM, activebackground=BG_TRAY, activeforeground=ACCENT_HOT,
                           font=FONT_SMALL, bd=0, cursor="hand2", command=cmd).pack(side=tk.LEFT, padx=(0,14))
        tk.Label(tray, text="voice:", bg=BG_TRAY, fg=TEXT_DIM, font=FONT_SMALL).pack(side=tk.LEFT)
        vm = tk.OptionMenu(tray, self._voice_name_var, *GROQ_VOICES)
        vm.config(bg=ACCENT_DIM, fg=ACCENT_HOT, activebackground=ACCENT_DIM, activeforeground=TEXT,
                  font=FONT_SMALL, bd=0, relief=tk.FLAT, highlightthickness=0, cursor="hand2", padx=6)
        vm["menu"].config(bg=BG_INPUT, fg=TEXT, activebackground=ACCENT_DIM, activeforeground=ACCENT_HOT,
                          font=FONT_SMALL, bd=0)
        vm.pack(side=tk.LEFT, padx=(4,0))
        self._mic_ind = tk.Label(tray, text="● REC", bg=BG_TRAY, fg=TEXT_ERR, font=FONT_TINY)

    def _build_statusbar(self, p):
        bar = tk.Frame(p, bg=BG_INPUT, height=24); bar.pack(fill=tk.X); bar.pack_propagate(False)
        self.status_var = tk.StringVar(value="  idle")
        tk.Label(bar, textvariable=self.status_var, bg=BG_INPUT, fg=TEXT_DIM, font=FONT_SMALL, anchor="w").pack(side=tk.LEFT, fill=tk.Y, padx=4)
        tk.Label(bar, text=f"venv: {VENV_DIR.name}", bg=BG_INPUT, fg=ACCENT_DIM, font=FONT_SMALL).pack(side=tk.RIGHT, padx=8)

    def _build_input(self, p):
        frame = tk.Frame(p, bg=BG_INPUT, pady=8, padx=10); frame.pack(fill=tk.X)
        tk.Label(frame, text="›", bg=BG_INPUT, fg=ACCENT, font=("Consolas",18)).pack(side=tk.LEFT, padx=(0,6))
        self.input_box = tk.Text(frame, bg=BG_INPUT, fg=TEXT, font=("Consolas",12), bd=0, relief=tk.FLAT,
                                 insertbackground=ACCENT, selectbackground=ACCENT_DIM, height=3, wrap=tk.WORD)
        self.input_box.pack(side=tk.LEFT, fill=tk.X, expand=True); self.input_box.focus_set()
        send = tk.Label(frame, text="⏎", bg=BG_INPUT, fg=ACCENT, font=("Segoe UI",14), cursor="hand2", padx=6)
        send.pack(side=tk.RIGHT); send.bind("<Button-1>", lambda e: self._submit())

    def _build_resize_grip(self):
        T, root = 6, self.root
        regions = [
            ("size_nw_se",0,  0,  None,None,0,  0,  1,1,-1,-1),("size_ne_sw",-1, 0,  None,None,-T, 0,  0,1, 1,-1),
            ("size_ne_sw",0,  -1, None,None,0,  -T, 1,0,-1, 1),("size_nw_se",-1, -1, None,None,-T, -T, 0,0, 1, 1),
            ("sb_v_double_arrow",0,0,  1.0,None,0,0,  0,1,0,-1),("sb_v_double_arrow",0,-1,1.0,None,0,-T, 0,0,0, 1),
            ("sb_h_double_arrow",0,0,  None,1.0,0,0,  1,0,-1,0),("sb_h_double_arrow",-1,0,None,1.0,-T,0, 0,0, 1, 0),
        ]
        for (cur,rx,ry,rw,rh,x,y,mdx,mdy,sdw,sdh) in regions:
            f = tk.Frame(root, cursor=cur, bg=BG, takefocus=0)
            kw = dict(x=x, y=y)
            if rw is not None: kw["relwidth"] = rw
            else: kw["width"] = T
            if rh is not None: kw["relheight"] = rh
            else: kw["height"] = T
            f.place(relx=1.0 if rx==-1 else 0, rely=1.0 if ry==-1 else 0, **kw)
            m = (mdx,mdy,sdw,sdh)
            f.bind("<ButtonPress-1>", lambda e, m=m: self._rs_start(e,m))
            f.bind("<B1-Motion>",     lambda e, m=m: self._rs_drag(e,m))
        tk.Label(self._inner, text="◢", bg=BG_INPUT, fg=TEXT_DIM, font=("Segoe UI",8)).place(relx=1.0, rely=1.0, x=-16, y=-16)

    def _rs_start(self, e, m):
        self._rs = (e.x_root, e.y_root, self.root.winfo_width(), self.root.winfo_height(),
                    self.root.winfo_x(), self.root.winfo_y(), m)

    def _rs_drag(self, e, m):
        x0,y0,w0,h0,ox,oy,_ = self._rs; mdx,mdy,sdw,sdh = m
        dx, dy = e.x_root-x0, e.y_root-y0
        nw, nh = max(380, w0+sdw*dx), max(520, h0+sdh*dy)
        nx = ox + (mdx*dx if mdx else 0)
        ny = oy + (mdy*dy if mdy else 0)
        if mdx and nw==380: nx = ox+w0-380
        if mdy and nh==520: ny = oy+h0-520
        self.root.geometry(f"{int(nw)}x{int(nh)}+{int(nx)}+{int(ny)}")

    def _bind_keys(self):
        self.input_box.bind("<Return>",       self._on_enter)
        self.input_box.bind("<Shift-Return>", lambda e: None)
        self.input_box.bind("<Up>",           self._hist_up)
        self.root.bind("<Escape>",            lambda e: self._close())

    def _on_enter(self, e):
        raw = self.input_box.get("1.0", tk.END).strip()
        self._start_recording() if (not raw and self._voice_in_var.get()) else self._submit()
        return "break"

    def _hist_up(self, _):
        if not self._cmd_history: return
        self._cmd_idx = min(self._cmd_idx+1, len(self._cmd_history)-1)
        self.input_box.delete("1.0", tk.END)
        self.input_box.insert("1.0", self._cmd_history[-(self._cmd_idx+1)])

    # ── chat helpers ─────────────────────────────────────────────────────────
    def _append(self, tag, text):
        at_bottom = self.chat_text.yview()[1] >= 0.97
        self.chat_text.config(state=tk.NORMAL)
        self.chat_text.insert(tk.END, text, tag)
        self.chat_text.config(state=tk.DISABLED)
        if at_bottom: self.chat_text.see(tk.END)

    def _append_batch(self, parts):
        at_bottom = self.chat_text.yview()[1] >= 0.97
        self.chat_text.config(state=tk.NORMAL)
        for tag, text in parts: self.chat_text.insert(tk.END, text, tag)
        self.chat_text.config(state=tk.DISABLED)
        if at_bottom: self.chat_text.see(tk.END)

    def _set_status(self, t): self.status_var.set(f"  {t}")

    # ── voice ────────────────────────────────────────────────────────────────
    def _on_vi_toggle(self):
        on = self._voice_in_var.get()
        self._append("voice_text", (
            "🎙 Voice input on — press Enter with empty box to record (auto-stops on silence).\n"
            if on else "🎙 Voice input off.\n"))
        self._append("sep", "─"*54+"\n")

    def _on_vo_toggle(self):
        on = self._voice_out_var.get()
        self._append("voice_text", (f"🔊 Voice output on — voice: {self._voice_name_var.get()}.\n" if on else "🔊 Voice output off.\n"))
        self._append("sep", "─"*54+"\n")

    def _start_recording(self):
        if self._recording or self._running: return
        self._recording = True
        self._mic_ind.pack(side=tk.RIGHT, padx=8)

        def _status(msg):
            self.root.after(0, self._set_status, msg)

        def _work():
            try:
                path = _record_audio_vad(status_cb=_status)
                self.root.after(0, self._set_status, "transcribing…")
                text = _transcribe(path)
                os.unlink(path)
                self.root.after(0, self._finish_rec, text)
            except Exception as exc:
                self.root.after(0, self._voice_err, exc)

        threading.Thread(target=_work, daemon=True).start()

    def _finish_rec(self, text):
        self._recording = False; self._mic_ind.pack_forget()
        if not text.strip():
            self._set_status("idle")
            self._append("voice_text","🎙 (no speech detected)\n")
            return
        self._append("voice_text", f"🎙 heard: {text}\n")
        self.input_box.delete("1.0", tk.END)
        self.input_box.insert("1.0", text)
        self._submit()

    def _voice_err(self, exc):
        self._recording = False; self._mic_ind.pack_forget(); self._set_status("voice error")
        self._append("error_text", f"❌ Voice error: {exc}\n"); self._append("sep","─"*54+"\n")

    def _speak_reply(self, text):
        voice = self._voice_name_var.get(); self._set_status(f"speaking ({voice})…")
        def _work():
            try: _speak(text, voice); self.root.after(0, self._set_status, "idle")
            except Exception as exc: self.root.after(0, self._voice_err, exc)
        threading.Thread(target=_work, daemon=True).start()

    # ── drag ─────────────────────────────────────────────────────────────────
    def _drag_start(self, e): self._drag_x, self._drag_y = e.x_root-self.root.winfo_x(), e.y_root-self.root.winfo_y()
    def _drag_move(self,  e): self.root.geometry(f"+{e.x_root-self._drag_x}+{e.y_root-self._drag_y}")

    def _trim(self, hist, label):
        if len(hist) > self.MAX_HISTORY:
            hist = hist[-(self.MAX_HISTORY//2):]
            self.root.after(0, self._append, "warn_text", f"⚠ {label} history trimmed.\n")
        return hist

    # ── submit ────────────────────────────────────────────────────────────────
    def _submit(self):
        raw = self.input_box.get("1.0", tk.END).strip()
        if not raw or self._running: return
        self.input_box.delete("1.0", tk.END)
        self._cmd_history.append(raw); self._cmd_idx = -1

        if raw.lower() in ("clear","cls"):
            self.chat_text.config(state=tk.NORMAL); self.chat_text.delete("1.0",tk.END); self.chat_text.config(state=tk.DISABLED); return

        if raw.lower() == "reset":
            self._claude_history.clear(); self._gemini_history.clear(); self._groq_history.clear(); self._img_panel.clear()
            self._append("warn_text","⚠ Conversation history cleared.\n"); self._append("sep","─"*54+"\n"); return

        if raw.lower() == "tools":
            if not _custom_tools:
                self._append("agent_text","No custom tools loaded. Drop .py files in ./tools/\n")
            else:
                lines = "\n".join(f"  🔌 {t['name']} — {t['desc']}" for t in _custom_tools)
                self._append("agent_text", f"Custom tools ({len(_custom_tools)}):\n{lines}\n")
            self._append("sep","─"*54+"\n"); return

        if raw.lower() == "packages":
            res = subprocess.run([str(UV),"pip","list","--python",str(VENV_PYTHON)], capture_output=True, text=True)
            for tag, text in [("you_label","YOU\n"),("you_text",raw+"\n"),("agent_label","AGENT\n"),
                               ("agent_text",(res.stdout or res.stderr or "(no output)\n")),("sep","─"*54+"\n")]:
                self._append(tag, text)
            return

        img_paths = self._img_panel.get_paths() if self._is_gemini() else []
        note = f" [+{len(img_paths)} image(s)]" if img_paths else ""
        self._append("you_label","YOU\n"); self._append("you_text", raw+note+"\n\n")
        self._running = True; self._set_status("thinking…")

        if   self._is_gemini(): coro = self._gemini_task(raw, img_paths)
        elif self._is_groq():   coro = self._groq_task(raw)
        else:                   coro = self._claude_task(raw)
        asyncio.run_coroutine_threadsafe(coro, _loop).add_done_callback(self._on_done)

    def _on_done(self, fut):
        if exc := fut.exception(): self.root.after(0, self._handle_exc, exc)

    def _handle_exc(self, exc):
        msg = str(exc).lower()
        if   "authentication" in msg or "api_key" in msg: disp = "❌ API key error — check your key env var."
        elif "rate_limit"     in msg:                     disp = "❌ Rate limited — please wait."
        elif "context"        in msg:                     disp = "❌ Context too long. Type 'reset' to clear."
        else:                                             disp = f"❌ {exc}"
        self._append_batch([("agent_label","AGENT\n"),("error_text",disp+"\n"),("sep","─"*54+"\n")])
        self._set_status("error"); self._running = False

    def _show_reply(self, label_tag, label_text, reply, tool_calls, speak):
        parts = [(label_tag, label_text), ("agent_text", reply+"\n")]
        if tool_calls:
            parts.append(("tool_text", "\n".join(tool_calls)+"\n"))
        parts.append(("sep","─"*54+"\n"))
        self._append_batch(parts)
        self._set_status("idle"); self._running = False
        if speak: self._speak_reply(reply)

    # ── Claude task ───────────────────────────────────────────────────────────
    async def _claude_task(self, prompt):
        self.root.after(0, self._set_status, "calling claude…")
        result = await _claude_agent.run(prompt, deps=Deps(), message_history=self._claude_history)

        # Collect tool call logs from pydantic-ai messages (for the tool_text display)
        calls = []
        for msg in result.new_messages():
            if hasattr(msg, "parts"):
                for part in msg.parts:
                    if hasattr(part, "tool_name"):
                        astr = (", ".join(f"{k}={repr(v)[:40]}" for k, v in part.args.items())
                                if isinstance(getattr(part, "args", None), dict)
                                else str(getattr(part, "args", ""))[:60])
                        calls.append(f"  🔧 {part.tool_name}({astr})")

        self._claude_history = self._trim(list(result.all_messages()), "Claude")
        speak = self._voice_out_var.get()
        # Pass calls list so tool use IS logged, but system prompt tells Claude not to narrate it
        self.root.after(0, self._show_reply, "agent_label", "AGENT\n", result.output, calls, speak)

    # ── Gemini task ───────────────────────────────────────────────────────────
    async def _gemini_task(self, prompt, image_paths):
        self.root.after(0, self._set_status, "calling gemini…")
        self.root.after(0, self._img_panel.clear)
        reply, new_hist, tool_calls = await _run_gemini(prompt, self._gemini_history,
                                                        image_paths=image_paths or None, root_win=self.root)
        self._gemini_history = self._trim(new_hist, "Gemini")
        speak = self._voice_out_var.get()
        self.root.after(0, self._show_reply, "gem_label", "GEMINI\n", reply, tool_calls, speak)

    # ── Groq task ─────────────────────────────────────────────────────────────
    async def _groq_task(self, prompt):
        self.root.after(0, self._set_status, "calling groq…")
        reply, new_hist, tool_calls = await _run_groq(prompt, self._groq_history, root_win=self.root)
        self._groq_history = self._trim(new_hist, "Groq")
        speak = self._voice_out_var.get()
        self.root.after(0, self._show_reply, "groq_label", "GROQ\n", reply, tool_calls, speak)

    # ── window controls ───────────────────────────────────────────────────────
    def _fade_in(self, alpha=0.0):
        alpha = min(alpha+0.08, 0.97); self.root.attributes("-alpha", alpha)
        if alpha < 0.97: self.root.after(16, self._fade_in, alpha)

    def _close(self):
        _loop.call_soon_threadsafe(_loop.stop); self.root.destroy()

    def _minimize(self):
        self.root.overrideredirect(False); self.root.update_idletasks(); self.root.iconify()
        def _restore(e): self.root.overrideredirect(True); self.root.unbind("<Map>")
        self.root.bind("<Map>", _restore)

    def run(self): self.root.mainloop()

# ── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    for var, label in [("ANTHROPIC_API_KEY","Claude"),("GROQ_API_KEY","voice/Groq")]:
        if not os.getenv(var): print(f"⚠️  {var} not set — {label} will fail.")
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        print("⚠️  GEMINI_API_KEY not set — Gemini will fail if selected.")
    if _custom_tools:
        print(f"🔌 {len(_custom_tools)} custom tool(s) loaded: {', '.join(t['name'] for t in _custom_tools)}")
    AgentUI().run()