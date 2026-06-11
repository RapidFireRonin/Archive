#!/usr/bin/env python3
"""
watcher.py — File drop watcher for PC Agent
=============================================
Watches a folder for new files. When a file appears, it's automatically
sent to the agent for processing based on its type.

SETUP:
  pip install watchdog anthropic

USAGE:
  python watcher.py
  — drop any file into the WATCH_DIR folder and the agent handles it

SUPPORTED FILE TYPES:
  .txt  → summarize and file contents
  .md   → summarize markdown document
  .pdf  → extract and summarize (requires pdfplumber: pip install pdfplumber)
  .csv  → analyze data, show row count, column names, summary stats
  .py   → review code, describe what it does, flag any issues
  .jpg/.png/.jpeg → describe image contents (Gemini only — falls back to filename)
  .docx → extract and summarize (requires python-docx: pip install python-docx)
  any   → generic: filename, size, extension reported

WATCH FOLDER:
  Default: babyagent_training/dropzone/
  Change WATCH_DIR below.

OUTPUT:
  Results are written to watcher_log.txt
  Windows toast notification shown for each processed file (if plyer installed)
  Optionally send results to Telegram (set TELEGRAM_BOT_TOKEN + TELEGRAM_ALLOWED_ID)
"""
from __future__ import annotations
import os, sys, time, datetime, threading
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────
AGENT_DIR  = Path(__file__).resolve().parent
WATCH_DIR  = AGENT_DIR / "dropzone"     # ← change this if you want a different folder
WATCH_LOG  = AGENT_DIR / "watcher_log.txt"
GEMINI_MODEL = "gemini-3.1-flash-lite-preview"
MAX_TOKENS   = 2048
# Set to True to also forward results to Telegram (requires telegram_channel.py setup)
FORWARD_TO_TELEGRAM = False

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

# ── Logging ───────────────────────────────────────────────────────────────────
def _log(msg: str):
    ts   = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(WATCH_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# ── Notification ──────────────────────────────────────────────────────────────
def _notify(title: str, message: str):
    try:
        from plyer import notification
        notification.notify(title=title, message=message[:200],
                            app_name="PC Agent Watcher", timeout=8)
    except Exception:
        pass

# ── Telegram forward ──────────────────────────────────────────────────────────
def _telegram_send(message: str):
    if not FORWARD_TO_TELEGRAM: return
    token  = os.environ.get("TELEGRAM_BOT_TOKEN")
    uid    = os.environ.get("TELEGRAM_ALLOWED_ID")
    if not token or not uid: return
    try:
        import requests
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      json={"chat_id": uid, "text": message[:4000]}, timeout=10)
    except Exception as e:
        _log(f"Telegram forward error: {e}")

# ── File content extractors ───────────────────────────────────────────────────
def _extract_txt(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        return text[:8000]   # cap at 8k chars
    except Exception as e:
        return f"Could not read file: {e}"

def _extract_pdf(path: Path) -> str:
    try:
        import pdfplumber
        text = ""
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages[:10]:   # first 10 pages
                text += (page.extract_text() or "") + "\n"
        return text[:8000] if text.strip() else "PDF appears to have no extractable text."
    except ImportError:
        return f"[PDF - install pdfplumber to extract text: pip install pdfplumber]\nFile: {path.name}, Size: {path.stat().st_size} bytes"
    except Exception as e:
        return f"PDF extraction error: {e}"

def _extract_csv(path: Path) -> str:
    try:
        import csv
        rows = []
        with open(path, encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                rows.append(row)
                if i > 50: break
        if not rows: return "Empty CSV."
        headers   = rows[0]
        row_count = len(rows) - 1
        preview   = "\n".join([",".join(r) for r in rows[:6]])
        return f"Columns: {headers}\nRows: {row_count}\nPreview:\n{preview}"
    except Exception as e:
        return f"CSV read error: {e}"

def _extract_docx(path: Path) -> str:
    try:
        from docx import Document
        doc  = Document(path)
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return text[:8000] if text else "DOCX appears empty."
    except ImportError:
        return f"[DOCX - install python-docx: pip install python-docx]\nFile: {path.name}"
    except Exception as e:
        return f"DOCX extraction error: {e}"

def _extract_py(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")[:8000]

def _extract_generic(path: Path) -> str:
    stat = path.stat()
    return (f"File: {path.name}\n"
            f"Type: {path.suffix or 'unknown'}\n"
            f"Size: {stat.st_size:,} bytes\n"
            f"Modified: {datetime.datetime.fromtimestamp(stat.st_mtime)}")

# ── Prompt builder ────────────────────────────────────────────────────────────
def _build_prompt(path: Path) -> str:
    ext = path.suffix.lower()
    name = path.name

    if ext in (".txt", ".md"):
        content = _extract_txt(path)
        return f'New file dropped: "{name}"\n\nContents:\n{content}\n\nPlease summarize this document concisely.'

    elif ext == ".pdf":
        content = _extract_pdf(path)
        return f'New PDF dropped: "{name}"\n\nExtracted text:\n{content}\n\nSummarize this document in 3-5 bullet points.'

    elif ext == ".csv":
        content = _extract_csv(path)
        return f'New CSV dropped: "{name}"\n\n{content}\n\nDescribe this dataset: what it contains, how many rows, and any notable patterns.'

    elif ext in (".py", ".js", ".ts", ".sh", ".bat", ".ps1"):
        content = _extract_py(path)
        return f'New code file dropped: "{name}"\n\nCode:\n```\n{content}\n```\n\nDescribe what this code does and flag any obvious issues.'

    elif ext in (".docx",):
        content = _extract_docx(path)
        return f'New Word document dropped: "{name}"\n\nContents:\n{content}\n\nSummarize this document concisely.'

    elif ext in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        return f'New image dropped: "{name}" ({path.stat().st_size:,} bytes)\nDescribe what this image likely contains based on its filename and any context you can infer.'

    else:
        content = _extract_generic(path)
        return f'New file dropped into the agent dropzone:\n{content}\n\nWhat can you tell me about this file?'

# ── Agent call ────────────────────────────────────────────────────────────────
def _process_file(path: Path) -> str:
    from google import genai
    from google.genai import types as gt

    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        return "❌ GEMINI_API_KEY not set."

    client = genai.Client(api_key=key)
    prompt = _build_prompt(path)

    # For image files, send the actual image bytes to Gemini
    ext = path.suffix.lower()
    if ext in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        mime = {".jpg":"image/jpeg",".jpeg":"image/jpeg",
                ".png":"image/png",".gif":"image/gif",".webp":"image/webp"}
        with open(path, "rb") as f:
            img_bytes = f.read()
        contents = [
            gt.Part.from_bytes(data=img_bytes, mime_type=mime.get(ext, "image/jpeg")),
            gt.Part.from_text(text="Describe what is in this image concisely.")
        ]
    else:
        contents = [gt.Part.from_text(text=prompt)]

    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=gt.GenerateContentConfig(
            system_instruction="You are a file analysis assistant. Be concise and practical. No preamble."
        )
    )
    return resp.text.strip()

# ── Already-processed tracker ─────────────────────────────────────────────────
_processed: set[str] = set()

def _handle_new_file(path: Path):
    key = str(path)
    if key in _processed: return
    _processed.add(key)

    # Wait briefly to ensure file is fully written
    time.sleep(1.5)

    if not path.exists():
        _log(f"File disappeared before processing: {path.name}")
        return

    _log(f"📄 New file: {path.name} ({path.stat().st_size:,} bytes)")

    try:
        result = _process_file(path)
        _log(f"✅ Result for {path.name}:\n{result}")
        _notify(f"📄 {path.name}", result[:200])

        # Write result as a sidecar .result.txt file
        result_path = path.with_suffix(path.suffix + ".result.txt")
        result_path.write_text(
            f"File: {path.name}\nProcessed: {datetime.datetime.now()}\n\n{result}\n",
            encoding="utf-8"
        )
        _log(f"   Result saved to: {result_path.name}")
        _telegram_send(f"📄 *{path.name}*\n\n{result}")

    except Exception as e:
        _log(f"❌ Error processing {path.name}: {e}")

# ── Watchdog event handler ─────────────────────────────────────────────────────
def _start_watcher():
    try:
        from watchdog.observers import Observer
        from watchdog.events import FileSystemEventHandler
    except ImportError:
        _log("Installing watchdog...")
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "watchdog"], check=True)
        from watchdog.observers import Observer
        from watchdog.events import FileSystemEventHandler

    class Handler(FileSystemEventHandler):
        def on_created(self, event):
            if event.is_directory: return
            path = Path(event.src_path)
            # Ignore hidden files, temp files, and result files
            if path.name.startswith(".") or path.name.startswith("~"):     return
            if path.suffix in (".tmp", ".part", ".crdownload"):            return
            if path.name.endswith(".result.txt"):                          return
            threading.Thread(target=_handle_new_file, args=(path,), daemon=True).start()

        def on_moved(self, event):
            # Also catch files moved/saved into the folder
            if event.is_directory: return
            path = Path(event.dest_path)
            if path.parent.resolve() == WATCH_DIR.resolve():
                threading.Thread(target=_handle_new_file, args=(path,), daemon=True).start()

    observer = Observer()
    observer.schedule(Handler(), str(WATCH_DIR), recursive=False)
    observer.start()
    return observer

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    WATCH_DIR.mkdir(parents=True, exist_ok=True)
    _log("═" * 60)
    _log("PC Agent File Watcher starting up.")
    _log(f"Watching: {WATCH_DIR}")
    _log(f"Log file: {WATCH_LOG}")
    _log(f"Telegram forward: {'ON' if FORWARD_TO_TELEGRAM else 'OFF'}")
    _log("Drop any file into the watch folder to process it automatically.")

    if not os.environ.get("ANTHROPIC_API_KEY"):
        _log("⚠️  ANTHROPIC_API_KEY not set — agent calls will fail.")

    # Process any files already sitting in the folder on startup
    existing = [f for f in WATCH_DIR.iterdir() if f.is_file()
                and not f.name.endswith(".result.txt") and not f.name.startswith(".")]
    if existing:
        _log(f"Found {len(existing)} existing file(s) in dropzone — processing...")
        for f in existing:
            threading.Thread(target=_handle_new_file, args=(f,), daemon=True).start()

    observer = _start_watcher()
    _log("Watcher active. Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        _log("Watcher stopped.")
    observer.join()

if __name__ == "__main__":
    main()