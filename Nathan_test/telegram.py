#!/usr/bin/env python3
"""
telegram_channel.py — Telegram bridge for PC Agent
====================================================
Lets you message your PC agent from your phone via Telegram.
Same tools, same memory, same models — fully remote.

SETUP:
  1. Message @BotFather on Telegram → /newbot → copy the token
  2. Set environment variable: TELEGRAM_BOT_TOKEN=your_token_here
  3. Set environment variable: TELEGRAM_ALLOWED_ID=your_telegram_user_id
     (get your ID by messaging @userinfobot on Telegram)
  4. pip install python-telegram-bot anthropic
  5. python telegram_channel.py

USAGE:
  Message your bot on Telegram with any command:
    "what files are on my desktop"
    "run python print('hello')"
    "take a screenshot"   ← sends the screenshot back as a photo
    /model gemini         ← switch active model
    /model claude
    /model groq
    /reset                ← clear conversation history
    /memories             ← list all stored memories
    /tasks                ← show HEARTBEAT.md pending tasks
    /help                 ← show available commands

NOTES:
  - TELEGRAM_ALLOWED_ID restricts the bot to only your account (security)
  - Screenshots are sent back as actual Telegram photos
  - The bot runs 24/7 — start it with Task Scheduler or as a service
  - Uses the same memory.db as the main UI app
"""
from __future__ import annotations
import asyncio, json, os, sys, tempfile, time
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
AGENT_DIR   = Path(__file__).resolve().parent
CLAUDE_MODEL = "claude-haiku-4-5-20251001"
GEMINI_MODEL = "gemini-3.1-flash-lite-preview"
GROQ_MODEL   = "llama-3.1-8b-instant"

# ── Env ───────────────────────────────────────────────────────────────────────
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
sys.path.insert(0, str(AGENT_DIR))

# ── Shared tools ──────────────────────────────────────────────────────────────
try:
    from python_agent import install_library, run_python, run_command, keyboard
except ImportError as e:
    sys.exit(f"❌ Cannot import python_agent.py: {e}")

# ── Memory (shared with main UI app) ─────────────────────────────────────────
import sqlite3, datetime

_MEM_DB = AGENT_DIR / "memory.db"

def _mem_conn():
    con = sqlite3.connect(_MEM_DB); con.row_factory = sqlite3.Row; return con

def mem_remember(key, value, tags=""):
    now = datetime.datetime.utcnow().isoformat()
    with _mem_conn() as con:
        if con.execute("SELECT id FROM memories WHERE key=?", (key,)).fetchone():
            con.execute("UPDATE memories SET value=?,tags=?,updated=? WHERE key=?", (value,tags,now,key))
            return f"✅ Updated: '{key}'"
        con.execute("INSERT INTO memories (key,value,tags,created,updated) VALUES (?,?,?,?,?)", (key,value,tags,now,now))
        return f"✅ Saved: '{key}'"

def mem_recall(query):
    with _mem_conn() as con:
        try:
            rows = con.execute("""
                SELECT m.key, m.value FROM memories_fts f
                JOIN memories m ON m.id=f.rowid
                WHERE memories_fts MATCH ? ORDER BY rank LIMIT 5
            """, (query,)).fetchall()
        except Exception:
            rows = con.execute("SELECT key,value FROM memories WHERE key LIKE ? OR value LIKE ? LIMIT 5",
                               (f"%{query}%",f"%{query}%")).fetchall()
    return "\n".join(f"• {r['key']}: {r['value']}" for r in rows) if rows else f"No memories matching '{query}'."

def mem_list():
    with _mem_conn() as con:
        rows = con.execute("SELECT key,value FROM memories ORDER BY hits DESC,updated DESC").fetchall()
    return "\n".join(f"• {r['key']}: {r['value']}" for r in rows) if rows else "No memories stored yet."

# ── Screenshot ────────────────────────────────────────────────────────────────
def take_screenshot():
    import pyautogui
    img = pyautogui.screenshot()
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name)
    return tmp.name   # return path — Telegram sends it as a photo

# ── Tool dispatch ─────────────────────────────────────────────────────────────
DISPATCH = {
    "install_library": lambda a: install_library(a["library"]),
    "run_python":      lambda a: run_python(a["code"]),
    "run_command":     lambda a: run_command(a["command"]),
    "keyboard":        lambda a: keyboard(a["action"], a["value"]),
    "take_screenshot": lambda a: ("SCREENSHOT", take_screenshot()),
    "remember":        lambda a: mem_remember(a["key"], a["value"], a.get("tags","")),
    "recall":          lambda a: mem_recall(a["query"]),
    "list_memories":   lambda a: mem_list(),
}

# Load custom tools from tools/ folder
def _load_custom_tools():
    import importlib.util
    tools_dir = AGENT_DIR / "tools"
    if not tools_dir.exists(): return
    for path in sorted(tools_dir.glob("*.py")):
        try:
            src = path.read_text(encoding="utf-8", errors="ignore")
            if "TOOL_NAME" not in src or "def execute" not in src: continue
            spec = importlib.util.spec_from_file_location(path.stem, path)
            mod  = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            name = getattr(mod, "TOOL_NAME", None)
            fn   = getattr(mod, "execute",   None)
            if name and fn:
                DISPATCH[name] = lambda a, f=fn: f(a)
                print(f"  ✅ Loaded custom tool: {name}")
        except Exception as e:
            print(f"  ⚠️  Skipped {path.name}: {e}")

_load_custom_tools()

# ── System prompt ─────────────────────────────────────────────────────────────
_SYS = (
    "You are a Windows PC automation assistant accessible via Telegram.\n"
    "The user is messaging from their phone. Be concise — short responses work best on mobile.\n"
    "Use tools when the user wants PC actions. For questions, reply directly.\n"
    "Never narrate tool use — just return results.\n"
    "Available tools: install_library, run_python, run_command, keyboard, "
    "take_screenshot, remember, recall, list_memories."
)

# ── Per-session state ─────────────────────────────────────────────────────────
class Session:
    def __init__(self):
        self.model    = "claude"   # claude | gemini | groq
        self.history  = []         # conversation history for current model

_session = Session()

# ── Model runners ─────────────────────────────────────────────────────────────
async def _run_claude(prompt: str) -> tuple[str, str | None]:
    """Returns (text_reply, screenshot_path_or_None)."""
    from pydantic_ai import Agent
    from pydantic_ai.models.anthropic import AnthropicModel
    from dataclasses import dataclass

    @dataclass
    class Deps: pass

    agent = Agent(AnthropicModel(CLAUDE_MODEL), deps_type=Deps, system_prompt=_SYS)

    @agent.tool_plain
    def tool_install_library(library: str) -> str: return install_library(library)
    @agent.tool_plain
    def tool_run_python(code: str) -> str: return run_python(code)
    @agent.tool_plain
    def tool_run_command(command: str) -> str: return run_command(command)
    @agent.tool_plain
    def tool_keyboard(action: str, value: str) -> str: return keyboard(action, value)
    @agent.tool_plain
    def tool_take_screenshot() -> str:
        path = take_screenshot()
        return f"SCREENSHOT:{path}"
    @agent.tool_plain
    def tool_remember(key: str, value: str, tags: str = "") -> str: return mem_remember(key, value, tags)
    @agent.tool_plain
    def tool_recall(query: str) -> str: return mem_recall(query)
    @agent.tool_plain
    def tool_list_memories() -> str: return mem_list()

    result = await agent.run(prompt, deps=Deps(), message_history=_session.history)
    _session.history = list(result.all_messages())[-40:]

    reply = result.output
    screenshot = None
    if "SCREENSHOT:" in reply:
        parts      = reply.split("SCREENSHOT:")
        screenshot = parts[-1].strip().split()[0]
        reply      = parts[0].strip() or "Screenshot captured."
    return reply, screenshot

async def _run_gemini(prompt: str) -> tuple[str, str | None]:
    from google import genai
    from google.genai import types as gt

    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key: return "❌ GEMINI_API_KEY not set.", None
    client = genai.Client(api_key=key)

    def _obj(**props): return gt.Schema(type=gt.Type.OBJECT, properties=props)
    def _s(): return gt.Schema(type=gt.Type.STRING)
    tools = [gt.Tool(function_declarations=[
        gt.FunctionDeclaration(name="run_python",   description="Run Python.", parameters=_obj(code=_s())),
        gt.FunctionDeclaration(name="run_command",  description="Run PowerShell.", parameters=_obj(command=_s())),
        gt.FunctionDeclaration(name="take_screenshot", description="Screenshot.", parameters=gt.Schema(type=gt.Type.OBJECT,properties={})),
        gt.FunctionDeclaration(name="remember",     description="Save memory.", parameters=_obj(key=_s(),value=_s(),tags=_s())),
        gt.FunctionDeclaration(name="recall",       description="Search memory.", parameters=_obj(query=_s())),
        gt.FunctionDeclaration(name="list_memories",description="List memories.", parameters=gt.Schema(type=gt.Type.OBJECT,properties={})),
    ])]

    contents = [gt.Content(role=e["role"], parts=e["parts"]) for e in _session.history]
    contents.append(gt.Content(role="user", parts=[gt.Part.from_text(text=prompt)]))
    screenshot_path = None

    while True:
        resp      = await asyncio.to_thread(client.models.generate_content, model=GEMINI_MODEL,
                        contents=contents, config=gt.GenerateContentConfig(system_instruction=_SYS, tools=tools))
        candidate = resp.candidates[0]
        calls     = [p.function_call for p in candidate.content.parts if hasattr(p,"function_call") and p.function_call]
        if not calls:
            reply = "\n".join(p.text for p in candidate.content.parts if hasattr(p,"text") and p.text).strip()
            break
        resp_parts = []
        for fc in calls:
            args = dict(fc.args) if fc.args else {}
            res  = DISPATCH.get(fc.name, lambda a: f"Unknown tool: {fc.name}")(args)
            if isinstance(res, tuple) and res[0] == "SCREENSHOT":
                screenshot_path = res[1]
                resp_parts.append(gt.Part.from_function_response(name=fc.name, response={"result":"Screenshot captured."}))
            else:
                resp_parts.append(gt.Part.from_function_response(name=fc.name, response={"result": str(res)}))
        contents.append(candidate.content)
        contents.append(gt.Content(role="user", parts=resp_parts))

    _session.history = [{"role":e.role,"parts":e.parts} for e in contents][-40:]
    return reply, screenshot_path

async def _run_groq(prompt: str) -> tuple[str, str | None]:
    from groq import Groq
    client   = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    messages = [{"role":"system","content":_SYS}] + list(_session.history) + [{"role":"user","content":prompt}]
    tools    = [
        {"type":"function","function":{"name":"run_python","description":"Run Python.",
            "parameters":{"type":"object","properties":{"code":{"type":"string"}},"required":["code"]}}},
        {"type":"function","function":{"name":"run_command","description":"Run PowerShell.",
            "parameters":{"type":"object","properties":{"command":{"type":"string"}},"required":["command"]}}},
        {"type":"function","function":{"name":"take_screenshot","description":"Screenshot.",
            "parameters":{"type":"object","properties":{}}}},
        {"type":"function","function":{"name":"remember","description":"Save memory.",
            "parameters":{"type":"object","properties":{"key":{"type":"string"},"value":{"type":"string"},"tags":{"type":"string"}},"required":["key","value"]}}},
        {"type":"function","function":{"name":"recall","description":"Search memory.",
            "parameters":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}}},
    ]
    screenshot_path = None
    while True:
        resp = await asyncio.to_thread(client.chat.completions.create,
            model=GROQ_MODEL, messages=messages, tools=tools, tool_choice="auto", max_tokens=1024)
        msg = resp.choices[0].message; tcs = msg.tool_calls or []
        messages.append({"role":"assistant","content":msg.content or ""} |
                        ({"tool_calls":[{"id":tc.id,"type":"function","function":{"name":tc.function.name,"arguments":tc.function.arguments}} for tc in tcs]} if tcs else {}))
        if not tcs:
            reply = (msg.content or "").strip(); break
        for tc in tcs:
            try: args = json.loads(tc.function.arguments) if tc.function.arguments else {}
            except: args = {}
            res = DISPATCH.get(tc.function.name, lambda a: "Unknown tool")(args)
            if isinstance(res, tuple) and res[0] == "SCREENSHOT":
                screenshot_path = res[1]; res = "Screenshot captured."
            messages.append({"role":"tool","tool_call_id":tc.id,"content":str(res)})
    _session.history = [m for m in messages if m.get("role") != "system"][-40:]
    return reply, screenshot_path

async def _run(prompt: str) -> tuple[str, str | None]:
    if _session.model == "gemini": return await _run_gemini(prompt)
    if _session.model == "groq":   return await _run_groq(prompt)
    return await _run_claude(prompt)

# ── Telegram bot ──────────────────────────────────────────────────────────────
async def _tg_main():
    try:
        from telegram import Update
        from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
    except ImportError:
        print("Installing python-telegram-bot...")
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "python-telegram-bot"], check=True)
        from telegram import Update
        from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes

    TOKEN      = os.environ.get("TELEGRAM_BOT_TOKEN")
    ALLOWED_ID = os.environ.get("TELEGRAM_ALLOWED_ID")

    if not TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not set. Get one from @BotFather.")
        return
    if not ALLOWED_ID:
        print("⚠️  TELEGRAM_ALLOWED_ID not set — bot will accept messages from ANYONE.")
        print("   Get your ID by messaging @userinfobot on Telegram.")

    def _auth(update: Update) -> bool:
        if not ALLOWED_ID: return True
        return str(update.effective_user.id) == str(ALLOWED_ID)

    async def _deny(update: Update):
        await update.message.reply_text("⛔ Unauthorized.")

    # ── Commands ──────────────────────────────────────────────────────────────
    async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not _auth(update): return await _deny(update)
        await update.message.reply_text(
            "👋 PC Agent online.\n"
            f"Model: {_session.model}\n\n"
            "Commands:\n"
            "/model claude|gemini|groq — switch model\n"
            "/reset — clear history\n"
            "/memories — list all memories\n"
            "/tasks — show heartbeat tasks\n"
            "/help — this message"
        )

    async def cmd_model(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not _auth(update): return await _deny(update)
        if not ctx.args:
            await update.message.reply_text(f"Current model: {_session.model}\nUsage: /model claude|gemini|groq")
            return
        m = ctx.args[0].lower()
        if m in ("claude","gemini","groq"):
            _session.model   = m
            _session.history = []
            await update.message.reply_text(f"✅ Switched to {m}. History cleared.")
        else:
            await update.message.reply_text("❌ Unknown model. Use: claude, gemini, or groq")

    async def cmd_reset(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not _auth(update): return await _deny(update)
        _session.history = []
        await update.message.reply_text("🔄 Conversation history cleared.")

    async def cmd_memories(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not _auth(update): return await _deny(update)
        await update.message.reply_text(mem_list()[:4000])

    async def cmd_tasks(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not _auth(update): return await _deny(update)
        hb = AGENT_DIR / "HEARTBEAT.md"
        text = hb.read_text(encoding="utf-8") if hb.exists() else "HEARTBEAT.md not found."
        await update.message.reply_text(text[:4000])

    async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        await cmd_start(update, ctx)

    # ── Message handler ───────────────────────────────────────────────────────
    async def on_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not _auth(update): return await _deny(update)
        prompt = update.message.text.strip()
        if not prompt: return

        await update.message.reply_text(f"⏳ [{_session.model}] thinking…")

        try:
            reply, screenshot = await _run(prompt)
            # Send screenshot as photo if one was taken
            if screenshot and Path(screenshot).exists():
                with open(screenshot, "rb") as f:
                    await update.message.reply_photo(photo=f, caption=reply[:1024] if reply else "Screenshot")
                Path(screenshot).unlink(missing_ok=True)
            else:
                # Split long replies into chunks (Telegram 4096 char limit)
                for i in range(0, max(1, len(reply)), 4000):
                    await update.message.reply_text(reply[i:i+4000] or "(no response)")
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {e}")

    # ── Build and run ─────────────────────────────────────────────────────────
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start",    cmd_start))
    app.add_handler(CommandHandler("model",    cmd_model))
    app.add_handler(CommandHandler("reset",    cmd_reset))
    app.add_handler(CommandHandler("memories", cmd_memories))
    app.add_handler(CommandHandler("tasks",    cmd_tasks))
    app.add_handler(CommandHandler("help",     cmd_help))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))

    print(f"✅ Telegram bot online. Model: {_session.model}")
    print(f"   Allowed user ID: {ALLOWED_ID or 'ANY (not restricted)'}")
    await app.run_polling(drop_pending_updates=True)

# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    for var, label in [("ANTHROPIC_API_KEY","Claude"),("TELEGRAM_BOT_TOKEN","Telegram")]:
        if not os.environ.get(var):
            print(f"⚠️  {var} not set — {label} will fail.")
    asyncio.run(_tg_main())