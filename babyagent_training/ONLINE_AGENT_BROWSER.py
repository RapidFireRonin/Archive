#!/usr/bin/env python3
"""
internet_agent.py — Internet Browser Agent
Gemini 2.5 Flash-Lite drives Chromium via Playwright.

Threading model:
  browser_thread    — owns ALL Playwright objects, runs a job queue
  screenshot_thread — polls screenshots via the queue, stores in _latest_png
  agent_thread      — posts tool jobs to the queue
  Tk main thread    — reads _latest_png every 150ms via after(), NEVER blocks
"""
from __future__ import annotations
import base64, os, queue, sys, threading, tkinter as tk, time

for _p, _pip in [("PIL", "pillow"), ("google.genai", "google-genai")]:
    try: __import__(_p)
    except ImportError: sys.exit(f"pip install {_pip}")

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("pip install playwright\npython -m playwright install chromium")

from google import genai
from google.genai import types as gt
from PIL import Image, ImageTk
import io

# ── Config ─────────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY","")
MODEL          = "gemini-2.5-flash-lite"
LIVE_INTERVAL  = 0.6   # seconds between background screenshots

# ── Design ─────────────────────────────────────────────────────────────────
BG, BG2, BG3   = "#0b0c0e","#111318","#181b22"
BORDER         = "#1f2330"
TEAL,AMBER,RED,BLUE = "#00d4aa","#f0a500","#ff4d6a","#5b8fff"
TEXT,DIM,BRIGHT     = "#cdd6e8","#4a5168","#eef2ff"
MONO  = ("Courier New", 9)
TITLE = ("Courier New", 13)

# ── Gemini tool schema helpers ──────────────────────────────────────────────
def _s(d): return gt.Schema(type=gt.Type.STRING,  description=d)
def _i(d): return gt.Schema(type=gt.Type.INTEGER, description=d)
def _b(d): return gt.Schema(type=gt.Type.BOOLEAN, description=d)
def _o(**k): return gt.Schema(type=gt.Type.OBJECT, properties=k)

TOOLS = [gt.Tool(function_declarations=[
    gt.FunctionDeclaration(name="navigate",
        description="Navigate the browser to a URL.",
        parameters=_o(url=_s("Full URL including https://"))),
    gt.FunctionDeclaration(name="click",
        description="Click an element by CSS selector or visible text.",
        parameters=_o(selector=_s("CSS selector or text"),
                      method=_s("'css' or 'text'"))),
    gt.FunctionDeclaration(name="type_text",
        description="Type text into an input field.",
        parameters=_o(selector=_s("CSS selector of field"),
                      text=_s("Text to type"),
                      clear_first=_b("Clear field first (default true)"))),
    gt.FunctionDeclaration(name="press_key",
        description="Press a keyboard key e.g. Enter, Tab, Escape.",
        parameters=_o(key=_s("Key name"))),
    gt.FunctionDeclaration(name="scroll",
        description="Scroll the page up or down.",
        parameters=_o(direction=_s("'up' or 'down'"),
                      amount=_i("Pixels to scroll, default 400"))),
    gt.FunctionDeclaration(name="get_page_text",
        description="Extract all visible text from the current page.",
        parameters=gt.Schema(type=gt.Type.OBJECT, properties={})),
    gt.FunctionDeclaration(name="screenshot_verify",
        description="Take a screenshot and visually verify the browser state. "
                    "Call after EVERY action to confirm it worked.",
        parameters=_o(reason=_s("What you are verifying"))),
    gt.FunctionDeclaration(name="wait",
        description="Wait for a page load or animation to settle.",
        parameters=_o(ms=_i("Milliseconds to wait, max 5000"))),
    gt.FunctionDeclaration(name="task_complete",
        description="Signal that the task is fully done.",
        parameters=_o(summary=_s("What was accomplished"))),
])]

SYSTEM = """You are an internet browser agent controlling a real Chromium browser.
You have vision — screenshot_verify returns an actual image. READ it every time.

RULES:
1. After EVERY action (navigate, click, type, scroll) call screenshot_verify immediately.
2. Study the screenshot: check URL bar, page content, errors. Confirm the action worked.
3. If it failed, try an alternative approach. Never give up after one attempt.
4. Prefer Google for searches unless told otherwise.
5. Use get_page_text when you need fine-grained text the screenshot cannot show clearly.
6. End with task_complete only after you can see success confirmed in a screenshot.

PATTERN: action -> screenshot_verify (look at image) -> next action
Page blank or error? Call wait then screenshot_verify again.
Click missed? Switch method: 'text' instead of 'css' or vice versa.
Be decisive. The user watches the browser live."""


# ── Browser engine ──────────────────────────────────────────────────────────
class BrowserEngine:
    """
    One browser_thread owns all Playwright objects.
    A screenshot_thread polls frames at LIVE_INTERVAL and caches them.
    All other threads communicate via the job queue — they never block the UI.
    """

    def __init__(self, on_log=None):
        self._on_log     = on_log
        self._q          = queue.Queue()
        self._page       = None
        self._browser    = None
        self._pw         = None
        self.ready       = threading.Event()

        self._latest_png: bytes | None = None
        self._latest_url: str          = "about:blank"
        self._lock       = threading.Lock()

        threading.Thread(target=self._browser_thread, daemon=True).start()

    # ── browser thread: the ONLY place that touches Playwright ───────────────

    def _browser_thread(self):
        try:
            self._pw      = sync_playwright().start()
            self._browser = self._pw.chromium.launch(
                headless=False,
                args=["--window-size=1280,800",
                      "--window-position=40,40",
                      "--disable-blink-features=AutomationControlled"])
            ctx        = self._browser.new_context(
                            viewport={"width": 1280, "height": 800})
            self._page = ctx.new_page()
            self._page.goto("about:blank")
            self._log("sys", "Chromium ready")
            self.ready.set()
            # Start the background screenshot poller now that page exists
            threading.Thread(target=self._screenshot_thread, daemon=True).start()
        except Exception as e:
            self._log("error", f"Browser launch failed: {e}")
            self.ready.set()
            return

        while True:
            job = self._q.get()
            if job is None:
                break
            fn, box, ev = job
            try:
                box[0] = fn()
            except Exception as e:
                box[0] = (f"Error: {e}", None)
            finally:
                ev.set()

        try:
            self._browser.close()
            self._pw.stop()
        except Exception:
            pass

    # ── screenshot polling thread ─────────────────────────────────────────────

    def _screenshot_thread(self):
        """Runs forever. Posts screenshot jobs to the queue at LIVE_INTERVAL.
        Stores result in _latest_png — never blocks the UI."""
        while True:
            time.sleep(LIVE_INTERVAL)
            try:
                result = self._dispatch(self._grab_frame)
                if result:
                    png, url = result
                    if png:
                        with self._lock:
                            self._latest_png = png
                            self._latest_url = url or "about:blank"
            except Exception:
                pass

    def _grab_frame(self):
        """Runs on browser thread. Returns (png_bytes, url)."""
        if not self._page:
            return None, "about:blank"
        try:
            return self._page.screenshot(type="png"), self._page.url
        except Exception:
            return None, "about:blank"

    # ── helpers ───────────────────────────────────────────────────────────────

    def _dispatch(self, fn):
        """Post fn to browser thread, block until result, return it."""
        box, ev = [None], threading.Event()
        self._q.put((fn, box, ev))
        ev.wait()
        return box[0]

    def _log(self, kind, msg):
        if self._on_log:
            self._on_log(kind, msg)

    def _capture(self) -> bytes | None:
        """Take screenshot on browser thread and update cache. Returns bytes."""
        if not self._page:
            return None
        try:
            png = self._page.screenshot(type="png")
            url = self._page.url
            with self._lock:
                self._latest_png = png
                self._latest_url = url
            return png
        except Exception as e:
            self._log("error", f"Screenshot failed: {e}")
            return None

    # ── public API (safe from any thread) ─────────────────────────────────────

    def stop(self):
        self._q.put(None)

    def get_latest_frame(self):
        """Non-blocking. Returns (png_bytes_or_None, url_string)."""
        with self._lock:
            return self._latest_png, self._latest_url

    def execute_tool(self, name: str, args: dict) -> tuple[str, bytes | None]:
        return self._dispatch(lambda: self._run_tool(name, args))

    # ── tool implementations (run on browser thread) ──────────────────────────

    def _run_tool(self, name: str, args: dict) -> tuple[str, bytes | None]:
        p = self._page
        try:
            if name == "navigate":
                url = args["url"]
                if not url.startswith("http"):
                    url = "https://" + url
                self._log("action", f"navigate {url}")
                p.goto(url, wait_until="domcontentloaded", timeout=20000)
                p.wait_for_timeout(800)
                return f"Navigated to {url}. Title: {p.title()}", self._capture()

            elif name == "click":
                sel    = args["selector"]
                method = str(args.get("method", "css"))
                self._log("action", f"click [{method}] {sel[:60]}")
                if method == "text":
                    p.get_by_text(sel, exact=False).first.click(timeout=8000)
                else:
                    p.locator(sel).first.click(timeout=8000)
                p.wait_for_timeout(500)
                return f"Clicked '{sel}'", self._capture()

            elif name == "type_text":
                sel   = args["selector"]
                text  = args["text"]
                clear = args.get("clear_first", True)
                self._log("action", f"type -> {sel[:40]}: {text[:40]}")
                el = p.locator(sel).first
                if clear:
                    el.clear()
                el.type(text, delay=40)
                p.wait_for_timeout(300)
                return f"Typed '{text[:50]}'", self._capture()

            elif name == "press_key":
                key = args["key"]
                self._log("action", f"key: {key}")
                p.keyboard.press(key)
                p.wait_for_timeout(600)
                return f"Pressed {key}", self._capture()

            elif name == "scroll":
                direction = args["direction"]
                amount    = min(int(args.get("amount", 400)), 2000)
                self._log("action", f"scroll {direction} {amount}px")
                p.mouse.wheel(0, amount if direction == "down" else -amount)
                p.wait_for_timeout(400)
                return f"Scrolled {direction} {amount}px", self._capture()

            elif name == "get_page_text":
                self._log("action", "extract page text")
                text = p.evaluate("() => document.body.innerText") or ""
                return f"Page text ({len(text)} chars):\n{text[:6000]}", None

            elif name == "screenshot_verify":
                reason = args.get("reason", "verify")
                self._log("verify", reason)
                return f"URL: {p.url} | Title: {p.title()}", self._capture()

            elif name == "wait":
                ms = min(int(args.get("ms", 1000)), 5000)
                self._log("action", f"wait {ms}ms")
                p.wait_for_timeout(ms)
                return f"Waited {ms}ms", self._capture()

            elif name == "task_complete":
                summary = args.get("summary", "Done.")
                self._log("success", summary)
                return f"COMPLETE: {summary}", self._capture()

            else:
                return f"Unknown tool: {name}", None

        except Exception as e:
            self._log("error", f"[{name}] {e}")
            shot = None
            try: shot = self._capture()
            except Exception: pass
            return f"Error in {name}: {e}", shot


# ── Agent loop ──────────────────────────────────────────────────────────────
class AgentLoop:
    def __init__(self, browser: BrowserEngine, on_log=None, on_done=None):
        self._browser  = browser
        self._on_log   = on_log
        self._on_done  = on_done
        self._client   = genai.Client(api_key=GEMINI_API_KEY)
        self._running  = False
        # Persistent across tasks — agent remembers everything it has done
        self._history: list[gt.Content] = []
        self._task_count = 0

    def _log(self, kind, msg):
        if self._on_log: self._on_log(kind, msg)

    def run(self, task: str):
        self._running = True
        threading.Thread(target=self._loop, args=(task,), daemon=True).start()

    def stop(self):
        self._running = False

    def clear_memory(self):
        self._history.clear()
        self._task_count = 0
        self._log("sys", "Memory cleared.")

    def _loop(self, task: str):
        self._task_count += 1
        self._log("agent", f"Task #{self._task_count}: {task}")

        # Inject new task as a fresh user message into persistent history
        self._history.append(gt.Content(role="user",
            parts=[gt.Part.from_text(text=task)]))

        try:
            for turn in range(1, 31):
                if not self._running:
                    break
                self._log("sys", f"[turn {turn}] calling Gemini...")

                resp = self._client.models.generate_content(
                    model=MODEL,
                    contents=self._history,
                    config=gt.GenerateContentConfig(
                        system_instruction=SYSTEM,
                        tools=TOOLS,
                        max_output_tokens=4096))

                candidate = resp.candidates[0]
                self._history.append(candidate.content)

                for part in candidate.content.parts:
                    if hasattr(part, "text") and part.text and part.text.strip():
                        self._log("think", part.text.strip()[:300])

                calls = [p.function_call for p in candidate.content.parts
                         if hasattr(p, "function_call") and p.function_call]
                if not calls:
                    break

                result_parts: list[gt.Part] = []
                done = False
                for fc in calls:
                    fc_args = dict(fc.args) if fc.args else {}
                    text, shot = self._browser.execute_tool(fc.name, fc_args)
                    result_parts.append(gt.Part.from_function_response(
                        name=fc.name, response={"result": text}))
                    if shot:
                        result_parts.append(
                            gt.Part.from_bytes(data=shot, mime_type="image/png"))
                    if fc.name == "task_complete":
                        done = True

                self._history.append(gt.Content(role="user", parts=result_parts))
                if done:
                    break
            else:
                self._log("error", "Max turns reached.")

            # Trim history if it grows too long (keep last 60 turns)
            if len(self._history) > 60:
                self._history = self._history[-60:]
                self._log("sys", "History trimmed to last 60 turns.")

        except Exception as e:
            self._log("error", f"Agent error: {e}")
        finally:
            self._running = False
            if self._on_done: self._on_done()


# ── Main UI ─────────────────────────────────────────────────────────────────
class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Internet Agent - Gemini 2.5 Flash-Lite")
        self.root.configure(bg=BG)
        self.root.geometry("1100x820")
        self.root.minsize(900, 600)

        self._browser  = BrowserEngine(on_log=self._on_log)
        self._running  = False
        self._photo    = None  # keep ImageTk reference alive to prevent GC
        # Single persistent agent — retains memory across all tasks
        self._agent    = AgentLoop(browser=self._browser,
                                   on_log=self._on_log,
                                   on_done=self._on_done)

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self._set_status("launching browser...", AMBER)
        threading.Thread(target=self._await_ready, daemon=True).start()

    def _await_ready(self):
        self._browser.ready.wait(timeout=20)
        self.root.after(0, self._set_status, "ready", TEAL)
        self.root.after(0, self._ui_tick)

    # ── UI tick: reads cached frame, NEVER blocks ─────────────────────────────

    def _ui_tick(self):
        png, url = self._browser.get_latest_frame()
        if png:
            self._render(png)
            short = url[:65] + ("..." if len(url) > 65 else "")
            self._url_lbl.configure(text=short or "about:blank")
        self.root.after(150, self._ui_tick)

    def _render(self, png: bytes):
        try:
            img = Image.open(io.BytesIO(png))
            cw  = self._canvas.winfo_width()
            ch  = self._canvas.winfo_height()
            if cw < 10 or ch < 10:
                return
            img.thumbnail((cw, ch), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self._photo = photo
            self._canvas.delete("all")
            self._canvas.create_image(cw // 2, ch // 2, anchor="center", image=photo)
        except Exception:
            pass

    def _pulse(self):
        self._flash.place(relx=0, rely=0, relwidth=1)
        self.root.after(200, self._flash.place_forget)

    # ── build UI ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg=BG2, height=48)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)
        tk.Label(hdr, text="INTERNET AGENT", bg=BG2, fg=TEAL,
                 font=TITLE).pack(side=tk.LEFT, padx=18, pady=12)
        tk.Label(hdr, text="gemini-2.5-flash-lite", bg=BG2, fg=DIM,
                 font=MONO).pack(side=tk.LEFT, padx=(0, 14))
        self._stat = tk.Label(hdr, text="initializing", bg=BG2, fg=AMBER, font=MONO)
        self._stat.pack(side=tk.LEFT)
        stop_btn = tk.Label(hdr, text="[ STOP ]", bg=BG2, fg=RED,
                            font=MONO, cursor="hand2", padx=10)
        stop_btn.pack(side=tk.RIGHT, padx=12)
        stop_btn.bind("<Button-1>", lambda e: self._stop())

        tk.Frame(self.root, bg=BORDER, height=1).pack(fill=tk.X)

        # Body
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True)

        # Left: browser canvas
        left = tk.Frame(body, bg=BG3)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        bh = tk.Frame(left, bg=BG2, height=28)
        bh.pack(fill=tk.X)
        bh.pack_propagate(False)
        tk.Label(bh, text="LIVE BROWSER", bg=BG2, fg=DIM,
                 font=MONO).pack(side=tk.LEFT, padx=10, pady=6)
        self._url_lbl = tk.Label(bh, text="about:blank", bg=BG2, fg=DIM,
                                  font=MONO, anchor="w")
        self._url_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        self._canvas = tk.Canvas(left, bg="#050608", highlightthickness=0,
                                  cursor="crosshair")
        self._canvas.pack(fill=tk.BOTH, expand=True)
        # Verification flash overlay
        self._flash = tk.Frame(left, bg=BLUE, height=3)

        # Right: log + input (fixed width)
        right = tk.Frame(body, bg=BG, width=390)
        right.pack(side=tk.RIGHT, fill=tk.Y)
        right.pack_propagate(False)
        tk.Frame(right, bg=BORDER, width=1).pack(side=tk.LEFT, fill=tk.Y)

        panel = tk.Frame(right, bg=BG)
        panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        lh = tk.Frame(panel, bg=BG2, height=28)
        lh.pack(fill=tk.X)
        lh.pack_propagate(False)
        tk.Label(lh, text="AGENT LOG", bg=BG2, fg=DIM,
                 font=MONO).pack(side=tk.LEFT, padx=10, pady=6)
        mem = tk.Label(lh, text="forget", bg=BG2, fg=DIM, font=MONO, cursor="hand2")
        mem.pack(side=tk.RIGHT, padx=4)
        mem.bind("<Button-1>", lambda e: self._forget())
        mem.bind("<Enter>", lambda e: mem.configure(fg=AMBER))
        mem.bind("<Leave>", lambda e: mem.configure(fg=DIM))
        clr = tk.Label(lh, text="clear", bg=BG2, fg=DIM, font=MONO, cursor="hand2")
        clr.pack(side=tk.RIGHT, padx=4)
        clr.bind("<Button-1>", lambda e: self._clear_log())

        lf = tk.Frame(panel, bg=BG)
        lf.pack(fill=tk.BOTH, expand=True)
        self._log_w = tk.Text(lf, bg=BG, fg=TEXT, font=MONO, wrap=tk.WORD,
                               bd=0, padx=10, pady=8, state=tk.DISABLED,
                               selectbackground=BORDER, relief=tk.FLAT)
        self._log_w.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(lf, bg=BG, troughcolor=BG, width=4,
                           activebackground=BORDER, relief=tk.FLAT, bd=0)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self._log_w.config(yscrollcommand=sb.set)
        sb.config(command=self._log_w.yview)

        for tag, fg, bold in [
            ("sys",     DIM,    False),
            ("agent",   TEXT,   False),
            ("action",  TEAL,   True),
            ("verify",  BLUE,   False),
            ("think",   AMBER,  False),
            ("success", TEAL,   True),
            ("error",   RED,    False),
            ("you",     BRIGHT, False),
        ]:
            self._log_w.tag_configure(
                tag, foreground=fg,
                font=("Courier New", 9, "bold") if bold else MONO)

        tk.Frame(panel, bg=BORDER, height=1).pack(fill=tk.X)

        # Task input
        inp = tk.Frame(panel, bg=BG2, pady=10, padx=10)
        inp.pack(fill=tk.X)
        tk.Label(inp, text="TASK", bg=BG2, fg=DIM,
                 font=MONO).pack(anchor="w", pady=(0, 4))
        self._task_box = tk.Text(inp, bg=BG3, fg=BRIGHT, font=MONO, bd=0,
                                  padx=8, pady=8, height=4, wrap=tk.WORD,
                                  insertbackground=TEAL, selectbackground=BORDER,
                                  relief=tk.FLAT)
        self._task_box.pack(fill=tk.X)
        self._task_box.insert("1.0",
            "Search Google for the latest AI news and summarize the top 3 stories.")
        self._task_box.bind("<Control-Return>", lambda e: self._submit())
        tk.Label(inp, text="Ctrl+Enter to run", bg=BG2, fg=DIM,
                 font=("Courier New", 8)).pack(anchor="e", pady=(3, 6))

        self._btn = tk.Label(inp, text="  RUN TASK", bg=TEAL, fg=BG,
                              font=("Courier New", 10, "bold"),
                              cursor="hand2", padx=14, pady=8)
        self._btn.pack(fill=tk.X)
        self._btn.bind("<Button-1>", lambda e: self._submit())
        self._btn.bind("<Enter>",    lambda e: self._btn.configure(bg=BRIGHT))
        self._btn.bind("<Leave>",    lambda e: self._btn.configure(bg=TEAL))

    # ── log helpers ───────────────────────────────────────────────────────────

    def _on_log(self, kind: str, msg: str):
        self.root.after(0, self._write_log, kind, msg)

    def _write_log(self, kind: str, msg: str):
        self._log_w.config(state=tk.NORMAL)
        ts  = time.strftime("%H:%M:%S")
        pre = {"action":  f"[{ts}] -> ",
               "verify":  f"[{ts}] ok ",
               "success": f"[{ts}] ** ",
               "error":   f"[{ts}] !! ",
               "think":   f"[{ts}] .. ",
               "you":     f"[{ts}] >> ",
               }.get(kind, f"[{ts}]    ")
        self._log_w.insert(tk.END, pre + msg + "\n", kind)
        self._log_w.config(state=tk.DISABLED)
        self._log_w.see(tk.END)
        # Flash verify bar on verification screenshots
        if kind == "verify":
            self.root.after(0, self._pulse)

    def _clear_log(self):
        self._log_w.config(state=tk.NORMAL)
        self._log_w.delete("1.0", tk.END)
        self._log_w.config(state=tk.DISABLED)

    # ── status / submit / stop / close ────────────────────────────────────────

    def _forget(self):
        """Wipe agent memory so next task starts fresh."""
        self._agent.clear_memory()
        self._write_log("sys", "Agent memory cleared.")

    def _set_status(self, text: str, color: str = DIM):
        self._stat.configure(text=f"  {text}", fg=color)

    def _submit(self):
        if self._running:
            return
        task = self._task_box.get("1.0", tk.END).strip()
        if not task:
            return
        if not GEMINI_API_KEY:
            self._write_log("error", "GEMINI_API_KEY not set.")
            return
        self._running = True
        self._set_status("running...", AMBER)
        self._btn.configure(bg=BG3, fg=DIM, text="  RUNNING...")
        self._write_log("you", task)
        self._agent.run(task)

    def _stop(self):
        if self._agent:
            self._agent.stop()
        self._running = False
        self._set_status("stopped", RED)
        self._btn.configure(bg=TEAL, fg=BG, text="  RUN TASK")
        self._write_log("sys", "Stopped by user.")

    def _on_done(self):
        self._running = False
        self.root.after(0, self._set_status, "ready", TEAL)
        self.root.after(0, self._btn.configure,
                        {"bg": TEAL, "fg": BG, "text": "  RUN TASK"})

    def _close(self):
        if self._agent:
            self._agent.stop()
        self._browser.stop()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    if not GEMINI_API_KEY:
        print("WARNING: GEMINI_API_KEY not set.")
    App().run()