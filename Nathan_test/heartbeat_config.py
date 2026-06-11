#!/usr/bin/env python3
"""
heartbeat_config.py — Visual configurator for heartbeat.py
===========================================================
A dark tkinter UI that matches the PC Agent aesthetic.
Lets you add/edit/delete tasks, set the interval, view the live log,
and start/stop the heartbeat — all without touching any files manually.

Run: python heartbeat_config.py
Place in the same folder as heartbeat.py and HEARTBEAT.md
"""
from __future__ import annotations
import os, sys, subprocess, threading, time, datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

# ── Paths ─────────────────────────────────────────────────────────────────────
AGENT_DIR     = Path(__file__).resolve().parent
HEARTBEAT_MD  = AGENT_DIR / "HEARTBEAT.md"
HEARTBEAT_LOG = AGENT_DIR / "heartbeat_log.txt"
HEARTBEAT_PY  = AGENT_DIR / "heartbeat.py"

# ── Design tokens (matches main app) ─────────────────────────────────────────
BG         = "#0a0a0c"
BG_INPUT   = "#131317"
BG_PANEL   = "#0e0e14"
BG_ROW     = "#0f0f16"
BG_ROW_ALT = "#111118"
ACCENT     = "#6c5ce7"
ACCENT_DIM = "#2d2850"
ACCENT_HOT = "#a29bfe"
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

FONT_MONO  = ("Consolas", 10)
FONT_SMALL = ("Segoe UI", 8)
FONT_TITLE = ("Segoe UI Semibold", 11)
FONT_TINY  = ("Segoe UI", 7)
FONT_BOLD  = ("Segoe UI Semibold", 9)

# ── Task types ────────────────────────────────────────────────────────────────
TYPE_RECURRING = "recurring"   # - [~]
TYPE_ONESHOT   = "oneshot"     # - [ ]
TYPE_DONE      = "done"        # - [x]

TYPE_LABELS = {
    TYPE_RECURRING: "🔁  Recurring",
    TYPE_ONESHOT:   "▶   One-shot",
    TYPE_DONE:      "✓   Done",
}
TYPE_COLORS = {
    TYPE_RECURRING: (GREEN,    GREEN_DIM),
    TYPE_ONESHOT:   (ACCENT_HOT, ACCENT_DIM),
    TYPE_DONE:      (TEXT_DIM,  BG_PANEL),
}
TYPE_PREFIX = {
    TYPE_RECURRING: "- [~]",
    TYPE_ONESHOT:   "- [ ]",
    TYPE_DONE:      "- [x]",
}

# ── HEARTBEAT.md parser ───────────────────────────────────────────────────────
def parse_tasks() -> list[dict]:
    """Return list of {idx, type, text, raw_line, line_num}"""
    if not HEARTBEAT_MD.exists():
        return []
    tasks = []
    lines = HEARTBEAT_MD.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("- [~]"):
            tasks.append({"type": TYPE_RECURRING, "text": s[5:].strip(), "line_num": i})
        elif s.startswith("- [ ]"):
            tasks.append({"type": TYPE_ONESHOT,   "text": s[5:].strip(), "line_num": i})
        elif s.startswith("- [x]"):
            tasks.append({"type": TYPE_DONE,      "text": s[5:].strip(), "line_num": i})
    return tasks

def save_tasks(tasks: list[dict]):
    """Rebuild HEARTBEAT.md preserving comments/headers, updating task lines."""
    if not HEARTBEAT_MD.exists():
        lines = []
    else:
        lines = HEARTBEAT_MD.read_text(encoding="utf-8").splitlines()

    # Build a map of line_num → new content for existing tasks
    line_map = {}
    for t in tasks:
        if t.get("line_num") is not None:
            line_map[t["line_num"]] = f"{TYPE_PREFIX[t['type']]} {t['text']}"

    # Apply updates to existing lines
    new_lines = []
    for i, line in enumerate(lines):
        if i in line_map:
            new_lines.append(line_map[i])
        else:
            new_lines.append(line)

    # Append brand new tasks (line_num == -1)
    for t in tasks:
        if t.get("line_num") == -1:
            new_lines.append(f"{TYPE_PREFIX[t['type']]} {t['text']}")

    HEARTBEAT_MD.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

def delete_task(line_num: int):
    if not HEARTBEAT_MD.exists(): return
    lines = HEARTBEAT_MD.read_text(encoding="utf-8").splitlines()
    if 0 <= line_num < len(lines):
        lines.pop(line_num)
    HEARTBEAT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

def add_task(text: str, task_type: str):
    if not HEARTBEAT_MD.exists():
        HEARTBEAT_MD.write_text("# Heartbeat Tasks\n", encoding="utf-8")
    with open(HEARTBEAT_MD, "a", encoding="utf-8") as f:
        f.write(f"{TYPE_PREFIX[task_type]} {text}\n")

# ── Interval read/write ───────────────────────────────────────────────────────
def read_interval() -> int:
    if not HEARTBEAT_PY.exists(): return 30
    for line in HEARTBEAT_PY.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("HEARTBEAT_INTERVAL"):
            try: return int(line.split("=")[1].split("#")[0].strip())
            except: pass
    return 30

def write_interval(minutes: int):
    if not HEARTBEAT_PY.exists(): return
    lines = HEARTBEAT_PY.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith("HEARTBEAT_INTERVAL"):
            lines[i] = f"HEARTBEAT_INTERVAL = {minutes}          # minutes between cycles"
            break
    HEARTBEAT_PY.write_text("\n".join(lines) + "\n", encoding="utf-8")

# ── Process management ────────────────────────────────────────────────────────
_hb_process = None

def is_running() -> bool:
    global _hb_process
    if _hb_process is None: return False
    return _hb_process.poll() is None

def start_heartbeat():
    global _hb_process
    if is_running(): return
    if not HEARTBEAT_PY.exists():
        messagebox.showerror("Error", f"heartbeat.py not found at:\n{HEARTBEAT_PY}")
        return
    _hb_process = subprocess.Popen(
        [sys.executable, str(HEARTBEAT_PY)],
        cwd=str(AGENT_DIR),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=="win32" else 0
    )

def stop_heartbeat():
    global _hb_process
    if _hb_process and _hb_process.poll() is None:
        _hb_process.terminate()
        try: _hb_process.wait(timeout=3)
        except: _hb_process.kill()
    _hb_process = None

# ── Main UI ───────────────────────────────────────────────────────────────────
class HeartbeatConfig:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Heartbeat Config")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w, h   = 620, 780
        self.root.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.root.minsize(500, 600)

        self._drag_x = self._drag_y = 0
        self._selected_task = None   # currently selected task dict
        self._tasks: list[dict] = []
        self._log_tail_active = False

        self._build_ui()
        self._refresh_tasks()
        self._refresh_status()
        self._start_status_poll()
        self.root.mainloop()

    # ── Layout ────────────────────────────────────────────────────────────────
    def _build_ui(self):
        outer = tk.Frame(self.root, bg=BORDER, padx=1, pady=1)
        outer.pack(fill=tk.BOTH, expand=True)
        self._inner = tk.Frame(outer, bg=BG)
        self._inner.pack(fill=tk.BOTH, expand=True)

        self._build_titlebar()
        self._hr()
        self._build_status_bar()
        self._hr()
        self._build_interval_bar()
        self._hr()
        self._build_task_panel()
        self._hr()
        self._build_add_panel()
        self._hr()
        self._build_log_panel()

    def _hr(self):
        tk.Frame(self._inner, bg=BORDER, height=1).pack(fill=tk.X)

    # ── Title bar ─────────────────────────────────────────────────────────────
    def _build_titlebar(self):
        bar = tk.Frame(self._inner, bg=BG, height=40, cursor="fleur")
        bar.pack(fill=tk.X); bar.pack_propagate(False)
        bar.bind("<ButtonPress-1>", self._drag_start)
        bar.bind("<B1-Motion>",     self._drag_move)

        tk.Frame(bar, bg=ACCENT, width=3).pack(side=tk.LEFT, fill=tk.Y)
        tk.Label(bar, text="  💓  Heartbeat Config", bg=BG, fg=TEXT,
                 font=FONT_TITLE).pack(side=tk.LEFT, padx=(8,0), fill=tk.Y)

        for sym, cmd, hfg in [("✕", self.root.destroy, RED),
                               ("–", self.root.iconify, ACCENT_HOT)]:
            lbl = tk.Label(bar, text=sym, bg=BG, fg=TEXT_DIM,
                           font=("Segoe UI", 12), cursor="hand2", padx=10)
            lbl.pack(side=tk.RIGHT, fill=tk.Y)
            lbl.bind("<Button-1>", lambda e, c=cmd: c())
            lbl.bind("<Enter>",    lambda e, l=lbl, c=hfg: l.configure(fg=c))
            lbl.bind("<Leave>",    lambda e, l=lbl: l.configure(fg=TEXT_DIM))

    # ── Status / start-stop ───────────────────────────────────────────────────
    def _build_status_bar(self):
        bar = tk.Frame(self._inner, bg=BG_PANEL, pady=10, padx=14)
        bar.pack(fill=tk.X)

        left = tk.Frame(bar, bg=BG_PANEL); left.pack(side=tk.LEFT, fill=tk.Y)
        tk.Label(left, text="STATUS", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(anchor="w")
        self._status_dot  = tk.Label(left, text="● STOPPED", bg=BG_PANEL,
                                     fg=RED, font=FONT_BOLD)
        self._status_dot.pack(anchor="w")
        self._last_run_lbl = tk.Label(left, text="Last run: never",
                                      bg=BG_PANEL, fg=TEXT_DIM, font=FONT_TINY)
        self._last_run_lbl.pack(anchor="w", pady=(2,0))

        right = tk.Frame(bar, bg=BG_PANEL); right.pack(side=tk.RIGHT)

        self._stop_btn = tk.Label(right, text="⏹  Stop", bg=RED_DIM, fg=RED,
                                  font=FONT_SMALL, padx=14, pady=7, cursor="hand2")
        self._stop_btn.pack(side=tk.RIGHT, padx=(8,0))
        self._stop_btn.bind("<Button-1>", lambda e: self._on_stop())
        self._stop_btn.bind("<Enter>",    lambda e: self._stop_btn.configure(bg=RED, fg=TEXT))
        self._stop_btn.bind("<Leave>",    lambda e: self._stop_btn.configure(bg=RED_DIM, fg=RED))

        self._start_btn = tk.Label(right, text="▶  Start", bg=GREEN_DIM, fg=GREEN,
                                   font=FONT_SMALL, padx=14, pady=7, cursor="hand2")
        self._start_btn.pack(side=tk.RIGHT)
        self._start_btn.bind("<Button-1>", lambda e: self._on_start())
        self._start_btn.bind("<Enter>",    lambda e: self._start_btn.configure(bg=GREEN, fg=BG))
        self._start_btn.bind("<Leave>",    lambda e: self._start_btn.configure(bg=GREEN_DIM, fg=GREEN))

        # Run once now button
        once_btn = tk.Label(right, text="⚡ Run now", bg=WARN_DIM, fg=WARN,
                            font=FONT_SMALL, padx=14, pady=7, cursor="hand2")
        once_btn.pack(side=tk.RIGHT, padx=(0,8))
        once_btn.bind("<Button-1>", lambda e: self._on_run_once())
        once_btn.bind("<Enter>",    lambda e: once_btn.configure(bg=WARN, fg=BG))
        once_btn.bind("<Leave>",    lambda e: once_btn.configure(bg=WARN_DIM, fg=WARN))

    # ── Interval ──────────────────────────────────────────────────────────────
    def _build_interval_bar(self):
        bar = tk.Frame(self._inner, bg=BG_PANEL, pady=10, padx=14)
        bar.pack(fill=tk.X)
        tk.Label(bar, text="INTERVAL", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(side=tk.LEFT, padx=(0,12))

        self._interval_var = tk.StringVar(value=str(read_interval()))
        for mins, label in [(10,"10m"),(15,"15m"),(30,"30m"),(60,"1h"),(120,"2h"),(1440,"daily")]:
            btn = tk.Label(bar, text=label, bg=ACCENT_DIM, fg=ACCENT_HOT,
                           font=FONT_SMALL, padx=10, pady=5, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=3)
            btn.bind("<Button-1>", lambda e, m=mins, b=btn: self._set_interval(m, b))
            btn.bind("<Enter>",    lambda e, b=btn: b.configure(bg=ACCENT, fg=TEXT))
            btn.bind("<Leave>",    lambda e, b=btn: b.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))

        tk.Label(bar, text="custom:", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_SMALL).pack(side=tk.LEFT, padx=(14,4))
        self._custom_entry = tk.Entry(bar, textvariable=self._interval_var,
                                      bg=BG_INPUT, fg=TEXT, font=FONT_MONO,
                                      bd=0, insertbackground=ACCENT, width=5)
        self._custom_entry.pack(side=tk.LEFT)
        tk.Label(bar, text="min", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_SMALL).pack(side=tk.LEFT, padx=(4,10))

        save_btn = tk.Label(bar, text="Save", bg=ACCENT_DIM, fg=ACCENT_HOT,
                            font=FONT_SMALL, padx=10, pady=5, cursor="hand2")
        save_btn.pack(side=tk.LEFT)
        save_btn.bind("<Button-1>", lambda e: self._save_interval())
        save_btn.bind("<Enter>",    lambda e: save_btn.configure(bg=ACCENT, fg=TEXT))
        save_btn.bind("<Leave>",    lambda e: save_btn.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))

        self._interval_saved_lbl = tk.Label(bar, text="", bg=BG_PANEL,
                                             fg=GREEN, font=FONT_TINY)
        self._interval_saved_lbl.pack(side=tk.LEFT, padx=8)

    # ── Task list ─────────────────────────────────────────────────────────────
    def _build_task_panel(self):
        hdr = tk.Frame(self._inner, bg=BG_PANEL, pady=8, padx=14)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="TASKS", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(side=tk.LEFT)
        tk.Label(hdr, text="click a task to edit or delete",
                 bg=BG_PANEL, fg=TEXT_DIM, font=FONT_TINY).pack(side=tk.LEFT, padx=12)

        refresh_btn = tk.Label(hdr, text="↻ Refresh", bg=BG_PANEL, fg=ACCENT_HOT,
                               font=FONT_TINY, cursor="hand2")
        refresh_btn.pack(side=tk.RIGHT)
        refresh_btn.bind("<Button-1>", lambda e: self._refresh_tasks())

        # Scrollable task list
        container = tk.Frame(self._inner, bg=BG, height=220)
        container.pack(fill=tk.X, padx=0); container.pack_propagate(False)

        self._task_canvas = tk.Canvas(container, bg=BG, bd=0, highlightthickness=0)
        sb = tk.Scrollbar(container, orient=tk.VERTICAL, bg=BG, troughcolor=BG,
                          width=6, activebackground=SCROLLBAR,
                          command=self._task_canvas.yview)
        self._task_frame = tk.Frame(self._task_canvas, bg=BG)
        self._task_frame.bind("<Configure>",
            lambda e: self._task_canvas.configure(
                scrollregion=self._task_canvas.bbox("all")))
        self._task_canvas.create_window((0,0), window=self._task_frame, anchor="nw")
        self._task_canvas.configure(yscrollcommand=sb.set)
        self._task_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self._task_canvas.bind("<MouseWheel>",
            lambda e: self._task_canvas.yview_scroll(-1*(e.delta//120), "units"))

    # ── Add task panel ────────────────────────────────────────────────────────
    def _build_add_panel(self):
        panel = tk.Frame(self._inner, bg=BG_PANEL, pady=10, padx=14)
        panel.pack(fill=tk.X)
        tk.Label(panel, text="ADD TASK", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(anchor="w", pady=(0,6))

        row = tk.Frame(panel, bg=BG_PANEL); row.pack(fill=tk.X)

        self._new_task_var = tk.StringVar()
        entry = tk.Entry(row, textvariable=self._new_task_var,
                         bg=BG_INPUT, fg=TEXT, font=FONT_MONO,
                         bd=0, insertbackground=ACCENT, relief=tk.FLAT)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6, padx=(0,10))
        entry.bind("<Return>", lambda e: self._add_task())

        self._new_type_var = tk.StringVar(value=TYPE_RECURRING)
        for ttype, label in [(TYPE_RECURRING,"🔁 Recurring"),(TYPE_ONESHOT,"▶ One-shot")]:
            fg, bg = TYPE_COLORS[ttype]
            rb = tk.Radiobutton(row, text=label, variable=self._new_type_var,
                                value=ttype, bg=BG_PANEL, fg=fg,
                                selectcolor=bg, activebackground=BG_PANEL,
                                activeforeground=fg, font=FONT_SMALL,
                                bd=0, cursor="hand2")
            rb.pack(side=tk.LEFT, padx=6)

        add_btn = tk.Label(row, text="＋ Add", bg=ACCENT_DIM, fg=ACCENT_HOT,
                           font=FONT_SMALL, padx=12, pady=6, cursor="hand2")
        add_btn.pack(side=tk.LEFT, padx=(6,0))
        add_btn.bind("<Button-1>", lambda e: self._add_task())
        add_btn.bind("<Enter>",    lambda e: add_btn.configure(bg=ACCENT, fg=TEXT))
        add_btn.bind("<Leave>",    lambda e: add_btn.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))

        # Preset templates
        tk.Label(panel, text="TEMPLATES", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(anchor="w", pady=(10,4))
        tpl_frame = tk.Frame(panel, bg=BG_PANEL); tpl_frame.pack(fill=tk.X)

        templates = [
            ("💾 System health",
             "Check CPU %, RAM usage and disk space on C: then save results to memory with key 'system_health' and tag 'heartbeat'",
             TYPE_RECURRING),
            ("📁 Desktop scan",
             "List all files created on the Desktop in the last 24 hours and save the list to memory with key 'new_desktop_files' and tag 'heartbeat'",
             TYPE_ONESHOT),
            ("⏰ Uptime",
             "Get system uptime and save it to memory with key 'uptime' and tag 'heartbeat'",
             TYPE_RECURRING),
            ("🐍 Venv check",
             "List all packages in the venv and save to memory with key 'venv_packages' and tag 'heartbeat'",
             TYPE_ONESHOT),
            ("🌐 Network check",
             "Ping google.com and save the response time to memory with key 'network_latency' and tag 'heartbeat'",
             TYPE_RECURRING),
        ]
        for label, text, ttype in templates:
            fg, bg = TYPE_COLORS[ttype]
            btn = tk.Label(tpl_frame, text=label, bg=bg, fg=fg,
                           font=FONT_TINY, padx=8, pady=4, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=(0,6), pady=2)
            btn.bind("<Button-1>", lambda e, t=text, tt=ttype: self._insert_template(t, tt))
            btn.bind("<Enter>",    lambda e, b=btn, c=fg: b.configure(bg=ACCENT_DIM, fg=ACCENT_HOT))
            btn.bind("<Leave>",    lambda e, b=btn, c=fg, bg_=bg: b.configure(bg=bg_, fg=c))

    # ── Log panel ─────────────────────────────────────────────────────────────
    def _build_log_panel(self):
        hdr = tk.Frame(self._inner, bg=BG_PANEL, pady=8, padx=14)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="LOG", bg=BG_PANEL, fg=TEXT_DIM,
                 font=FONT_TINY).pack(side=tk.LEFT)

        self._log_follow_var = tk.BooleanVar(value=True)
        tk.Checkbutton(hdr, text="follow", variable=self._log_follow_var,
                       bg=BG_PANEL, fg=TEXT_DIM, selectcolor=ACCENT_DIM,
                       activebackground=BG_PANEL, font=FONT_TINY,
                       bd=0, cursor="hand2").pack(side=tk.LEFT, padx=10)

        clr = tk.Label(hdr, text="clear log", bg=BG_PANEL, fg=TEXT_DIM,
                       font=FONT_TINY, cursor="hand2")
        clr.pack(side=tk.RIGHT)
        clr.bind("<Button-1>", lambda e: self._clear_log())
        clr.bind("<Enter>",    lambda e: clr.configure(fg=RED))
        clr.bind("<Leave>",    lambda e: clr.configure(fg=TEXT_DIM))

        log_frame = tk.Frame(self._inner, bg=BG)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=0)

        self.log_text = tk.Text(log_frame, bg=BG, fg=TEXT_DIM, font=("Consolas",9),
                                wrap=tk.WORD, bd=0, padx=12, pady=8,
                                relief=tk.FLAT, state=tk.DISABLED)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb2 = tk.Scrollbar(log_frame, bg=BG, troughcolor=BG, width=6,
                           activebackground=SCROLLBAR, command=self.log_text.yview)
        sb2.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=sb2.set)

        self.log_text.tag_configure("ok",   foreground=GREEN)
        self.log_text.tag_configure("err",  foreground=RED)
        self.log_text.tag_configure("warn", foreground=WARN)
        self.log_text.tag_configure("dim",  foreground=TEXT_DIM)

        self._start_log_tail()

    # ── Task list rendering ───────────────────────────────────────────────────
    def _refresh_tasks(self):
        self._tasks = parse_tasks()
        for w in self._task_frame.winfo_children():
            w.destroy()
        self._selected_task = None

        if not self._tasks:
            tk.Label(self._task_frame, text="  No tasks yet. Add one below.",
                     bg=BG, fg=TEXT_DIM, font=FONT_SMALL,
                     pady=16).pack(fill=tk.X)
            return

        for i, task in enumerate(self._tasks):
            fg, bg = TYPE_COLORS[task["type"]]
            row = tk.Frame(self._task_frame,
                           bg=BG_ROW if i % 2 == 0 else BG_ROW_ALT,
                           cursor="hand2")
            row.pack(fill=tk.X)

            # Type badge
            badge = tk.Label(row, text=TYPE_LABELS[task["type"]],
                             bg=bg, fg=fg, font=FONT_TINY,
                             padx=8, pady=6, width=12, anchor="w")
            badge.pack(side=tk.LEFT)

            # Task text
            txt = tk.Label(row, text=task["text"], bg=row["bg"], fg=TEXT,
                           font=FONT_MONO, anchor="w", padx=10)
            txt.pack(side=tk.LEFT, fill=tk.X, expand=True)

            # Delete button
            del_btn = tk.Label(row, text="✕", bg=row["bg"], fg=TEXT_DIM,
                               font=FONT_TINY, padx=10, pady=6, cursor="hand2")
            del_btn.pack(side=tk.RIGHT)
            del_btn.bind("<Button-1>",
                lambda e, t=task: self._delete_task(t))
            del_btn.bind("<Enter>",
                lambda e, b=del_btn: b.configure(fg=RED))
            del_btn.bind("<Leave>",
                lambda e, b=del_btn: b.configure(fg=TEXT_DIM))

            # Click row to edit
            for widget in (row, badge, txt):
                widget.bind("<Button-1>",
                    lambda e, t=task, r=row: self._select_task(t, r))
                widget.bind("<Enter>",
                    lambda e, r=row, orig=row["bg"]: r.configure(bg=ACCENT_DIM))
                widget.bind("<Leave>",
                    lambda e, r=row, orig=row["bg"]: r.configure(bg=orig))

    def _select_task(self, task: dict, row: tk.Frame):
        """Open inline edit for a task."""
        self._new_task_var.set(task["text"])
        self._new_type_var.set(task["type"])
        self._selected_task = task

    def _delete_task(self, task: dict):
        if messagebox.askyesno("Delete task",
                               f"Delete this task?\n\n{task['text']}",
                               parent=self.root):
            delete_task(task["line_num"])
            self._refresh_tasks()

    # ── Add / edit task ───────────────────────────────────────────────────────
    def _add_task(self):
        text = self._new_task_var.get().strip()
        if not text: return
        ttype = self._new_type_var.get()

        if self._selected_task:
            # Edit existing
            t = self._selected_task
            lines = HEARTBEAT_MD.read_text(encoding="utf-8").splitlines()
            if 0 <= t["line_num"] < len(lines):
                lines[t["line_num"]] = f"{TYPE_PREFIX[ttype]} {text}"
            HEARTBEAT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self._selected_task = None
        else:
            add_task(text, ttype)

        self._new_task_var.set("")
        self._refresh_tasks()

    def _insert_template(self, text: str, ttype: str):
        self._new_task_var.set(text)
        self._new_type_var.set(ttype)
        self._selected_task = None

    # ── Interval ──────────────────────────────────────────────────────────────
    def _set_interval(self, minutes: int, btn: tk.Label):
        self._interval_var.set(str(minutes))
        self._save_interval()

    def _save_interval(self):
        try:
            mins = int(self._interval_var.get())
            if mins < 1: raise ValueError
            write_interval(mins)
            self._interval_saved_lbl.configure(text=f"✓ saved ({mins}m)")
            self.root.after(2500, lambda: self._interval_saved_lbl.configure(text=""))
        except ValueError:
            self._interval_saved_lbl.configure(text="❌ invalid", fg=RED)
            self.root.after(2000, lambda: self._interval_saved_lbl.configure(text="", fg=GREEN))

    # ── Start / stop ──────────────────────────────────────────────────────────
    def _on_start(self):
        if is_running():
            self._append_log("Already running.\n", "warn"); return
        self._save_interval()
        start_heartbeat()
        self.root.after(400, self._refresh_status)
        self._append_log("▶ Heartbeat started.\n", "ok")

    def _on_stop(self):
        stop_heartbeat()
        self._refresh_status()
        self._append_log("⏹ Heartbeat stopped.\n", "warn")

    def _on_run_once(self):
        """Fire one cycle immediately in a background thread."""
        self._append_log("⚡ Running one cycle now…\n", "warn")
        def _run():
            try:
                result = subprocess.run(
                    [sys.executable, str(HEARTBEAT_PY), "--once"],
                    cwd=str(AGENT_DIR), capture_output=True, text=True, timeout=120
                )
                out = (result.stdout or "") + (result.stderr or "")
                self.root.after(0, self._append_log, out or "Done.\n", "ok")
            except Exception as e:
                self.root.after(0, self._append_log, f"Error: {e}\n", "err")
        threading.Thread(target=_run, daemon=True).start()

    # ── Status poll ───────────────────────────────────────────────────────────
    def _refresh_status(self):
        if is_running():
            self._status_dot.configure(text="● RUNNING", fg=GREEN)
        else:
            self._status_dot.configure(text="● STOPPED", fg=RED)

        # Read last run time from log
        if HEARTBEAT_LOG.exists():
            try:
                lines = HEARTBEAT_LOG.read_text(encoding="utf-8").splitlines()
                for line in reversed(lines):
                    if "HEARTBEAT CYCLE START" in line:
                        ts = line[1:20]
                        self._last_run_lbl.configure(text=f"Last run: {ts}")
                        break
            except Exception:
                pass

    def _start_status_poll(self):
        def _poll():
            while True:
                self.root.after(0, self._refresh_status)
                time.sleep(5)
        threading.Thread(target=_poll, daemon=True).start()

    # ── Log tail ──────────────────────────────────────────────────────────────
    def _start_log_tail(self):
        self._log_pos = 0
        def _tail():
            while True:
                try:
                    if HEARTBEAT_LOG.exists():
                        with open(HEARTBEAT_LOG, "r", encoding="utf-8", errors="replace") as f:
                            f.seek(self._log_pos)
                            new = f.read()
                            self._log_pos = f.tell()
                        if new:
                            self.root.after(0, self._append_log, new)
                except Exception:
                    pass
                time.sleep(1)
        threading.Thread(target=_tail, daemon=True).start()

    def _append_log(self, text: str, tag: str = ""):
        self.log_text.config(state=tk.NORMAL)
        if tag:
            self.log_text.insert(tk.END, text, tag)
        else:
            # Auto-colour based on content
            for line in text.splitlines(keepends=True):
                if "✅" in line or "COMPLETE" in line:
                    self.log_text.insert(tk.END, line, "ok")
                elif "❌" in line or "Error" in line:
                    self.log_text.insert(tk.END, line, "err")
                elif "⚠" in line or "START" in line or "STOP" in line:
                    self.log_text.insert(tk.END, line, "warn")
                else:
                    self.log_text.insert(tk.END, line, "dim")
        self.log_text.config(state=tk.DISABLED)
        if self._log_follow_var.get():
            self.log_text.see(tk.END)

    def _clear_log(self):
        if messagebox.askyesno("Clear log",
                               "Clear heartbeat_log.txt?", parent=self.root):
            HEARTBEAT_LOG.write_text("", encoding="utf-8")
            self.log_text.config(state=tk.NORMAL)
            self.log_text.delete("1.0", tk.END)
            self.log_text.config(state=tk.DISABLED)
            self._log_pos = 0

    # ── Drag ──────────────────────────────────────────────────────────────────
    def _drag_start(self, e):
        self._drag_x = e.x_root - self.root.winfo_x()
        self._drag_y = e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        self.root.geometry(f"+{e.x_root-self._drag_x}+{e.y_root-self._drag_y}")


# ── Entry ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    HeartbeatConfig()