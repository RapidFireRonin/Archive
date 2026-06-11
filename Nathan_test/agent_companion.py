#!/usr/bin/env python3
"""
agent_companion_ui.py  —  Agent Companion  (UI layer only)
===========================================================
Configuration, monitoring, and control window for NathanApp.
All engine logic lives in agent_guardian.py.

TWO OPERATING MODES  (auto-detected, no flags needed)
------------------------------------------------------
  INTEGRATED   guardian engine runs in-process alongside the UI.
               Default when no external guardian is detected.
               All controls call guardian functions directly.

  EXTERNAL     guardian is already running as a separate process
               (spawned by the "Launch" button or started manually).
               Controls send JSON commands via guardian_cmd.json.
               Status is read from guardian_status.json.

The UI transparently switches between modes — you don't need to
think about it.

Usage
-----
  python agent_companion_ui.py          # UI + integrated engine
  # or click "🚀 Launch Background Guardian" inside the UI for
  # a truly headless guardian subprocess (survives UI close).

Place in the same folder as agent_guardian.py & python_agent.py.
"""
from __future__ import annotations
import json, os, subprocess, sys, threading, time
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

# ── Import guardian engine ──────────────────────────────────────────────────
#    This also triggers _bootstrap() so dependencies are installed.
try:
    import agent_guardian as _G
except ImportError as e:
    sys.exit(
        f"❌ Could not import agent_guardian.py: {e}\n"
        "   Place agent_companion_ui.py in the same folder as agent_guardian.py"
    )

# Convenience aliases for all public guardian symbols
AGENT_DIR     = _G.AGENT_DIR
HEARTBEAT_MD  = _G.HEARTBEAT_MD
HEARTBEAT_LOG = _G.HEARTBEAT_LOG
MEMORY_DB     = _G.MEMORY_DB
STATUS_FILE   = _G.STATUS_FILE
CMD_FILE      = _G.CMD_FILE

import psutil  # available after guardian bootstrap

# ── Design tokens ────────────────────────────────────────────────────────────
BG         = "#0a0a0c"
BG_INPUT   = "#131317"
BG_PANEL   = "#0e0e14"
BG_ROW     = "#0f0f16"
BG_ROW_ALT = "#111118"
BG_SEC     = "#0c0c12"
ACCENT     = "#6c5ce7"
ACCENT_DIM = "#2d2850"
ACCENT_HOT = "#a29bfe"
GEM        = "#1a73e8"
GEM_DIM    = "#0d2a4a"
GEM_HOT    = "#74aaff"
GREEN      = "#98d4a0"
GREEN_DIM  = "#1a3320"
RED        = "#ff7675"
RED_DIM    = "#3a1010"
WARN       = "#fdcb6e"
WARN_DIM   = "#3a2d10"
TEXT       = "#dcd8f0"
TEXT_DIM   = "#5a566e"
BORDER     = "#1e1c28"
SCROLLBAR  = "#252230"

FONT_MONO  = ("Consolas",  10)
FONT_SMALL = ("Segoe UI",   8)
FONT_TITLE = ("Segoe UI Semibold", 11)
FONT_TINY  = ("Segoe UI",   7)
FONT_BOLD  = ("Segoe UI Semibold", 9)

# ── Tooltip ───────────────────────────────────────────────────────────────────
class Tooltip:
    _active: "Tooltip | None" = None

    def __init__(self, widget: tk.Widget, text: str, delay: int = 500):
        self._widget = widget
        self._text   = text
        self._delay  = delay
        self._job    = None
        self._win    = None
        widget.bind("<Enter>",  self._sched, add="+")
        widget.bind("<Leave>",  self._cancel, add="+")
        widget.bind("<Button>", self._cancel, add="+")

    def _sched(self, _=None):
        self._cancel()
        self._job = self._widget.after(self._delay, self._show)

    def _cancel(self, _=None):
        if self._job:
            self._widget.after_cancel(self._job); self._job = None
        if self._win:
            try: self._win.destroy()
            except Exception: pass
            self._win = None
        if Tooltip._active is self:
            Tooltip._active = None

    def _show(self):
        if Tooltip._active and Tooltip._active is not self:
            Tooltip._active._cancel()
        Tooltip._active = self
        x = self._widget.winfo_rootx() + 14
        y = self._widget.winfo_rooty() + self._widget.winfo_height() + 4
        self._win = tw = tk.Toplevel(self._widget)
        tw.wm_overrideredirect(True)
        tw.attributes("-topmost", True)
        tw.geometry(f"+{x}+{y}")
        outer = tk.Frame(tw, bg=ACCENT_DIM, padx=1, pady=1); outer.pack()
        tk.Label(outer, text=self._text, bg=BG_INPUT, fg=ACCENT_HOT,
                 font=FONT_SMALL, padx=10, pady=5,
                 wraplength=300, justify=tk.LEFT).pack()


def tip(widget: tk.Widget, text: str) -> None:
    Tooltip(widget, text)


# ── Collapsible section ───────────────────────────────────────────────────────
class Section:
    def __init__(self, parent, label: str, subtitle: str = "",
                 collapsed: bool = False, color: str = ACCENT,
                 tooltip_text: str = ""):
        self._collapsed = collapsed
        self.frame = tk.Frame(parent, bg=BG)
        hdr = tk.Frame(self.frame, bg=BG_SEC, cursor="hand2")
        hdr.pack(fill=tk.X)
        tk.Frame(hdr, bg=color, width=2).pack(side=tk.LEFT, fill=tk.Y)
        self._arrow = tk.Label(hdr, text="▸" if collapsed else "▾",
                               bg=BG_SEC, fg=color, font=FONT_TINY, padx=6)
        self._arrow.pack(side=tk.LEFT)
        tk.Label(hdr, text=label, bg=BG_SEC, fg=TEXT_DIM,
                 font=FONT_TINY).pack(side=tk.LEFT)
        if subtitle:
            tk.Label(hdr, text=subtitle, bg=BG_SEC, fg=TEXT_DIM,
                     font=("Segoe UI", 6), padx=6).pack(side=tk.LEFT)
        self.body = tk.Frame(self.frame, bg=BG)
        if not collapsed:
            self.body.pack(fill=tk.X)
        for w in (hdr, self._arrow):
            w.bind("<Button-1>", self._toggle)
        if tooltip_text:
            tip(hdr, tooltip_text)

    def pack(self, **kw): self.frame.pack(**kw)

    def _toggle(self, _=None):
        self._collapsed = not self._collapsed
        if self._collapsed:
            self.body.pack_forget(); self._arrow.configure(text="▸")
        else:
            self.body.pack(fill=tk.X); self._arrow.configure(text="▾")


# ══════════════════════════════════════════════════════════════════════════════
#  Companion UI
# ══════════════════════════════════════════════════════════════════════════════
class CompanionUI:
    """
    Full companion window.

    Auto-detects whether an external guardian subprocess is already
    running and adapts all controls to either direct function calls
    (integrated) or file-based IPC (external).
    """

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Agent Companion")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w, h   = 480, 720
        self.root.geometry(f"{w}x{h}+{sw - w - 30}+{(sh - h) // 2}")
        self.root.minsize(360, 400)
        self.root.attributes("-topmost", True, "-alpha", 0.0)
        self.root.overrideredirect(True)

        # ── Runtime state ──────────────────────────────────────────────────
        self._compact          = False
        self._drag_x           = self._drag_y = 0
        self._editing_task:    dict | None = None
        self._stat_bars:       dict = {}
        self._stat_lbl:        dict = {}
        self._sub_lbl:         dict = {}
        self._external_mode:   bool = False   # set by _check_mode()
        self._external_pid:    int | None = None
        self._log_file_pos:    int = 0
        self._guardian_proc:   subprocess.Popen | None = None  # our spawned subprocess

        self._build_ui()
        self._fade_in()
        self._refresh_tasks()
        self._start_polls()

    # ══════════════════════════════════════════════════════════════════════
    #  MODE DETECTION & IPC
    # ══════════════════════════════════════════════════════════════════════

    def _check_mode(self) -> bool:
        """
        Returns True if an external guardian subprocess is alive.
        Sets self._external_mode and self._external_pid accordingly.
        """
        try:
            if not STATUS_FILE.exists():
                self._external_mode = False
                self._external_pid  = None
                return False
            data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
            pid  = data.get("pid")
            ts   = float(data.get("ts", 0))
            # Status file must be fresh and PID must not be ours
            if time.time() - ts > 15 or pid == os.getpid():
                self._external_mode = False
                self._external_pid  = None
                return False
            proc = psutil.Process(pid)
            alive = proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
            self._external_mode = alive
            self._external_pid  = pid if alive else None
            return alive
        except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
            self._external_mode = False
            self._external_pid  = None
            return False

    def _get_guardian_status(self) -> dict:
        """Return a normalised status dict regardless of mode."""
        if self._external_mode:
            try:
                return json.loads(STATUS_FILE.read_text(encoding="utf-8"))
            except Exception:
                return {"running": False, "next_run_ts": 0,
                        "last_run": "never", "pid": None, "interval": _G._cfg["interval_minutes"]}
        else:
            return {
                "pid":         os.getpid(),
                "running":     _G._sched_running,
                "next_run_ts": _G._next_run_ts,
                "last_run":    _G._last_run_str,
                "interval":    _G._cfg["interval_minutes"],
            }

    def _send_cmd(self, cmd: str, value=None) -> None:
        """
        Send a control command.
        Integrated  → direct function call on the guardian module.
        External    → write guardian_cmd.json for subprocess to consume.
        """
        if self._external_mode:
            payload: dict = {"cmd": cmd, "ts": time.time()}
            if value is not None:
                payload["value"] = value
            try:
                CMD_FILE.write_text(json.dumps(payload), encoding="utf-8")
            except Exception as e:
                self._append_log(f"❌ IPC write error: {e}\n", "err")
        else:
            # Integrated mode — direct calls
            if   cmd == "start":
                _G.start_scheduler()
            elif cmd == "stop":
                _G.stop_scheduler()
            elif cmd == "run_now":
                _G.run_once_bg()
            elif cmd == "set_interval" and value is not None:
                try:
                    _G.reload_interval(int(value))
                except (ValueError, TypeError):
                    pass

    # ── Launch / kill external guardian subprocess ─────────────────────────
    def _launch_guardian(self) -> None:
        if self._check_mode():
            self._append_log("ℹ  External guardian already running.\n", "warn")
            return
        guardian_path = AGENT_DIR / "agent_guardian.py"
        if not guardian_path.exists():
            self._append_log("❌ agent_guardian.py not found in agent folder.\n", "err")
            return
        # On Windows, pythonw.exe → no console window
        if sys.platform == "win32":
            python = Path(sys.executable).parent / "pythonw.exe"
            python = str(python) if python.exists() else sys.executable
        else:
            python = sys.executable
        try:
            flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            self._guardian_proc = subprocess.Popen(
                [python, str(guardian_path), "--headless"],
                creationflags=flags,
            )
            self._append_log(
                f"🚀 Launched external guardian (PID {self._guardian_proc.pid})\n"
                "   Running independently — survives UI close.\n",
                "ok",
            )
            # Give it a moment to write its status file
            self.root.after(2000, self._sync_mode_indicator)
        except Exception as e:
            self._append_log(f"❌ Failed to launch guardian: {e}\n", "err")

    def _kill_guardian(self) -> None:
        if not self._check_mode():
            self._append_log("ℹ  No external guardian is running.\n", "warn")
            return
        if not messagebox.askyesno(
            "Kill Guardian",
            f"Terminate background guardian process (PID {self._external_pid})?",
            parent=self.root,
        ):
            return
        try:
            self._send_cmd("quit")            # polite request first
            self.root.after(2000, self._force_kill_if_still_running)
        except Exception as e:
            self._append_log(f"❌ Kill error: {e}\n", "err")

    def _force_kill_if_still_running(self) -> None:
        if self._check_mode() and self._external_pid:
            try:
                psutil.Process(self._external_pid).kill()
                self._append_log("⏹ External guardian killed.\n", "warn")
            except Exception:
                pass
        self._sync_mode_indicator()

    # ══════════════════════════════════════════════════════════════════════
    #  UI BUILD
    # ══════════════════════════════════════════════════════════════════════

    def _build_ui(self):
        outer = tk.Frame(self.root, bg=BORDER, padx=1, pady=1)
        outer.pack(fill=tk.BOTH, expand=True)
        self._root_inner = tk.Frame(outer, bg=BG)
        self._root_inner.pack(fill=tk.BOTH, expand=True)

        self._build_titlebar(self._root_inner)
        tk.Frame(self._root_inner, bg=BORDER, height=1).pack(fill=tk.X)

        # Scrollable main area
        wrap = tk.Frame(self._root_inner, bg=BG)
        wrap.pack(fill=tk.BOTH, expand=True)
        self._canvas = tk.Canvas(wrap, bg=BG, bd=0, highlightthickness=0)
        self._vsb    = tk.Scrollbar(wrap, orient=tk.VERTICAL, bg=BG,
                                    troughcolor=BG, width=6,
                                    activebackground=SCROLLBAR,
                                    command=self._canvas.yview)
        self._scroll_frame = tk.Frame(self._canvas, bg=BG)
        self._scroll_frame.bind(
            "<Configure>",
            lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all")),
        )
        self._canvas_win = self._canvas.create_window(
            (0, 0), window=self._scroll_frame, anchor="nw"
        )
        self._canvas.configure(yscrollcommand=self._vsb.set)
        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfig(self._canvas_win, width=e.width),
        )
        for w in (self.root, self._canvas, self._scroll_frame):
            w.bind("<MouseWheel>",
                   lambda e: self._canvas.yview_scroll(-1 * (e.delta // 120), "units"))

        sf = self._scroll_frame
        self._build_guardian_process_section(sf)
        self._build_control_section(sf)
        self._build_stats_section(sf)
        self._build_interval_section(sf)
        self._build_tasks_section(sf)
        self._build_add_section(sf)
        self._build_memory_section(sf)
        self._build_log_section(sf)

        self._build_resize_grip()

    # ── Title bar ──────────────────────────────────────────────────────────
    def _build_titlebar(self, p):
        bar = tk.Frame(p, bg=BG, height=36, cursor="fleur")
        bar.pack(fill=tk.X); bar.pack_propagate(False)
        bar.bind("<ButtonPress-1>", self._drag_start)
        bar.bind("<B1-Motion>",     self._drag_move)

        self._stripe = tk.Frame(bar, bg=RED_DIM, width=3)
        self._stripe.pack(side=tk.LEFT, fill=tk.Y)
        tk.Label(bar, text="  💓 Companion", bg=BG, fg=TEXT,
                 font=FONT_TITLE).pack(side=tk.LEFT, fill=tk.Y)

        # Mode indicator badge (INTEGRATED / EXTERNAL)
        self._mode_badge = tk.Label(bar, text="INTEGRATED", bg=ACCENT_DIM,
                                    fg=ACCENT_HOT, font=FONT_SMALL, padx=6, pady=2)
        self._mode_badge.pack(side=tk.LEFT, padx=(8, 0))
        tip(self._mode_badge,
            "INTEGRATED: Guardian engine runs inside this window.\n"
            "EXTERNAL:   Guardian is a separate background process.")

        self._model_badge = tk.Label(bar, text="gemini", bg=GEM_DIM,
                                     fg=GEM_HOT, font=FONT_SMALL, padx=5, pady=2)
        self._model_badge.pack(side=tk.LEFT, padx=6)

        compact_btn = tk.Label(bar, text="▣", bg=BG, fg=TEXT_DIM,
                               font=("Segoe UI", 12), cursor="hand2", padx=8)
        compact_btn.pack(side=tk.RIGHT)
        compact_btn.bind("<Button-1>", lambda e: self._toggle_compact())
        compact_btn.bind("<Enter>",    lambda e: compact_btn.configure(fg=ACCENT_HOT))
        compact_btn.bind("<Leave>",    lambda e: compact_btn.configure(fg=TEXT_DIM))
        tip(compact_btn, "Compact mode — shrink to a floating pill.")

        for sym, fn, hfg in [("✕", self._close, RED), ("–", self._minimize, ACCENT_HOT)]:
            lbl = tk.Label(bar, text=sym, bg=BG, fg=TEXT_DIM,
                           font=("Segoe UI", 12), cursor="hand2", padx=8)
            lbl.pack(side=tk.RIGHT, fill=tk.Y)
            lbl.bind("<Button-1>", lambda e, f=fn: f())
            lbl.bind("<Enter>",    lambda e, l=lbl, c=hfg: l.configure(fg=c))
            lbl.bind("<Leave>",    lambda e, l=lbl: l.configure(fg=TEXT_DIM))

    # ── SECTION: Guardian Process ──────────────────────────────────────────
    def _build_guardian_process_section(self, p):
        """
        NEW SECTION — lets the user launch / kill an external guardian
        subprocess and shows which mode is active.
        """
        sec = Section(p, "GUARDIAN PROCESS", color=GEM,
                      tooltip_text=(
                          "Run the guardian engine as a separate background process.\n\n"
                          "INTEGRATED (default)\n"
                          "  Engine runs inside this window. Stops when UI closes.\n\n"
                          "EXTERNAL (background)\n"
                          "  Guardian runs independently via agent_guardian.py.\n"
                          "  Survives UI close. Invisible on Windows (pythonw).\n"
                          "  UI communicates via guardian_status.json / guardian_cmd.json."))
        sec.pack(fill=tk.X)
        tk.Frame(sec.frame, bg=BORDER, height=1).pack(fill=tk.X)

        body = tk.Frame(sec.body, bg=BG_PANEL, pady=10, padx=14)
        body.pack(fill=tk.X)

        # Status row
        row1 = tk.Frame(body, bg=BG_PANEL); row1.pack(fill=tk.X, pady=(0, 8))
        tk.Label(row1, text="MODE", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(side=tk.LEFT)
        self._proc_mode_lbl = tk.Label(row1, text="● INTEGRATED", bg=BG_PANEL,
                                       fg=ACCENT_HOT, font=FONT_BOLD)
        self._proc_mode_lbl.pack(side=tk.LEFT, padx=(8, 0))

        tk.Label(row1, text="PID", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(side=tk.LEFT, padx=(20, 0))
        self._proc_pid_lbl = tk.Label(row1, text=str(os.getpid()),
                                      bg=BG_PANEL, fg=TEXT_DIM, font=FONT_BOLD)
        self._proc_pid_lbl.pack(side=tk.LEFT, padx=(6, 0))

        # Buttons row
        row2 = tk.Frame(body, bg=BG_PANEL); row2.pack(fill=tk.X)
        for label, bg_c, fg_c, cmd, tt in [
            ("🚀 Launch Background Guardian", GEM_DIM, GEM_HOT, self._launch_guardian,
             "Spawn agent_guardian.py as a windowless background process.\n"
             "Survives closing this UI window.\n"
             "On Windows: uses pythonw.exe (no console)."),
            ("⏹ Kill Guardian", RED_DIM, RED, self._kill_guardian,
             "Send quit command then forcefully terminate the\nexternal guardian subprocess."),
        ]:
            btn = tk.Label(row2, text=label, bg=bg_c, fg=fg_c,
                           font=FONT_SMALL, padx=10, pady=7, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0, 6))
            btn.bind("<Button-1>", lambda e, c=cmd: c())
            btn.bind("<Enter>",    lambda e, b=btn, c=fg_c: b.configure(bg=c, fg=BG))
            btn.bind("<Leave>",    lambda e, b=btn, c=fg_c, ob=bg_c: b.configure(bg=ob, fg=c))
            tip(btn, tt)

        # Info box about the two files
        info_frame = tk.Frame(body, bg=BG_ROW, padx=10, pady=6)
        info_frame.pack(fill=tk.X, pady=(10, 0))
        info_text = (
            "agent_guardian.py  — headless engine, no UI\n"
            "agent_companion_ui.py — this window\n"
            "Standalone:  pythonw agent_guardian.py --headless"
        )
        tk.Label(info_frame, text=info_text, bg=BG_ROW, fg=TEXT_DIM,
                 font=("Consolas", 8), justify=tk.LEFT, anchor="w").pack(fill=tk.X)

    def _sync_mode_indicator(self):
        """Refresh the mode badge and process section to reflect current state."""
        ext = self._check_mode()
        if ext:
            pid_str = str(self._external_pid or "?")
            self._proc_mode_lbl.configure(text="● EXTERNAL", fg=GEM_HOT)
            self._proc_pid_lbl.configure(text=pid_str, fg=GEM_HOT)
            self._mode_badge.configure(text="EXTERNAL", bg=GEM_DIM, fg=GEM_HOT)
        else:
            self._proc_mode_lbl.configure(text="● INTEGRATED", fg=ACCENT_HOT)
            self._proc_pid_lbl.configure(text=str(os.getpid()), fg=TEXT_DIM)
            self._mode_badge.configure(text="INTEGRATED", bg=ACCENT_DIM, fg=ACCENT_HOT)

    # ── SECTION: Control ───────────────────────────────────────────────────
    def _build_control_section(self, p):
        sec = Section(p, "GUARDIAN  &  AGENT STATUS", color=GREEN,
                      tooltip_text=(
                          "Guardian = the task execution engine.\n"
                          "Agent    = your main agent_ui window.\n\n"
                          "▶ Start  — begin scheduled task execution\n"
                          "⏹ Stop   — pause scheduled execution\n"
                          "⚡ Now   — run one full cycle immediately"))
        sec.pack(fill=tk.X)
        tk.Frame(sec.frame, bg=BORDER, height=1).pack(fill=tk.X)

        body = tk.Frame(sec.body, bg=BG_PANEL, pady=10, padx=14)
        body.pack(fill=tk.X)

        left = tk.Frame(body, bg=BG_PANEL); left.pack(side=tk.LEFT)
        tk.Label(left, text="GUARDIAN", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(anchor="w")
        self._guard_dot = tk.Label(left, text="● STOPPED", bg=BG_PANEL,
                                   fg=RED, font=FONT_BOLD)
        self._guard_dot.pack(anchor="w")

        tk.Label(left, text="MAIN AGENT", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(anchor="w", pady=(6, 0))
        self._agent_dot = tk.Label(left, text="● CHECKING", bg=BG_PANEL,
                                   fg=WARN, font=FONT_BOLD)
        self._agent_dot.pack(anchor="w")

        mid = tk.Frame(body, bg=BG_PANEL); mid.pack(side=tk.LEFT, padx=22)
        tk.Label(mid, text="NEXT RUN", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(anchor="w")
        self._next_lbl = tk.Label(mid, text="—", bg=BG_PANEL, fg=TEXT_DIM, font=FONT_BOLD)
        self._next_lbl.pack(anchor="w")
        tip(self._next_lbl, "Countdown until the next scheduled task cycle.")

        tk.Label(mid, text="LAST RUN", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(anchor="w", pady=(6, 0))
        self._last_lbl = tk.Label(mid, text="never", bg=BG_PANEL,
                                  fg=TEXT_DIM, font=FONT_BOLD)
        self._last_lbl.pack(anchor="w")

        right = tk.Frame(body, bg=BG_PANEL); right.pack(side=tk.RIGHT)
        for label, bg_c, fg_c, cmd, tt in [
            ("▶ Start", GREEN_DIM, GREEN, "start",
             "Start the scheduler.\nTasks fire every N minutes automatically."),
            ("⏹ Stop",  RED_DIM,  RED,   "stop",
             "Stop the scheduler.\nManual 'Now' still works."),
            ("⚡ Now",  WARN_DIM,  WARN,  "run_now",
             "Run one full task cycle right now,\nregardless of the interval timer."),
        ]:
            btn = tk.Label(right, text=label, bg=bg_c, fg=fg_c,
                           font=FONT_SMALL, padx=11, pady=7, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0, 5))
            btn.bind("<Button-1>", lambda e, c=cmd: self._send_cmd(c))
            btn.bind("<Enter>",    lambda e, b=btn, c=fg_c: b.configure(bg=c, fg=BG))
            btn.bind("<Leave>",    lambda e, b=btn, c=fg_c, ob=bg_c: b.configure(bg=ob, fg=c))
            tip(btn, tt)

    # ── SECTION: Stats ─────────────────────────────────────────────────────
    def _build_stats_section(self, p):
        sec = Section(p, "SYSTEM STATS", color=GEM, collapsed=True,
                      tooltip_text=(
                          "Live CPU, RAM, Disk — updated every 5 s.\n"
                          "Bars turn yellow ≥70%, red ≥90%."))
        sec.pack(fill=tk.X)
        tk.Frame(sec.frame, bg=BORDER, height=1).pack(fill=tk.X)

        panel = tk.Frame(sec.body, bg=BG_PANEL, pady=8, padx=14)
        panel.pack(fill=tk.X)
        self._stats_warn = tk.Label(panel, text="", bg=BG_PANEL, fg=RED, font=FONT_TINY)
        self._stats_warn.pack(anchor="w", pady=(0, 4))

        grid = tk.Frame(panel, bg=BG_PANEL); grid.pack(fill=tk.X)
        cols = [
            ("cpu",  "CPU",    ACCENT_HOT, True,  "CPU utilisation %."),
            ("ram",  "RAM",    GEM_HOT,    True,  "RAM usage %."),
            ("disk", "DISK",   WARN,       True,  "Disk usage %."),
            ("up",   "UPTIME", TEXT_DIM,   False, "System uptime since last boot."),
        ]
        for i, (key, label, color, is_pct, tt) in enumerate(cols):
            cell = tk.Frame(grid, bg=BG_ROW, padx=10, pady=6)
            cell.grid(row=0, column=i, padx=(0, 4), sticky="nsew")
            grid.columnconfigure(i, weight=1)
            tip(cell, tt)
            tk.Label(cell, text=label, bg=BG_ROW, fg=TEXT_DIM, font=FONT_TINY).pack()
            lbl = tk.Label(cell, text="—", bg=BG_ROW, fg=color, font=FONT_BOLD)
            lbl.pack()
            self._stat_lbl[key] = lbl
            if is_pct:
                outer = tk.Frame(cell, bg=BORDER, height=3)
                outer.pack(fill=tk.X, pady=(4, 0))
                inner = tk.Frame(outer, bg=color, height=3)
                inner.place(relx=0, rely=0, relheight=1, relwidth=0.0)
                self._stat_bars[key] = (outer, inner, color)

        sub = tk.Frame(panel, bg=BG_PANEL); sub.pack(fill=tk.X, pady=(4, 0))
        for key in ("cpu", "ram", "disk"):
            lbl = tk.Label(sub, text="", bg=BG_PANEL, fg=TEXT_DIM, font=FONT_TINY)
            lbl.pack(side=tk.LEFT, padx=(0, 16))
            self._sub_lbl[key] = lbl

    def _update_stats(self, s: dict):
        mapping = {
            "cpu":  (s["cpu"],      ACCENT_HOT, "cpu",          70, 90),
            "ram":  (s["ram_pct"],  GEM_HOT,    s["ram_gb"]+" GB", 70, 90),
            "disk": (s["disk_pct"], WARN,        f"{s['disk_free']}GB free", 80, 93),
        }
        warns = []
        for key, (pct, base, sub_text, wt, ct) in mapping.items():
            c = RED if pct >= ct else WARN if pct >= wt else base
            self._stat_lbl[key].configure(text=f"{pct:.0f}%", fg=c)
            self._sub_lbl[key].configure(text=sub_text)
            _, inner, _ = self._stat_bars[key]
            inner.configure(bg=c); inner.place(relwidth=min(pct / 100, 1.0))
            if pct >= ct:
                warns.append(f"{key.upper()} {pct:.0f}%!")
        self._stat_lbl["up"].configure(text=s["uptime"])
        self._stats_warn.configure(text="⚠ " + " ".join(warns) if warns else "")

    # ── SECTION: Interval ──────────────────────────────────────────────────
    def _build_interval_section(self, p):
        sec = Section(p, "SCHEDULE INTERVAL", color=ACCENT, collapsed=True,
                      tooltip_text=(
                          "How often Guardian runs the task list.\n"
                          "Changes are hot-reloaded — no restart needed."))
        sec.pack(fill=tk.X)
        tk.Frame(sec.frame, bg=BORDER, height=1).pack(fill=tk.X)

        bar = tk.Frame(sec.body, bg=BG_PANEL, pady=10, padx=14)
        bar.pack(fill=tk.X)
        self._interval_var = tk.StringVar(value=str(_G._cfg["interval_minutes"]))

        for mins, label in [(10, "10m"), (15, "15m"), (30, "30m"),
                            (60, "1h"), (120, "2h"), (1440, "daily")]:
            btn = tk.Label(bar, text=label, bg=ACCENT_DIM, fg=ACCENT_HOT,
                           font=FONT_SMALL, padx=8, pady=5, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=2)
            btn.bind("<Button-1>", lambda e, m=mins: self._set_interval(m))
            btn.bind("<Enter>",    lambda e, b=btn: b.configure(bg=ACCENT, fg=TEXT))
            btn.bind("<Leave>",    lambda e, b=btn: b.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))

        tk.Label(bar, text="custom:", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_SMALL).pack(side=tk.LEFT, padx=(10, 4))
        ent = tk.Entry(bar, textvariable=self._interval_var, bg=BG_INPUT, fg=TEXT,
                       font=FONT_MONO, bd=0, insertbackground=ACCENT, width=5)
        ent.pack(side=tk.LEFT)
        ent.bind("<Return>", lambda e: self._apply_interval())
        tip(ent, "Any number of minutes. Press Enter or Apply.")
        tk.Label(bar, text="min", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_SMALL).pack(side=tk.LEFT, padx=(3, 8))

        apply_btn = tk.Label(bar, text="Apply", bg=ACCENT_DIM, fg=ACCENT_HOT,
                             font=FONT_SMALL, padx=10, pady=5, cursor="hand2")
        apply_btn.pack(side=tk.LEFT)
        apply_btn.bind("<Button-1>", lambda e: self._apply_interval())
        apply_btn.bind("<Enter>",    lambda e: apply_btn.configure(bg=ACCENT, fg=TEXT))
        apply_btn.bind("<Leave>",    lambda e: apply_btn.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))

        self._interval_fb = tk.Label(bar, text="", bg=BG_PANEL, fg=GREEN, font=FONT_TINY)
        self._interval_fb.pack(side=tk.LEFT, padx=6)

    # ── SECTION: Tasks ─────────────────────────────────────────────────────
    def _build_tasks_section(self, p):
        sec = Section(p, "TASKS", color=GREEN,
                      tooltip_text=(
                          "The task list Guardian executes.\n\n"
                          "🔁 Recurring — every cycle, never marked done\n"
                          "▶  One-shot  — runs once, then auto-marked [x]\n"
                          "✓  Done      — skipped\n\n"
                          "Click a row to load it into the edit field.\n"
                          "✕ button deletes immediately."))
        sec.pack(fill=tk.X)
        tk.Frame(sec.frame, bg=BORDER, height=1).pack(fill=tk.X)

        hdr = tk.Frame(sec.body, bg=BG_PANEL, pady=6, padx=14)
        hdr.pack(fill=tk.X)
        self._task_count_var = tk.StringVar(value="")
        tk.Label(hdr, textvariable=self._task_count_var, bg=BG_PANEL,
                 fg=TEXT_DIM, font=FONT_TINY).pack(side=tk.LEFT)
        ref = tk.Label(hdr, text="↻ refresh", bg=BG_PANEL, fg=ACCENT_HOT,
                       font=FONT_TINY, cursor="hand2")
        ref.pack(side=tk.RIGHT)
        ref.bind("<Button-1>", lambda e: self._refresh_tasks())
        tip(ref, "Reload tasks from HEARTBEAT.md.")

        container = tk.Frame(sec.body, bg=BG, height=155)
        container.pack(fill=tk.X); container.pack_propagate(False)
        canvas = tk.Canvas(container, bg=BG, bd=0, highlightthickness=0)
        sb = tk.Scrollbar(container, orient=tk.VERTICAL, bg=BG, troughcolor=BG,
                          width=6, activebackground=SCROLLBAR, command=canvas.yview)
        self._task_frame = tk.Frame(canvas, bg=BG)
        self._task_frame.bind("<Configure>",
                              lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self._task_frame, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units"))

    def _refresh_tasks(self):
        tasks  = _G.parse_tasks()
        active = [t for t in tasks if t["type"] != _G.TYPE_DONE]
        done   = [t for t in tasks if t["type"] == _G.TYPE_DONE]
        self._task_count_var.set(
            f"{len(active)} active  •  {len(done)} done  •  {len(tasks)} total")
        for w in self._task_frame.winfo_children():
            w.destroy()
        if not tasks:
            tk.Label(self._task_frame, text="  No tasks — add one below.",
                     bg=BG, fg=TEXT_DIM, font=FONT_SMALL, pady=12).pack(fill=tk.X)
            return

        TYPE_COLORS = {
            _G.TYPE_RECURRING: (GREEN,      GREEN_DIM),
            _G.TYPE_ONESHOT:   (ACCENT_HOT, ACCENT_DIM),
            _G.TYPE_DONE:      (TEXT_DIM,   BG_PANEL),
        }
        for i, task in enumerate(tasks):
            fg, tbg = TYPE_COLORS[task["type"]]
            row_bg  = BG_ROW if i % 2 == 0 else BG_ROW_ALT
            row     = tk.Frame(self._task_frame, bg=row_bg, cursor="hand2")
            row.pack(fill=tk.X)
            badge = tk.Label(row, text=_G.TYPE_LABELS[task["type"]],
                             bg=tbg, fg=fg, font=FONT_TINY,
                             padx=7, pady=6, width=12, anchor="w")
            badge.pack(side=tk.LEFT)
            txt = tk.Label(row, text=task["text"], bg=row_bg, fg=TEXT,
                           font=FONT_MONO, anchor="w", padx=8,
                           wraplength=250, justify=tk.LEFT)
            txt.pack(side=tk.LEFT, fill=tk.X, expand=True)
            del_btn = tk.Label(row, text="✕", bg=row_bg, fg=TEXT_DIM,
                               font=FONT_TINY, padx=8, pady=5, cursor="hand2")
            del_btn.pack(side=tk.RIGHT)
            del_btn.bind("<Button-1>", lambda e, t=task: self._delete_task(t))
            del_btn.bind("<Enter>",    lambda e, b=del_btn: b.configure(fg=RED))
            del_btn.bind("<Leave>",    lambda e, b=del_btn: b.configure(fg=TEXT_DIM))
            tip(del_btn, "Delete this task from HEARTBEAT.md permanently.")
            for w in (row, badge, txt):
                w.bind("<Button-1>", lambda e, t=task: self._select_task(t))
                w.bind("<Enter>",    lambda e, r=row: r.configure(bg=ACCENT_DIM))
                w.bind("<Leave>",    lambda e, r=row, orig=row_bg: r.configure(bg=orig))

    def _select_task(self, task: dict):
        self._editing_task = task
        self._new_task_var.set(task["text"])
        self._new_type_var.set(task["type"])
        self._add_btn.configure(text="💾 Save", bg=GEM_DIM, fg=GEM_HOT)

    def _delete_task(self, task: dict):
        short = task["text"][:60] + ("…" if len(task["text"]) > 60 else "")
        if messagebox.askyesno("Delete task", f"Delete?\n\n{short}", parent=self.root):
            _G.delete_task(task["line_num"])
            self._refresh_tasks()

    # ── SECTION: Add / Edit ────────────────────────────────────────────────
    def _build_add_section(self, p):
        sec = Section(p, "ADD / EDIT TASK", color=ACCENT, collapsed=True,
                      tooltip_text=(
                          "Create or edit a task.\n"
                          "Click a task row to load it here for editing.\n"
                          "Escape cancels an edit."))
        sec.pack(fill=tk.X)
        tk.Frame(sec.frame, bg=BORDER, height=1).pack(fill=tk.X)

        panel = tk.Frame(sec.body, bg=BG_PANEL, pady=10, padx=14)
        panel.pack(fill=tk.X)

        row = tk.Frame(panel, bg=BG_PANEL); row.pack(fill=tk.X)
        self._new_task_var = tk.StringVar()
        ent = tk.Entry(row, textvariable=self._new_task_var, bg=BG_INPUT,
                       fg=TEXT, font=FONT_MONO, bd=0,
                       insertbackground=ACCENT, relief=tk.FLAT)
        ent.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0, 8))
        ent.bind("<Return>", lambda e: self._submit_task())
        ent.bind("<Escape>", lambda e: self._cancel_edit())
        tip(ent, "Task description. Be specific — Gemini reads this literally.")

        self._new_type_var = tk.StringVar(value=_G.TYPE_RECURRING)
        TYPE_COLORS_LOCAL = {
            _G.TYPE_RECURRING: (GREEN,      GREEN_DIM),
            _G.TYPE_ONESHOT:   (ACCENT_HOT, ACCENT_DIM),
        }
        for ttype, sym, tt_text in [
            (_G.TYPE_RECURRING, "🔁", "Recurring: runs every cycle indefinitely"),
            (_G.TYPE_ONESHOT,   "▶ ", "One-shot: runs once then auto-marked done"),
        ]:
            fg2, bg2 = TYPE_COLORS_LOCAL[ttype]
            rb = tk.Radiobutton(row, text=sym, variable=self._new_type_var,
                                value=ttype, bg=BG_PANEL, fg=fg2,
                                selectcolor=bg2, activebackground=BG_PANEL,
                                activeforeground=fg2, font=FONT_SMALL,
                                bd=0, cursor="hand2")
            rb.pack(side=tk.LEFT, padx=3)
            tip(rb, tt_text)

        self._add_btn = tk.Label(row, text="＋ Add", bg=ACCENT_DIM, fg=ACCENT_HOT,
                                 font=FONT_SMALL, padx=11, pady=6, cursor="hand2")
        self._add_btn.pack(side=tk.LEFT, padx=(6, 0))
        self._add_btn.bind("<Button-1>", lambda e: self._submit_task())
        self._add_btn.bind("<Enter>",
                           lambda e: self._add_btn.configure(bg=ACCENT, fg=TEXT))
        self._add_btn.bind("<Leave>",
                           lambda e: self._add_btn.configure(
                               bg=GEM_DIM if self._editing_task else ACCENT_DIM,
                               fg=GEM_HOT if self._editing_task else ACCENT_HOT))

        # Templates
        tk.Label(panel, text="TEMPLATES", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(anchor="w", pady=(8, 4))
        tpl_row = tk.Frame(panel, bg=BG_PANEL); tpl_row.pack(fill=tk.X)
        templates = [
            ("💾 Sys health",
             "Check CPU %, RAM usage, and disk space; log a summary to heartbeat_log.txt",
             _G.TYPE_RECURRING),
            ("🌐 Network",
             "Ping google.com 4 times and log the average response time to heartbeat_log.txt",
             _G.TYPE_RECURRING),
            ("⏰ Uptime",
             "Log current system uptime to heartbeat_log.txt",
             _G.TYPE_RECURRING),
            ("📁 Desktop scan",
             "List all files created on the Desktop in the last 24 hours and log them",
             _G.TYPE_ONESHOT),
            ("🐍 Venv list",
             "List all installed venv packages and save to memory key 'venv_packages'",
             _G.TYPE_ONESHOT),
        ]
        TYPE_COLORS_TL = {_G.TYPE_RECURRING: (GREEN, GREEN_DIM), _G.TYPE_ONESHOT: (ACCENT_HOT, ACCENT_DIM)}
        for label, text, ttype in templates:
            fg2, bg2 = TYPE_COLORS_TL[ttype]
            btn = tk.Label(tpl_row, text=label, bg=bg2, fg=fg2,
                           font=FONT_TINY, padx=7, pady=4, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0, 5), pady=2)
            btn.bind("<Button-1>", lambda e, t=text, tt=ttype: (
                self._new_task_var.set(t),
                self._new_type_var.set(tt),
                setattr(self, "_editing_task", None),
                self._add_btn.configure(text="＋ Add", bg=ACCENT_DIM, fg=ACCENT_HOT),
            ))
            btn.bind("<Enter>", lambda e, b=btn: b.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))
            btn.bind("<Leave>", lambda e, b=btn, c=fg2, bg_=bg2: b.configure(bg=bg_, fg=c))
            tip(btn, f"Insert template:\n{text}")

    def _submit_task(self):
        text = self._new_task_var.get().strip()
        if not text:
            return
        ttype = self._new_type_var.get()
        if self._editing_task:
            _G.update_task(self._editing_task["line_num"], text, ttype)
            self._editing_task = None
            self._add_btn.configure(text="＋ Add", bg=ACCENT_DIM, fg=ACCENT_HOT)
        else:
            _G.add_task(text, ttype)
        self._new_task_var.set("")
        self._refresh_tasks()

    def _cancel_edit(self):
        self._editing_task = None
        self._new_task_var.set("")
        self._add_btn.configure(text="＋ Add", bg=ACCENT_DIM, fg=ACCENT_HOT)

    # ── SECTION: Memory ────────────────────────────────────────────────────
    def _build_memory_section(self, p):
        sec = Section(p, "AGENT MEMORY BROWSER", color=ACCENT_HOT, collapsed=True,
                      tooltip_text=(
                          "Live read of the main agent's memory.db SQLite store.\n"
                          "Sorted by most-recalled first.\n"
                          "Hover a row for full value + metadata.\n"
                          "Auto-refreshes after each Guardian cycle."))
        sec.pack(fill=tk.X)
        tk.Frame(sec.frame, bg=BORDER, height=1).pack(fill=tk.X)

        hdr = tk.Frame(sec.body, bg=BG_PANEL, pady=6, padx=14)
        hdr.pack(fill=tk.X)
        self._mem_count = tk.Label(hdr, text="", bg=BG_PANEL, fg=TEXT_DIM, font=FONT_TINY)
        self._mem_count.pack(side=tk.LEFT)
        ref = tk.Label(hdr, text="↻ refresh", bg=BG_PANEL, fg=ACCENT_HOT,
                       font=FONT_TINY, cursor="hand2")
        ref.pack(side=tk.RIGHT)
        ref.bind("<Button-1>", lambda e: self._refresh_memory())
        tip(ref, "Re-read memory.db from disk.")

        container = tk.Frame(sec.body, bg=BG, height=130)
        container.pack(fill=tk.X); container.pack_propagate(False)
        canvas = tk.Canvas(container, bg=BG, bd=0, highlightthickness=0)
        sb = tk.Scrollbar(container, orient=tk.VERTICAL, bg=BG, troughcolor=BG,
                          width=6, activebackground=SCROLLBAR, command=canvas.yview)
        self._mem_frame = tk.Frame(canvas, bg=BG)
        self._mem_frame.bind("<Configure>",
                             lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self._mem_frame, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.bind("<MouseWheel>",
                    lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units"))
        self.root.after(300, self._refresh_memory)

    def _refresh_memory(self):
        for w in self._mem_frame.winfo_children():
            w.destroy()
        mems = _G.read_memories()
        self._mem_count.configure(text=f"{len(mems)} memories")
        if not mems:
            msg = ("No memories yet." if MEMORY_DB.exists()
                   else "memory.db not found — run the main agent first.")
            tk.Label(self._mem_frame, text=f"  {msg}", bg=BG, fg=TEXT_DIM,
                     font=FONT_SMALL, pady=10).pack(fill=tk.X)
            return
        for i, m in enumerate(mems):
            row_bg = BG_ROW if i % 2 == 0 else BG_ROW_ALT
            row    = tk.Frame(self._mem_frame, bg=row_bg); row.pack(fill=tk.X)
            tk.Label(row, text=m["key"], bg=row_bg, fg=ACCENT_HOT,
                     font=FONT_BOLD, anchor="w", padx=8, pady=4, width=16).pack(side=tk.LEFT)
            val_s = m["value"][:70] + ("…" if len(m["value"]) > 70 else "")
            tk.Label(row, text=val_s, bg=row_bg, fg=TEXT,
                     font=("Consolas", 8), anchor="w", padx=4,
                     wraplength=230, justify=tk.LEFT).pack(side=tk.LEFT, fill=tk.X, expand=True)
            meta = f"×{m['hits']}"
            if m["tags"]: meta += f"  [{m['tags']}]"
            tk.Label(row, text=meta, bg=row_bg, fg=TEXT_DIM,
                     font=FONT_TINY, padx=6).pack(side=tk.RIGHT)
            tip(row,
                f"Key:     {m['key']}\n"
                f"Value:   {m['value'][:200]}\n"
                f"Tags:    {m['tags'] or '—'}\n"
                f"Hits:    {m['hits']}\n"
                f"Updated: {m['updated'][:19]}")

    # ── SECTION: Log ───────────────────────────────────────────────────────
    def _build_log_section(self, p):
        sec = Section(p, "LOG", color=TEXT_DIM,
                      tooltip_text=(
                          "Real-time output from the Guardian engine.\n\n"
                          "green  = success\n"
                          "red    = errors\n"
                          "yellow = warnings / status\n"
                          "purple = tool calls\n"
                          "blue   = cycle start\n\n"
                          "Also written to heartbeat_log.txt on disk.\n"
                          "'follow' keeps the view pinned to the latest line."))
        sec.pack(fill=tk.X)
        tk.Frame(sec.frame, bg=BORDER, height=1).pack(fill=tk.X)

        hdr = tk.Frame(sec.body, bg=BG_PANEL, pady=6, padx=14)
        hdr.pack(fill=tk.X)
        self._follow_var = tk.BooleanVar(value=True)
        cb = tk.Checkbutton(hdr, text="follow", variable=self._follow_var,
                            bg=BG_PANEL, fg=TEXT_DIM, selectcolor=ACCENT_DIM,
                            activebackground=BG_PANEL, font=FONT_TINY,
                            bd=0, cursor="hand2")
        cb.pack(side=tk.LEFT)
        tip(cb, "Keep log scrolled to the bottom as new lines arrive.")

        clr = tk.Label(hdr, text="clear", bg=BG_PANEL, fg=TEXT_DIM,
                       font=FONT_TINY, cursor="hand2")
        clr.pack(side=tk.RIGHT)
        clr.bind("<Button-1>", lambda e: self._clear_log())
        clr.bind("<Enter>",    lambda e: clr.configure(fg=RED))
        clr.bind("<Leave>",    lambda e: clr.configure(fg=TEXT_DIM))
        tip(clr, "Clear the on-screen log and truncate heartbeat_log.txt.")

        log_frame = tk.Frame(sec.body, bg=BG, height=180)
        log_frame.pack(fill=tk.BOTH, expand=True)
        log_frame.pack_propagate(False)

        self.log_text = tk.Text(log_frame, bg=BG, fg=TEXT_DIM,
                                font=("Consolas", 9), wrap=tk.WORD,
                                bd=0, padx=10, pady=6,
                                relief=tk.FLAT, state=tk.DISABLED)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb2 = tk.Scrollbar(log_frame, bg=BG, troughcolor=BG, width=6,
                           activebackground=SCROLLBAR, command=self.log_text.yview)
        sb2.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=sb2.set)

        for tag, fg in [("ok",  GREEN), ("err",  RED), ("warn", WARN),
                        ("dim", TEXT_DIM), ("tool", ACCENT_HOT), ("start", GEM_HOT)]:
            self.log_text.tag_configure(tag, foreground=fg)

        # Seed with last 40 lines from disk
        if HEARTBEAT_LOG.exists():
            lines = HEARTBEAT_LOG.read_text(encoding="utf-8").splitlines()
            tail  = "\n".join(lines[-40:]) + ("\n" if lines else "")
            self._append_log(tail)
            self._log_file_pos = HEARTBEAT_LOG.stat().st_size
        else:
            self._log_file_pos = 0

    def _append_log(self, text: str, tag: str = ""):
        self.log_text.config(state=tk.NORMAL)
        if tag:
            self.log_text.insert(tk.END, text, tag)
        else:
            for line in text.splitlines(keepends=True):
                if   "✅" in line or "COMPLETE" in line: t = "ok"
                elif "❌" in line or "Error"    in line: t = "err"
                elif "⚠"  in line or "START"   in line: t = "warn"
                elif "🛠"  in line:                      t = "tool"
                elif "▶"  in line or "⏹"       in line: t = "warn"
                else:                                    t = "dim"
                self.log_text.insert(tk.END, line, t)
        self.log_text.config(state=tk.DISABLED)
        if self._follow_var.get():
            self.log_text.see(tk.END)

    def _clear_log(self):
        if messagebox.askyesno("Clear log", "Clear heartbeat_log.txt?", parent=self.root):
            HEARTBEAT_LOG.write_text("", encoding="utf-8")
            self._log_file_pos = 0
            self.log_text.config(state=tk.NORMAL)
            self.log_text.delete("1.0", tk.END)
            self.log_text.config(state=tk.DISABLED)

    # ── Resize grip ─────────────────────────────────────────────────────────
    def _build_resize_grip(self):
        T = 6
        specs = [
            ("size_nw_se", 0, 0, None, None, 0,  0,  0, 0,  1,  1),
            ("size_ne_sw", 1, 0, None, None, -T, 0,  0, 0, -1,  1),
            ("size_ne_sw", 0, 1, None, None, 0,  -T, 0, 0,  1, -1),
            ("size_nw_se", 1, 1, None, None, -T, -T, 0, 0, -1, -1),
            ("sb_v_double_arrow", 0, 0, 1.0, None, 0,  0,  0, 1, 0, -1),
            ("sb_v_double_arrow", 0, 1, 1.0, None, 0,  -T, 0, 0, 0,  1),
            ("sb_h_double_arrow", 0, 0, None, 1.0, 0,  0,  1, 0, -1, 0),
            ("sb_h_double_arrow", 1, 0, None, 1.0, -T, 0,  0, 0,  1, 0),
        ]
        for (cur, rx, ry, rw, rh, x, y, mdx, mdy, sdw, sdh) in specs:
            kw: dict = {"x": x, "y": y}
            kw["relwidth"]  = rw  if rw  is not None else None
            kw["width"]     = T   if rw  is None     else None
            kw["relheight"] = rh  if rh  is not None else None
            kw["height"]    = T   if rh  is None     else None
            kw = {k: v for k, v in kw.items() if v is not None}
            f = tk.Frame(self.root, cursor=cur, bg=BG, takefocus=0)
            f.place(relx=1.0 if rx else 0, rely=1.0 if ry else 0, **kw)
            m = (mdx, mdy, sdw, sdh)
            f.bind("<ButtonPress-1>", lambda e, m=m: self._rs_start(e, m))
            f.bind("<B1-Motion>",     lambda e, m=m: self._rs_drag(e, m))
        tk.Label(self._root_inner, text="◢", bg=BG_INPUT, fg=TEXT_DIM,
                 font=("Segoe UI", 8)).place(relx=1.0, rely=1.0, x=-16, y=-16)

    def _rs_start(self, e, m):
        self._rs = (e.x_root, e.y_root,
                    self.root.winfo_width(), self.root.winfo_height(),
                    self.root.winfo_x(),     self.root.winfo_y(), m)

    def _rs_drag(self, e, m):
        x0, y0, w0, h0, ox, oy, _ = self._rs
        mdx, mdy, sdw, sdh = m
        dx, dy = e.x_root - x0, e.y_root - y0
        nw = max(360, w0 + sdw * dx)
        nh = max(400, h0 + sdh * dy)
        nx = ox + (mdx * dx if mdx else 0)
        ny = oy + (mdy * dy if mdy else 0)
        if mdx and nw == 360: nx = ox + w0 - 360
        if mdy and nh == 400: ny = oy + h0 - 400
        self.root.geometry(f"{int(nw)}x{int(nh)}+{int(nx)}+{int(ny)}")

    # ── Compact mode ──────────────────────────────────────────────────────
    def _toggle_compact(self):
        self._compact = not self._compact
        if self._compact:
            for child in list(self._root_inner.winfo_children())[1:]:
                child.pack_forget()
            self._build_compact_bar()
            self.root.geometry("300x52")
        else:
            if hasattr(self, "_compact_bar"):
                self._compact_bar.pack_forget()
            for child in list(self._root_inner.winfo_children())[1:]:
                child.pack(fill=tk.BOTH, expand=True)
            self.root.geometry("480x720")

    def _build_compact_bar(self):
        if hasattr(self, "_compact_bar"):
            try: self._compact_bar.pack_forget()
            except Exception: pass
        bar = tk.Frame(self._root_inner, bg=BG_PANEL, pady=6, padx=10)
        bar.pack(fill=tk.BOTH, expand=True)
        self._compact_bar = bar
        bar.bind("<ButtonPress-1>", self._drag_start)
        bar.bind("<B1-Motion>",     self._drag_move)

        self._cg = tk.Label(bar, text="●", bg=BG_PANEL,
                            fg=GREEN if _G._sched_running else RED, font=FONT_BOLD)
        self._cg.pack(side=tk.LEFT)
        tip(self._cg, "Guardian: green=running, red=stopped")

        self._ca = tk.Label(bar, text="●", bg=BG_PANEL, fg=WARN, font=FONT_BOLD)
        self._ca.pack(side=tk.LEFT, padx=(2, 8))
        tip(self._ca, "Main agent: green=running, red=not found")

        self._cn = tk.Label(bar, text="—", bg=BG_PANEL, fg=TEXT_DIM, font=FONT_SMALL)
        self._cn.pack(side=tk.LEFT)
        tip(self._cn, "Time until next scheduled cycle")

        for sym, cmd, tt, fg in [
            ("▶",  lambda: self._send_cmd("start"),   "Start Guardian",  GREEN),
            ("⏹",  lambda: self._send_cmd("stop"),    "Stop Guardian",   RED),
            ("⚡",  lambda: self._send_cmd("run_now"), "Run now",         WARN),
            ("▣",  self._toggle_compact,               "Expand UI",       ACCENT_HOT),
            ("✕",  self._close,                        "Close companion", RED),
        ]:
            lbl = tk.Label(bar, text=sym, bg=BG_PANEL, fg=TEXT_DIM,
                           font=("Segoe UI", 11), cursor="hand2", padx=5)
            lbl.pack(side=tk.RIGHT)
            lbl.bind("<Button-1>", lambda e, c=cmd: c())
            lbl.bind("<Enter>",    lambda e, l=lbl, c=fg: l.configure(fg=c))
            lbl.bind("<Leave>",    lambda e, l=lbl: l.configure(fg=TEXT_DIM))
            tip(lbl, tt)

    # ══════════════════════════════════════════════════════════════════════
    #  ACTIONS
    # ══════════════════════════════════════════════════════════════════════

    def _set_interval(self, mins: int):
        self._interval_var.set(str(mins))
        self._apply_interval()

    def _apply_interval(self):
        try:
            mins = int(self._interval_var.get())
            if mins < 1:
                raise ValueError
            self._send_cmd("set_interval", mins)
            self._interval_fb.configure(text=f"✓ {mins}m", fg=GREEN)
            self.root.after(2500, lambda: self._interval_fb.configure(text=""))
        except (ValueError, TypeError):
            self._interval_fb.configure(text="❌ invalid", fg=RED)
            self.root.after(2000, lambda: self._interval_fb.configure(text="", fg=GREEN))

    # ══════════════════════════════════════════════════════════════════════
    #  POLLING LOOPS
    # ══════════════════════════════════════════════════════════════════════

    def _start_polls(self):
        self._drain_log()
        self._poll_status()
        self._poll_stats()

    def _drain_log(self):
        """
        Integrated mode: drain the in-process log queue (fast, real-time).
        External mode:   tail the log file for new bytes.
        Both methods can fire in the same tick harmlessly.
        """
        # 1. Drain the in-process queue (works in integrated mode)
        try:
            while True:
                text, level = _G._log_q.get_nowait()
                self._append_log(text, level)
                if "CYCLE COMPLETE" in text:
                    self._refresh_tasks()
                    self._refresh_memory()
        except Exception:
            pass

        # 2. Tail the log file (works for external mode AND as a fallback)
        try:
            if HEARTBEAT_LOG.exists():
                size = HEARTBEAT_LOG.stat().st_size
                if size > self._log_file_pos:
                    with open(HEARTBEAT_LOG, "r", encoding="utf-8", errors="replace") as f:
                        f.seek(self._log_file_pos)
                        new = f.read()
                    self._log_file_pos = size
                    if new.strip():
                        self._append_log(new)
                        if "CYCLE COMPLETE" in new:
                            self._refresh_tasks()
                            self._refresh_memory()
        except Exception:
            pass

        self.root.after(300, self._drain_log)

    def _poll_status(self):
        """Update all status labels. Works in both modes."""
        self._sync_mode_indicator()

        status = self._get_guardian_status()
        running = status.get("running", False)

        # Guardian dot
        self._guard_dot.configure(
            text="● RUNNING" if running else "● STOPPED",
            fg=GREEN if running else RED,
        )
        self._stripe.configure(bg=GREEN if running else RED_DIM)
        if self._compact and hasattr(self, "_cg"):
            self._cg.configure(fg=GREEN if running else RED)

        # Next run countdown
        nxt_ts = status.get("next_run_ts", 0)
        if running and nxt_ts and nxt_ts > 0:
            secs    = max(0, int(nxt_ts - time.time()))
            h, rem  = divmod(secs, 3600)
            m, s    = divmod(rem, 60)
            label   = f"{h}h{m}m" if h else f"{m}m{s:02d}s" if m else f"{s}s"
            self._next_lbl.configure(text=label, fg=ACCENT_HOT)
            if self._compact and hasattr(self, "_cn"):
                self._cn.configure(text=label, fg=ACCENT_HOT)
        else:
            self._next_lbl.configure(text="—", fg=TEXT_DIM)
            if self._compact and hasattr(self, "_cn"):
                self._cn.configure(text="—", fg=TEXT_DIM)

        # Last run
        last = status.get("last_run", "never")
        self._last_lbl.configure(text=last or "never", fg=ACCENT_HOT if last != "never" else TEXT_DIM)

        # Agent process watchdog (background thread)
        def _chk():
            s     = _G.agent_status()
            color = GREEN if s == "RUNNING" else WARN if s == "UNKNOWN" else RED
            self.root.after(0, lambda: self._agent_dot.configure(
                text=f"● {s}", fg=color))
            if self._compact and hasattr(self, "_ca"):
                self.root.after(0, lambda: self._ca.configure(fg=color))
        threading.Thread(target=_chk, daemon=True).start()

        self.root.after(2000, self._poll_status)

    def _poll_stats(self):
        def _f():
            s = _G.get_stats()
            self.root.after(0, self._update_stats, s)
        threading.Thread(target=_f, daemon=True).start()
        self.root.after(5000, self._poll_stats)

    # ══════════════════════════════════════════════════════════════════════
    #  WINDOW
    # ══════════════════════════════════════════════════════════════════════

    def _fade_in(self, alpha: float = 0.0):
        alpha = min(alpha + 0.08, 0.97)
        self.root.attributes("-alpha", alpha)
        if alpha < 0.97:
            self.root.after(16, self._fade_in, alpha)

    def _close(self):
        if self._external_mode:
            # Don't kill the external guardian — it's independent
            pass
        else:
            _G.stop_scheduler()
        self.root.destroy()

    def _minimize(self):
        self.root.overrideredirect(False)
        self.root.update_idletasks()
        self.root.iconify()
        def _restore(e):
            self.root.overrideredirect(True)
            self.root.unbind("<Map>")
        self.root.bind("<Map>", _restore)

    def _drag_start(self, e):
        self._drag_x = e.x_root - self.root.winfo_x()
        self._drag_y = e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root - self._drag_x}+{e.y_root - self._drag_y}")

    def run(self):
        self.root.mainloop()


# ── Entry ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        print("⚠️  GEMINI_API_KEY not set — task engine will fail when tasks are pending.")
    CompanionUI().run()