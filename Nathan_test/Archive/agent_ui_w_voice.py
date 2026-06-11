#!/usr/bin/env python3
"""
agent_ui.py
===========
Floating chat UI for the PC Agent — with optional voice I/O via Groq.

    python agent_ui.py

Shift+F9 global hotkey is registered by hotkey_launcher.py (run that once at startup).

Voice dependencies (only needed if voice features are enabled):
    pip install groq sounddevice scipy numpy
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import threading
import tkinter as tk
from dataclasses import dataclass
from pathlib import Path
from tkinter import font as tkfont

# ---------------------------------------------------------------------------
# Resolve agent path
# ---------------------------------------------------------------------------
AGENT_DIR = Path(__file__).resolve().parent
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

# ---------------------------------------------------------------------------
# Dependency checks
# ---------------------------------------------------------------------------
_MISSING = []
for _pkg, _pip in [
    ("anthropic",   "anthropic"),
    ("pydantic_ai", "pydantic-ai"),
    ("pyautogui",   "pyautogui"),
]:
    try:
        __import__(_pkg)
    except ImportError:
        _MISSING.append(_pip)

if _MISSING:
    sys.exit(f"❌  Run:  pip install {' '.join(_MISSING)}")

import pyautogui  # noqa: E402
pyautogui.PAUSE = 0.05

# ---------------------------------------------------------------------------
# Import agent tools
# ---------------------------------------------------------------------------
try:
    from python_agent import (
        UV, VENV_DIR, VENV_PYTHON,
        install_library, run_python, run_command, keyboard,
        _ensure_venv,
    )
    _ensure_venv()
except ImportError as exc:
    sys.exit(
        f"❌ Could not import python_agent.py: {exc}\n"
        "   Make sure agent_ui.py is in the same folder as python_agent.py"
    )

# ---------------------------------------------------------------------------
# pydantic-ai Agent
# ---------------------------------------------------------------------------
from pydantic_ai import Agent                           # noqa: E402
from pydantic_ai.models.anthropic import AnthropicModel # noqa: E402


@dataclass
class Deps:
    pass


_MODEL = AnthropicModel("claude-haiku-4-5-20251001")

agent: Agent[Deps, str] = Agent(
    _MODEL,
    deps_type=Deps,
    system_prompt=(
        f"You are a Windows PC automation assistant.\n\n"
        f"PERMANENT VENV: {VENV_DIR}\n"
        f"Package manager: uv\n\n"
        "Your four tools:\n"
        "1. install_library(library) — uv pip install. Blocks until done. Confirms version.\n"
        "2. run_python(code)         — Run Python in the permanent venv.\n"
        "3. run_command(command)     — Run PowerShell command. Returns output.\n"
        "4. keyboard(action, value)  — action=hotkey/press/type, value=keys or text.\n\n"
        "Be concise. Show relevant output."
    ),
)


@agent.tool_plain
def tool_install_library(library: str) -> str:
    return install_library(library)


@agent.tool_plain
def tool_run_python(code: str) -> str:
    return run_python(code)


@agent.tool_plain
def tool_run_command(command: str) -> str:
    return run_command(command)


@agent.tool_plain
def tool_keyboard(action: str, value: str) -> str:
    return keyboard(action, value)


# ---------------------------------------------------------------------------
# Persistent asyncio event loop
# ---------------------------------------------------------------------------
_loop = asyncio.new_event_loop()


def _start_loop(loop: asyncio.AbstractEventLoop) -> None:
    asyncio.set_event_loop(loop)
    loop.run_forever()


_loop_thread = threading.Thread(target=_start_loop, args=(_loop,), daemon=True)
_loop_thread.start()


# ---------------------------------------------------------------------------
# Voice helpers (lazy-loaded only if voice features are used)
# ---------------------------------------------------------------------------

GROQ_VOICES = ["autumn", "diana", "hannah", "austin", "daniel", "troy"]
RECORD_SECONDS = 5
RECORD_RATE = 16000

_groq_client = None

def _get_groq_client():
    global _groq_client
    if _groq_client is None:
        try:
            from groq import Groq
            _groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
        except ImportError:
            raise RuntimeError("groq package not installed. Run: pip install groq")
    return _groq_client


def _record_audio() -> str:
    """Record RECORD_SECONDS of mic audio, return path to temp wav file."""
    import tempfile
    import sounddevice as sd
    import scipy.io.wavfile as wav_io
    import numpy as np

    recording = sd.rec(
        int(RECORD_SECONDS * RECORD_RATE),
        samplerate=RECORD_RATE,
        channels=1,
        dtype='int16'
    )
    sd.wait()
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wav_io.write(tmp.name, RECORD_RATE, recording)
    return tmp.name


def _transcribe(audio_path: str) -> str:
    """Send audio to Groq Whisper, return transcript text."""
    client = _get_groq_client()
    with open(audio_path, "rb") as f:
        result = client.audio.transcriptions.create(
            file=f,
            model="whisper-large-v3-turbo",
            language="en",
            temperature=0.0,
        )
    return result.text


def _speak(text: str, voice: str) -> None:
    """Convert text to speech via Groq Orpheus TTS and play it."""
    import io
    import scipy.io.wavfile as wav_io
    import sounddevice as sd

    client = _get_groq_client()
    response = client.audio.speech.create(
        model="canopylabs/orpheus-v1-english",
        voice=voice,
        input=text,
        response_format="wav",
    )
    audio_bytes = io.BytesIO(response.read())
    sample_rate, data = wav_io.read(audio_bytes)
    sd.play(data, samplerate=sample_rate)
    sd.wait()


# ---------------------------------------------------------------------------
# Design tokens  (matches original palette exactly)
# ---------------------------------------------------------------------------

BG          = "#0a0a0c"
BG_INPUT    = "#131317"
ACCENT      = "#6c5ce7"
ACCENT_DIM  = "#2d2850"
ACCENT_HOT  = "#a29bfe"
TEXT        = "#dcd8f0"
TEXT_DIM    = "#5a566e"
TEXT_USER   = "#b8b0e8"
TEXT_AGENT  = "#98d4a0"
TEXT_ERR    = "#ff7675"
BORDER      = "#1e1c28"
SCROLLBAR   = "#252230"
BG_VOICE    = "#0e0e14"   # slightly distinct tray for voice controls

FONT_MONO   = ("Consolas", 11)
FONT_UI     = ("Segoe UI", 10)
FONT_SMALL  = ("Segoe UI", 8)
FONT_TITLE  = ("Segoe UI Semibold", 11)
FONT_TINY   = ("Segoe UI", 7)


# ---------------------------------------------------------------------------
# Main UI
# ---------------------------------------------------------------------------

class AgentUI:

    MAX_HISTORY_MESSAGES = 40

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("PC Agent")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w, h = 480, 760   # slightly taller to accommodate voice tray
        x = sw - w - 24
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.minsize(360, 440)

        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.0)
        self.root.overrideredirect(True)

        self._history: list = []
        self._running = False
        self._drag_x = 0
        self._drag_y = 0
        self._cmd_history: list[str] = []
        self._cmd_idx = -1

        # Voice state
        self._voice_input_var  = tk.BooleanVar(value=False)
        self._voice_output_var = tk.BooleanVar(value=False)
        self._voice_name_var   = tk.StringVar(value=GROQ_VOICES[0])
        self._recording        = False

        self._build_ui()
        self._bind_keys()
        self._fade_in()

    # ── UI construction ───────────────────────────────────────────────────

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg=BORDER, padx=1, pady=1)
        outer.pack(fill=tk.BOTH, expand=True)

        inner = tk.Frame(outer, bg=BG)
        inner.pack(fill=tk.BOTH, expand=True)

        self._build_titlebar(inner)
        tk.Frame(inner, bg=BORDER, height=1).pack(fill=tk.X)
        self._build_chat(inner)
        tk.Frame(inner, bg=BORDER, height=1).pack(fill=tk.X)
        self._build_voice_tray(inner)
        tk.Frame(inner, bg=BORDER, height=1).pack(fill=tk.X)
        self._build_statusbar(inner)
        tk.Frame(inner, bg=BORDER, height=1).pack(fill=tk.X)
        self._build_input(inner)

    def _build_titlebar(self, parent: tk.Frame) -> None:
        bar = tk.Frame(parent, bg=BG, height=38, cursor="fleur")
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)
        bar.bind("<ButtonPress-1>", self._drag_start)
        bar.bind("<B1-Motion>",     self._drag_move)

        tk.Frame(bar, bg=ACCENT, width=3).pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(
            bar, text="  ⬡  PC Agent",
            bg=BG, fg=TEXT, font=FONT_TITLE, anchor="w",
        ).pack(side=tk.LEFT, padx=(8, 0), fill=tk.Y)

        tk.Label(
            bar, text="haiku",
            bg=ACCENT_DIM, fg=ACCENT,
            font=FONT_SMALL, padx=6, pady=2,
        ).pack(side=tk.LEFT, padx=10)

        for symbol, handler, hover_fg in [
            ("✕", self._close,    TEXT_ERR),
            ("–", self._minimize, ACCENT_HOT),
        ]:
            lbl = tk.Label(
                bar, text=symbol,
                bg=BG, fg=TEXT_DIM,
                font=("Segoe UI", 12 if symbol == "✕" else 14),
                cursor="hand2", padx=10,
            )
            lbl.pack(side=tk.RIGHT, fill=tk.Y)
            lbl.bind("<Button-1>", lambda e, h=handler: h())
            lbl.bind("<Enter>",    lambda e, l=lbl, f=hover_fg: l.configure(fg=f))
            lbl.bind("<Leave>",    lambda e, l=lbl: l.configure(fg=TEXT_DIM))

    def _build_chat(self, parent: tk.Frame) -> None:
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill=tk.BOTH, expand=True)

        self.chat_text = tk.Text(
            frame,
            bg=BG, fg=TEXT,
            font=FONT_MONO,
            wrap=tk.WORD,
            bd=0, padx=14, pady=10,
            relief=tk.FLAT,
            state=tk.DISABLED,
            cursor="arrow",
            selectbackground=ACCENT_DIM,
        )
        self.chat_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        sb = tk.Scrollbar(frame, bg=BG, troughcolor=BG, width=6,
                          activebackground=SCROLLBAR)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_text.config(yscrollcommand=sb.set)
        sb.config(command=self.chat_text.yview)

        self.chat_text.tag_configure("you_label",   foreground=ACCENT,     font=FONT_SMALL)
        self.chat_text.tag_configure("you_text",    foreground=TEXT_USER,  font=FONT_MONO)
        self.chat_text.tag_configure("agent_label", foreground=TEXT_DIM,   font=FONT_SMALL)
        self.chat_text.tag_configure("agent_text",  foreground=TEXT_AGENT, font=FONT_MONO)
        self.chat_text.tag_configure("tool_text",   foreground=TEXT_DIM,   font=("Consolas", 9))
        self.chat_text.tag_configure("error_text",  foreground=TEXT_ERR,   font=FONT_MONO)
        self.chat_text.tag_configure("sep",         foreground=BORDER)
        self.chat_text.tag_configure("warn_text",   foreground="#fdcb6e",  font=FONT_SMALL)
        self.chat_text.tag_configure("voice_text",  foreground=ACCENT_HOT, font=FONT_SMALL)

        self._append("agent_label", "AGENT\n")
        self._append("agent_text",  "Ready. Ask me anything or tell me what to do on your PC.\n")
        self._append("sep",         "─" * 52 + "\n")

    def _build_voice_tray(self, parent: tk.Frame) -> None:
        """Voice controls: two checkboxes + voice dropdown."""
        tray = tk.Frame(parent, bg=BG_VOICE, pady=7, padx=12)
        tray.pack(fill=tk.X)

        # Section label
        tk.Label(
            tray, text="VOICE",
            bg=BG_VOICE, fg=TEXT_DIM,
            font=FONT_TINY,
        ).pack(side=tk.LEFT, padx=(0, 10))

        # ── Checkbox: voice input ────────────────────────────────────────
        self._mic_btn = tk.Checkbutton(
            tray,
            text="🎙 speech input",
            variable=self._voice_input_var,
            bg=BG_VOICE, fg=TEXT_DIM,
            selectcolor=ACCENT_DIM,
            activebackground=BG_VOICE,
            activeforeground=ACCENT_HOT,
            font=FONT_SMALL,
            bd=0,
            cursor="hand2",
            command=self._on_voice_input_toggle,
        )
        self._mic_btn.pack(side=tk.LEFT, padx=(0, 14))

        # ── Checkbox: voice output ───────────────────────────────────────
        self._spk_btn = tk.Checkbutton(
            tray,
            text="🔊 speak replies",
            variable=self._voice_output_var,
            bg=BG_VOICE, fg=TEXT_DIM,
            selectcolor=ACCENT_DIM,
            activebackground=BG_VOICE,
            activeforeground=ACCENT_HOT,
            font=FONT_SMALL,
            bd=0,
            cursor="hand2",
            command=self._on_voice_output_toggle,
        )
        self._spk_btn.pack(side=tk.LEFT, padx=(0, 14))

        # ── Voice dropdown ───────────────────────────────────────────────
        tk.Label(
            tray, text="voice:",
            bg=BG_VOICE, fg=TEXT_DIM,
            font=FONT_SMALL,
        ).pack(side=tk.LEFT)

        voice_menu = tk.OptionMenu(tray, self._voice_name_var, *GROQ_VOICES)
        voice_menu.config(
            bg=ACCENT_DIM, fg=ACCENT_HOT,
            activebackground=ACCENT_DIM,
            activeforeground=TEXT,
            font=FONT_SMALL,
            bd=0, relief=tk.FLAT,
            highlightthickness=0,
            cursor="hand2",
            padx=6,
        )
        voice_menu["menu"].config(
            bg=BG_INPUT, fg=TEXT,
            activebackground=ACCENT_DIM,
            activeforeground=ACCENT_HOT,
            font=FONT_SMALL,
            bd=0,
        )
        voice_menu.pack(side=tk.LEFT, padx=(4, 0))

        # mic activity indicator (hidden by default)
        self._mic_indicator = tk.Label(
            tray, text="● REC",
            bg=BG_VOICE, fg=TEXT_ERR,
            font=FONT_TINY,
        )
        # Don't pack yet — shown only while recording

    def _build_statusbar(self, parent: tk.Frame) -> None:
        bar = tk.Frame(parent, bg=BG_INPUT, height=24)
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)

        self.status_var = tk.StringVar(value="  idle")
        tk.Label(
            bar, textvariable=self.status_var,
            bg=BG_INPUT, fg=TEXT_DIM,
            font=FONT_SMALL, anchor="w",
        ).pack(side=tk.LEFT, fill=tk.Y, padx=4)

        tk.Label(
            bar, text=f"venv: {VENV_DIR.name}",
            bg=BG_INPUT, fg=ACCENT_DIM,
            font=FONT_SMALL,
        ).pack(side=tk.RIGHT, padx=8)

    def _build_input(self, parent: tk.Frame) -> None:
        frame = tk.Frame(parent, bg=BG_INPUT, pady=8, padx=10)
        frame.pack(fill=tk.X)

        tk.Label(
            frame, text="›",
            bg=BG_INPUT, fg=ACCENT,
            font=("Consolas", 18),
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.input_box = tk.Text(
            frame,
            bg=BG_INPUT, fg=TEXT,
            font=("Consolas", 12),
            bd=0, relief=tk.FLAT,
            insertbackground=ACCENT,
            selectbackground=ACCENT_DIM,
            height=3,
            wrap=tk.WORD,
        )
        self.input_box.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.input_box.focus_set()

        send_lbl = tk.Label(
            frame, text="⏎",
            bg=BG_INPUT, fg=ACCENT,
            font=("Segoe UI", 14),
            cursor="hand2", padx=6,
        )
        send_lbl.pack(side=tk.RIGHT)
        send_lbl.bind("<Button-1>", lambda e: self._submit())

    # ── Voice toggle handlers ─────────────────────────────────────────────

    def _on_voice_input_toggle(self) -> None:
        if self._voice_input_var.get():
            self._append("voice_text", "🎙 Voice input enabled — press Enter with empty box to record.\n")
            self._append("sep", "─" * 52 + "\n")
        else:
            self._append("voice_text", "🎙 Voice input disabled.\n")
            self._append("sep", "─" * 52 + "\n")

    def _on_voice_output_toggle(self) -> None:
        if self._voice_output_var.get():
            voice = self._voice_name_var.get()
            self._append("voice_text", f"🔊 Voice output enabled — using voice: {voice}.\n")
            self._append("sep", "─" * 52 + "\n")
        else:
            self._append("voice_text", "🔊 Voice output disabled.\n")
            self._append("sep", "─" * 52 + "\n")

    # ── Voice recording (blocking, run in thread) ─────────────────────────

    def _start_voice_input(self) -> None:
        """Record audio in a background thread, then submit the transcript."""
        if self._recording or self._running:
            return

        self._recording = True
        self._set_status(f"recording… ({RECORD_SECONDS}s)")
        self._mic_indicator.pack(side=tk.RIGHT, padx=8)

        def _worker():
            try:
                audio_path = _record_audio()
                self.root.after(0, self._set_status, "transcribing…")
                transcript = _transcribe(audio_path)
                os.unlink(audio_path)
                self.root.after(0, self._finish_voice_input, transcript)
            except Exception as exc:
                self.root.after(0, self._voice_error, exc)

        threading.Thread(target=_worker, daemon=True).start()

    def _finish_voice_input(self, transcript: str) -> None:
        self._recording = False
        self._mic_indicator.pack_forget()
        if not transcript.strip():
            self._set_status("idle")
            self._append("voice_text", "🎙 (no speech detected)\n")
            return
        # Show transcript in input box briefly, then submit
        self.input_box.delete("1.0", tk.END)
        self.input_box.insert("1.0", transcript)
        self._submit()

    def _voice_error(self, exc: Exception) -> None:
        self._recording = False
        self._mic_indicator.pack_forget()
        self._set_status("voice error")
        self._append("error_text", f"❌ Voice error: {exc}\n")
        self._append("sep", "─" * 52 + "\n")

    # ── TTS playback (blocking, run in thread) ────────────────────────────

    def _speak_reply(self, text: str) -> None:
        """Play TTS in a background thread so UI stays responsive."""
        voice = self._voice_name_var.get()
        self._set_status(f"speaking ({voice})…")

        def _worker():
            try:
                _speak(text, voice)
                self.root.after(0, self._set_status, "idle")
            except Exception as exc:
                self.root.after(0, self._voice_error, exc)

        threading.Thread(target=_worker, daemon=True).start()

    # ── Drag ─────────────────────────────────────────────────────────────

    def _drag_start(self, e: tk.Event) -> None:
        self._drag_x = e.x_root - self.root.winfo_x()
        self._drag_y = e.y_root - self.root.winfo_y()

    def _drag_move(self, e: tk.Event) -> None:
        self.root.geometry(f"+{e.x_root - self._drag_x}+{e.y_root - self._drag_y}")

    # ── Key bindings ─────────────────────────────────────────────────────

    def _bind_keys(self) -> None:
        self.input_box.bind("<Return>",       self._on_enter)
        self.input_box.bind("<Shift-Return>", self._on_shift_enter)
        self.input_box.bind("<Up>",           self._history_up)
        self.root.bind("<Escape>",            lambda e: self._close())

    def _on_enter(self, e: tk.Event) -> str:
        raw = self.input_box.get("1.0", tk.END).strip()
        # Empty input box + voice input enabled → record
        if not raw and self._voice_input_var.get():
            self._start_voice_input()
        else:
            self._submit()
        return "break"

    def _on_shift_enter(self, e: tk.Event) -> None:
        pass  # natural newline

    def _history_up(self, e: tk.Event) -> None:
        if not self._cmd_history:
            return
        self._cmd_idx = min(self._cmd_idx + 1, len(self._cmd_history) - 1)
        self.input_box.delete("1.0", tk.END)
        self.input_box.insert("1.0", self._cmd_history[-(self._cmd_idx + 1)])

    # ── Chat helpers ─────────────────────────────────────────────────────

    def _append(self, tag: str, text: str) -> None:
        self.chat_text.config(state=tk.NORMAL)
        self.chat_text.insert(tk.END, text, tag)
        self.chat_text.config(state=tk.DISABLED)
        self.chat_text.see(tk.END)

    def _set_status(self, text: str) -> None:
        self.status_var.set(f"  {text}")

    # ── History management ───────────────────────────────────────────────

    def _trim_history(self) -> None:
        if len(self._history) > self.MAX_HISTORY_MESSAGES:
            keep = self.MAX_HISTORY_MESSAGES // 2
            self._history = self._history[-keep:]
            self.root.after(
                0,
                lambda: self._append("warn_text", "⚠ History trimmed to fit context window.\n")
            )

    # ── Submit ───────────────────────────────────────────────────────────

    def _submit(self) -> None:
        raw = self.input_box.get("1.0", tk.END).strip()
        if not raw or self._running:
            return

        self.input_box.delete("1.0", tk.END)
        self._cmd_history.append(raw)
        self._cmd_idx = -1

        # Built-in commands
        if raw.lower() in ("clear", "cls"):
            self.chat_text.config(state=tk.NORMAL)
            self.chat_text.delete("1.0", tk.END)
            self.chat_text.config(state=tk.DISABLED)
            return

        if raw.lower() == "reset":
            self._history.clear()
            self._append("warn_text", "⚠ Conversation history cleared.\n")
            self._append("sep", "─" * 52 + "\n")
            return

        if raw.lower() == "packages":
            result = subprocess.run(
                [str(UV), "pip", "list", "--python", str(VENV_PYTHON)],
                capture_output=True, text=True,
            )
            self._append("you_label", "YOU\n")
            self._append("you_text",  raw + "\n")
            self._append("agent_label", "AGENT\n")
            self._append("agent_text",
                         result.stdout if result.stdout else result.stderr or "(no output)\n")
            self._append("sep", "─" * 52 + "\n")
            return

        self._append("you_label", "YOU\n")
        self._append("you_text",  raw + "\n\n")

        self._running = True
        self._set_status("thinking…")
        future = asyncio.run_coroutine_threadsafe(self._agent_task(raw), _loop)
        future.add_done_callback(self._on_future_done)

    # ── Future callback ───────────────────────────────────────────────────

    def _on_future_done(self, future) -> None:
        exc = future.exception()
        if exc is not None:
            self.root.after(0, self._handle_exception, exc)

    def _handle_exception(self, exc: Exception) -> None:
        msg = str(exc)
        if "authentication" in msg.lower() or "api_key" in msg.lower():
            display = "❌ API key error — check ANTHROPIC_API_KEY."
        elif "rate_limit" in msg.lower():
            display = "❌ Rate limited — please wait a moment."
        elif "context_length" in msg.lower() or "context window" in msg.lower():
            display = "❌ Context too long. Type 'reset' to clear history."
        else:
            display = f"❌ {exc}"

        self._append("agent_label", "AGENT\n")
        self._append("error_text",  display + "\n")
        self._append("sep", "─" * 52 + "\n")
        self._set_status("error")
        self._running = False

    # ── Agent runner ──────────────────────────────────────────────────────

    async def _agent_task(self, prompt: str) -> None:
        deps = Deps()
        self.root.after(0, self._set_status, "calling claude…")

        result = await agent.run(
            prompt,
            deps=deps,
            message_history=self._history,
        )

        calls: list[str] = []
        for msg in result.new_messages():
            if hasattr(msg, "parts"):
                for part in msg.parts:
                    if hasattr(part, "tool_name"):
                        args = getattr(part, "args", {})
                        arg_str = (
                            ", ".join(
                                f"{k}={repr(v)[:40]}" for k, v in args.items()
                            )
                            if isinstance(args, dict)
                            else str(args)[:60]
                        )
                        calls.append(f"  🔧 {part.tool_name}({arg_str})")

        self._history = result.all_messages()
        self._trim_history()

        output = result.output
        speak_output = self._voice_output_var.get()

        def _update() -> None:
            self._append("agent_label", "AGENT\n")
            self._append("agent_text",  output + "\n")
            if calls:
                self._append("tool_text", "\n".join(calls) + "\n")
            self._append("sep", "─" * 52 + "\n")
            self._set_status("idle")
            self._running = False

            # Trigger TTS after UI update if voice output is on
            if speak_output:
                self._speak_reply(output)

        self.root.after(0, _update)

    # ── Window controls ──────────────────────────────────────────────────

    def _fade_in(self, alpha: float = 0.0) -> None:
        alpha = min(alpha + 0.08, 0.97)
        self.root.attributes("-alpha", alpha)
        if alpha < 0.97:
            self.root.after(16, self._fade_in, alpha)

    def _close(self) -> None:
        _loop.call_soon_threadsafe(_loop.stop)
        self.root.destroy()

    def _minimize(self) -> None:
        self.root.overrideredirect(False)
        self.root.update_idletasks()
        self.root.iconify()

        def _restore_on_deiconify(event: tk.Event) -> None:
            self.root.overrideredirect(True)
            self.root.unbind("<Map>")

        self.root.bind("<Map>", _restore_on_deiconify)

    # ── Run ──────────────────────────────────────────────────────────────

    def run(self) -> None:
        self.root.mainloop()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("⚠️  ANTHROPIC_API_KEY not set — API calls will fail.")
    if not os.getenv("GROQ_API_KEY"):
        print("⚠️  GROQ_API_KEY not set — voice features will fail if enabled.")
    ui = AgentUI()
    ui.run()