"""
agent_ui.py — Main entry point. Floating PC Agent chat UI.

Run: python agent_ui.py

File layout:
    config.py         — paths, tokens, model constants
    memory.py         — SQLite + FTS5 persistent memory
    workflows.py      — workflow engine (recorder, store, tools)
    tools_registry.py — ToolRegistry (auto-loads tools/*.py)
    model_clients.py  — Claude / Gemini / Groq inference loops
    voice.py          — audio I/O
    widgets.py        — Dropdown, ImagePanel, RecordingBar
    agent_ui.py       — (this file) main window & app
"""
from __future__ import annotations
import asyncio
import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from typing import List

# ── Environment + dep guard (config triggers registry load) ──────────────────
import config

for _pkg, _pip in [
    ("anthropic",  "anthropic"),
    ("pydantic_ai","pydantic-ai"),
    ("pyautogui",  "pyautogui"),
]:
    try:
        __import__(_pkg)
    except ImportError:
        sys.exit(f"❌  Run:  pip install {_pip}")

import pyautogui
pyautogui.PAUSE = 0.05

try:
    from python_agent import UV, VENV_DIR, VENV_PYTHON, _ensure_venv
    _ensure_venv()
except ImportError as e:
    sys.exit(f"❌ Could not import python_agent.py: {e}")

# ── Project imports ───────────────────────────────────────────────────────────
from config import (
    BG, BG_INPUT, BG_TRAY, BG_MODEL, BG_PANEL,
    CL_P, CL_DIM, CL_HOT,
    GM_P, GM_DIM, GM_HOT,
    GQ_P, GQ_DIM, GQ_HOT,
    WF_P, WF_DIM, WF_HOT,
    TEXT, TEXT_DIM, TEXT_USER, TEXT_BOT, TEXT_ERR, TEXT_WARN,
    BORDER, SCROLL_C,
    F_MONO, F_SMALL, F_TITLE, F_TINY, F_BADGE, F_INPUT, F_PROMPT,
    MODEL_OPTIONS, GROQ_VOICES,
    WIN_W, WIN_H, WIN_MIN_W, WIN_MIN_H, WIN_ALPHA, WIN_MARGIN,
    is_sonnet, is_haiku, is_gemini, is_groq, model_api_id,
)
from tools_registry import registry
from model_clients  import build_claude_agents, run_gemini, run_groq, Deps
from workflows      import store as wf_store, recorder as wf_recorder
import voice as _voice
from widgets        import Dropdown, ImagePanel, RecordingBar


# ═══════════════════════════════════════════════════════════════════════════════
# §1  AGENT INSTANCES + EVENT LOOP
# ═══════════════════════════════════════════════════════════════════════════════

_agent_sonnet, _agent_haiku = build_claude_agents(registry)

_loop = asyncio.new_event_loop()
threading.Thread(
    target=lambda: (asyncio.set_event_loop(_loop), _loop.run_forever()),
    daemon=True,
).start()


# ═══════════════════════════════════════════════════════════════════════════════
# §2  AGENT UI
# ═══════════════════════════════════════════════════════════════════════════════

class AgentUI:
    MAX_HISTORY = 40

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("PC Agent")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)

        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.geometry(f"{WIN_W}x{WIN_H}+{sw - WIN_W - WIN_MARGIN}+{(sh - WIN_H) // 2}")
        self.root.minsize(WIN_MIN_W, WIN_MIN_H)
        self.root.attributes("-topmost", True, "-alpha", 0.0)
        self.root.overrideredirect(True)

        self._history   = {"sonnet": [], "haiku": [], "gemini": [], "groq": []}
        self._running   = False
        self._mic_active= False
        self._drag_x    = self._drag_y = 0
        self._cmd_hist: List[str] = []
        self._cmd_idx   = -1
        self._wf_open   = False

        self._model_var      = tk.StringVar(value=MODEL_OPTIONS[0])
        self._voice_in_var   = tk.BooleanVar(value=False)
        self._voice_out_var  = tk.BooleanVar(value=False)
        self._voice_name_var = tk.StringVar(value=GROQ_VOICES[0])

        self._build_ui()
        self._bind_keys()
        self._fade_in()

    # ── model helpers ─────────────────────────────────────────────────────────
    def _mv(self)          -> str:  return self._model_var.get()
    def _is_gemini(self)   -> bool: return is_gemini(self._mv())
    def _is_groq(self)     -> bool: return is_groq(self._mv())
    def _is_sonnet(self)   -> bool: return is_sonnet(self._mv())
    def _hist_key(self)    -> str:
        if is_sonnet(self._mv()): return "sonnet"
        if is_haiku(self._mv()):  return "haiku"
        if is_gemini(self._mv()): return "gemini"
        return "groq"

    def _accent(self):
        mv = self._mv()
        if is_gemini(mv): return GM_P,  GM_DIM,  GM_HOT
        if is_groq(mv):   return GQ_P,  GQ_DIM,  GQ_HOT
        return CL_P, CL_DIM, CL_HOT

    # ─────────────────────────────────────────────────────────────────────────
    # BUILD
    # ─────────────────────────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg=BORDER, padx=1, pady=1)
        outer.pack(fill=tk.BOTH, expand=True)
        self._inner = tk.Frame(outer, bg=BG)
        self._inner.pack(fill=tk.BOTH, expand=True)

        self._build_titlebar()
        self._hr()
        self._build_model_bar()
        self._hr()
        self._build_workflow_panel()

        self._img_div   = tk.Frame(self._inner, bg=BORDER, height=1)
        self._img_outer = tk.Frame(self._inner, bg=BG_PANEL)
        self._img_panel = ImagePanel(
            self._img_outer,
            on_change=lambda p: self._set_status(f"{len(p)} image(s) attached" if p else "idle"),
        )
        self._img_panel.pack(fill=tk.X)

        self._build_chat()
        self._hr()
        self._build_voice_tray()
        self._hr()
        self._build_status_bar()
        self._hr()
        self._build_input()
        self._build_resize_grip()
        self._on_model_change(self._mv())

    def _hr(self) -> None:
        tk.Frame(self._inner, bg=BORDER, height=1).pack(fill=tk.X)

    # ── Title bar ─────────────────────────────────────────────────────────────
    def _build_titlebar(self) -> None:
        bar = tk.Frame(self._inner, bg=BG, height=42, cursor="fleur")
        bar.pack(fill=tk.X); bar.pack_propagate(False)
        bar.bind("<ButtonPress-1>", self._drag_start)
        bar.bind("<B1-Motion>",     self._drag_move)

        self._stripe = tk.Frame(bar, bg=CL_P, width=3)
        self._stripe.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(bar, text="  ⬡  PC Agent", bg=BG, fg=TEXT,
                 font=F_TITLE, anchor="w").pack(side=tk.LEFT, padx=(8, 0), fill=tk.Y)

        self._mbadge = tk.Label(bar, text="sonnet 4.6",
                                bg=CL_DIM, fg=CL_P, font=F_BADGE, padx=8, pady=2)
        self._mbadge.pack(side=tk.LEFT, padx=8)

        self._wfbadge = tk.Label(bar, text=self._wf_badge_txt(),
                                  bg=WF_DIM, fg=WF_HOT, font=F_BADGE,
                                  padx=8, pady=2, cursor="hand2")
        self._wfbadge.pack(side=tk.LEFT, padx=2)
        self._wfbadge.bind("<Button-1>", lambda e: self._toggle_wf())
        self._wfbadge.bind("<Enter>",    lambda e: self._wfbadge.configure(bg=WF_P, fg=BG))
        self._wfbadge.bind("<Leave>",    lambda e: self._wfbadge.configure(bg=WF_DIM, fg=WF_HOT))

        for sym, fn, hfg in [("✕", self._close, TEXT_ERR), ("–", self._minimize, CL_HOT)]:
            lbl = tk.Label(bar, text=sym, bg=BG, fg=TEXT_DIM,
                           font=("Segoe UI", 12 if sym == "✕" else 14),
                           cursor="hand2", padx=10)
            lbl.pack(side=tk.RIGHT, fill=tk.Y)
            lbl.bind("<Button-1>", lambda e, f=fn: f())
            lbl.bind("<Enter>",    lambda e, l=lbl, c=hfg: l.configure(fg=c))
            lbl.bind("<Leave>",    lambda e, l=lbl: l.configure(fg=TEXT_DIM))

    def _wf_badge_txt(self) -> str:
        return f"⚡ {len(wf_store.list_all())} wf"

    # ── Model bar ─────────────────────────────────────────────────────────────
    def _build_model_bar(self) -> None:
        bar = tk.Frame(self._inner, bg=BG_MODEL, pady=8, padx=12)
        bar.pack(fill=tk.X)
        tk.Label(bar, text="MODEL", bg=BG_MODEL, fg=TEXT_DIM, font=F_TINY).pack(side=tk.LEFT, padx=(0, 10))
        self._dd = Dropdown(bar, self._model_var, MODEL_OPTIONS, self._on_model_change)
        self._dd.widget.pack(side=tk.LEFT)

        def chips(bg, items):
            f = tk.Frame(bar, bg=BG_MODEL)
            for txt, fg in items:
                tk.Label(f, text=txt, bg=bg, fg=fg, font=F_TINY, padx=5, pady=2).pack(side=tk.LEFT, padx=2)
            return f

        self._caps = {
            "sonnet": chips(CL_DIM, [("🧠 smart", CL_HOT), ("⚡ tools", CL_HOT)]),
            "haiku":  chips(CL_DIM, [("⚡ fast",  CL_HOT), ("💰 cheap", CL_HOT)]),
            "gemini": chips(GM_DIM, [("🖼 vision",GM_HOT), ("📄 pdf",   GM_HOT)]),
            "groq":   chips(GQ_DIM, [("⚡ fast",  GQ_HOT), ("🆓 free",  GQ_HOT)]),
        }

    # ── Workflow panel ─────────────────────────────────────────────────────────
    def _build_workflow_panel(self) -> None:
        self._wf_outer = tk.Frame(self._inner, bg=BG_PANEL)
        self._wf_outer.pack(fill=tk.X)

        hdr = tk.Frame(self._wf_outer, bg=BG_PANEL, padx=12, pady=5)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="⚡  WORKFLOWS", bg=BG_PANEL, fg=WF_P, font=F_TINY).pack(side=tk.LEFT)
        self._wf_toggle = tk.Label(hdr, text="show ▾", bg=BG_PANEL, fg=TEXT_DIM,
                                    font=F_TINY, cursor="hand2")
        self._wf_toggle.pack(side=tk.RIGHT)
        hdr.bind("<Button-1>",          lambda e: self._toggle_wf())
        self._wf_toggle.bind("<Button-1>", lambda e: self._toggle_wf())

        self._wf_body = tk.Frame(self._wf_outer, bg=BG_PANEL)

        btn_row = tk.Frame(self._wf_body, bg=BG_PANEL, padx=12, pady=4)
        btn_row.pack(fill=tk.X)
        btns = [
            ("📋 List",      lambda: self._quick_send("list my saved workflows")),
            ("🔴 Discover",  lambda: self._quick_type("Discover a new workflow called: ")),
            ("▶ Run",        lambda: self._quick_type("Run workflow: ")),
            ("🔄 Tools",     lambda: self._reload_tools()),
        ]
        for label, handler in btns:
            b = tk.Label(btn_row, text=label, bg=WF_DIM, fg=WF_HOT,
                         font=F_SMALL, padx=8, pady=4, cursor="hand2")
            b.pack(side=tk.LEFT, padx=(0, 5))
            b.bind("<Button-1>", lambda e, h=handler: h())
            b.bind("<Enter>",    lambda e, w=b: w.configure(bg=WF_P, fg=BG))
            b.bind("<Leave>",    lambda e, w=b: w.configure(bg=WF_DIM, fg=WF_HOT))

        self._wf_list = tk.Frame(self._wf_body, bg=BG_PANEL, padx=12)
        self._wf_list.pack(fill=tk.X, pady=(0, 6))

        tk.Frame(self._wf_outer, bg=BORDER, height=1).pack(fill=tk.X)

    def _toggle_wf(self) -> None:
        self._wf_open = not self._wf_open
        if self._wf_open:
            self._wf_body.pack(fill=tk.X, after=self._wf_outer.winfo_children()[0])
            self._wf_toggle.configure(text="hide ▴")
            self._refresh_wf_list()
        else:
            self._wf_body.pack_forget()
            self._wf_toggle.configure(text="show ▾")

    def _refresh_wf_list(self) -> None:
        for w in self._wf_list.winfo_children():
            w.destroy()
        wfs = wf_store.list_all()
        self._wfbadge.configure(text=self._wf_badge_txt())
        if not wfs:
            tk.Label(self._wf_list, text="No workflows yet — ask the agent to discover one.",
                     bg=BG_PANEL, fg=TEXT_DIM, font=F_TINY, pady=4).pack(anchor="w")
            return
        for wf in wfs[:10]:
            row = tk.Frame(self._wf_list, bg=BG_PANEL, pady=1)
            row.pack(fill=tk.X)
            lbl = tk.Label(row, text=f"• {wf['name']}", bg=BG_PANEL, fg=WF_HOT,
                           font=F_SMALL, anchor="w", cursor="hand2")
            lbl.pack(side=tk.LEFT)
            tk.Label(row, text=f"({wf.get('runs', 0)}×)", bg=BG_PANEL,
                     fg=TEXT_DIM, font=F_TINY).pack(side=tk.LEFT, padx=4)
            lbl.bind("<Button-1>", lambda e, n=wf["name"]: self._quick_send(f"run workflow '{n}'"))
            lbl.bind("<Enter>",    lambda e, l=lbl: l.configure(fg=WF_P))
            lbl.bind("<Leave>",    lambda e, l=lbl: l.configure(fg=WF_HOT))
        extra = len(wfs) - 10
        if extra > 0:
            tk.Label(self._wf_list, text=f"… +{extra} more",
                     bg=BG_PANEL, fg=TEXT_DIM, font=F_TINY).pack(anchor="w")

    def _reload_tools(self) -> None:
        n = registry.reload_external()
        self._batch([("warn", f"🔄 Tools reloaded: {n} new function(s).\n"), ("sep", "─" * 56 + "\n")])

    def _quick_send(self, txt: str) -> None:
        self.input_box.delete("1.0", tk.END)
        self.input_box.insert("1.0", txt)
        self._submit()

    def _quick_type(self, prefix: str) -> None:
        self.input_box.delete("1.0", tk.END)
        self.input_box.insert("1.0", prefix)
        self.input_box.focus_set()
        self.input_box.mark_set(tk.INSERT, tk.END)

    # ── Chat ──────────────────────────────────────────────────────────────────
    def _build_chat(self) -> None:
        self._chat_frame = tk.Frame(self._inner, bg=BG)
        self._chat_frame.pack(fill=tk.BOTH, expand=True)

        self.chat = tk.Text(
            self._chat_frame, bg=BG, fg=TEXT, font=F_MONO,
            wrap=tk.WORD, bd=0, padx=16, pady=12, relief=tk.FLAT,
            state=tk.DISABLED, cursor="arrow", selectbackground=CL_DIM,
        )
        self.chat.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb = tk.Scrollbar(self._chat_frame, bg=BG, troughcolor=BG,
                          width=5, activebackground=SCROLL_C)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat.config(yscrollcommand=sb.set)
        sb.config(command=self.chat.yview)

        for tag, fg, font in [
            ("you_lbl",  CL_P,      F_BADGE),
            ("you",      TEXT_USER, F_MONO),
            ("bot_lbl",  TEXT_DIM,  F_BADGE),
            ("snnt_lbl", CL_HOT,    F_BADGE),
            ("gem_lbl",  GM_HOT,    F_BADGE),
            ("groq_lbl", GQ_HOT,    F_BADGE),
            ("bot",      TEXT_BOT,  F_MONO),
            ("tool",     TEXT_DIM,  ("Consolas", 9)),
            ("wf_tool",  WF_HOT,    ("Consolas", 9)),
            ("err",      TEXT_ERR,  F_MONO),
            ("warn",     TEXT_WARN, F_SMALL),
            ("sep",      BORDER,    F_MONO),
            ("voice",    CL_HOT,    F_SMALL),
        ]:
            self.chat.tag_configure(tag, foreground=fg, font=font)

        self._rec_bar = RecordingBar(self._chat_frame)

        self.root.after(60, lambda: self._batch([
            ("snnt_lbl", "AGENT\n"),
            ("bot",      "Ready. Ask me anything, automate your PC, or say 'discover workflow'.\n"),
            ("sep",      "─" * 56 + "\n"),
        ]))

    # ── Voice tray ────────────────────────────────────────────────────────────
    def _build_voice_tray(self) -> None:
        tray = tk.Frame(self._inner, bg=BG_TRAY, pady=7, padx=12)
        tray.pack(fill=tk.X)
        tk.Label(tray, text="VOICE", bg=BG_TRAY, fg=TEXT_DIM, font=F_TINY).pack(side=tk.LEFT, padx=(0, 10))
        for text, var, cmd in [
            ("🎙 speech input",  self._voice_in_var,  self._on_vi),
            ("🔊 speak replies", self._voice_out_var, self._on_vo),
        ]:
            tk.Checkbutton(tray, text=text, variable=var, bg=BG_TRAY, fg=TEXT_DIM,
                           selectcolor=CL_DIM, activebackground=BG_TRAY, activeforeground=CL_HOT,
                           font=F_SMALL, bd=0, cursor="hand2", command=cmd).pack(side=tk.LEFT, padx=(0, 14))
        tk.Label(tray, text="voice:", bg=BG_TRAY, fg=TEXT_DIM, font=F_SMALL).pack(side=tk.LEFT)
        vm = tk.OptionMenu(tray, self._voice_name_var, *GROQ_VOICES)
        vm.config(bg=CL_DIM, fg=CL_HOT, activebackground=CL_DIM, activeforeground=TEXT,
                  font=F_SMALL, bd=0, relief=tk.FLAT, highlightthickness=0, cursor="hand2", padx=6)
        vm["menu"].config(bg=BG_INPUT, fg=TEXT, activebackground=CL_DIM,
                          activeforeground=CL_HOT, font=F_SMALL, bd=0)
        vm.pack(side=tk.LEFT, padx=(4, 0))
        self._mic_ind = tk.Label(tray, text="● REC", bg=BG_TRAY, fg=TEXT_ERR, font=F_TINY)

    # ── Status bar ────────────────────────────────────────────────────────────
    def _build_status_bar(self) -> None:
        bar = tk.Frame(self._inner, bg=BG_INPUT, height=24)
        bar.pack(fill=tk.X); bar.pack_propagate(False)
        self.status_var = tk.StringVar(value="  idle")
        tk.Label(bar, textvariable=self.status_var, bg=BG_INPUT, fg=TEXT_DIM,
                 font=F_SMALL, anchor="w").pack(side=tk.LEFT, fill=tk.Y, padx=4)
        tk.Label(bar, text=f"venv: {VENV_DIR.name}", bg=BG_INPUT, fg=CL_DIM,
                 font=F_SMALL).pack(side=tk.RIGHT, padx=8)

    # ── Input ─────────────────────────────────────────────────────────────────
    def _build_input(self) -> None:
        frame = tk.Frame(self._inner, bg=BG_INPUT, pady=8, padx=10)
        frame.pack(fill=tk.X)
        tk.Label(frame, text="›", bg=BG_INPUT, fg=CL_P, font=F_PROMPT).pack(side=tk.LEFT, padx=(0, 6))
        self.input_box = tk.Text(frame, bg=BG_INPUT, fg=TEXT, font=F_INPUT,
                                  bd=0, relief=tk.FLAT, insertbackground=CL_P,
                                  selectbackground=CL_DIM, height=3, wrap=tk.WORD)
        self.input_box.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.input_box.focus_set()
        send = tk.Label(frame, text="⏎", bg=BG_INPUT, fg=CL_P,
                        font=("Segoe UI", 14), cursor="hand2", padx=6)
        send.pack(side=tk.RIGHT)
        send.bind("<Button-1>", lambda e: self._submit())
        send.bind("<Enter>",    lambda e: send.configure(fg=CL_HOT))
        send.bind("<Leave>",    lambda e: send.configure(fg=CL_P))

    # ── Resize grip ───────────────────────────────────────────────────────────
    def _build_resize_grip(self) -> None:
        T = 6
        for cur, rx, ry, rw, rh, x, y, mdx, mdy, sdw, sdh in [
            ("size_nw_se",         0,  0,  None, None, 0,  0,  1, 1,-1,-1),
            ("size_ne_sw",        -1,  0,  None, None,-T,  0,  0, 1, 1,-1),
            ("size_ne_sw",         0, -1,  None, None, 0, -T,  1, 0,-1, 1),
            ("size_nw_se",        -1, -1,  None, None,-T, -T,  0, 0, 1, 1),
            ("sb_v_double_arrow",  0,  0,  1.0,  None, 0,  0,  0, 1, 0,-1),
            ("sb_v_double_arrow",  0, -1,  1.0,  None, 0, -T,  0, 0, 0, 1),
            ("sb_h_double_arrow",  0,  0,  None, 1.0,  0,  0,  1, 0,-1, 0),
            ("sb_h_double_arrow", -1,  0,  None, 1.0, -T,  0,  0, 0, 1, 0),
        ]:
            f = tk.Frame(self.root, cursor=cur, bg=BG, takefocus=0)
            kw: dict = {"x": x, "y": y}
            if rw is not None: kw["relwidth"]  = rw
            else:              kw["width"]     = T
            if rh is not None: kw["relheight"] = rh
            else:              kw["height"]    = T
            f.place(relx=1.0 if rx == -1 else 0, rely=1.0 if ry == -1 else 0, **kw)
            m = (mdx, mdy, sdw, sdh)
            f.bind("<ButtonPress-1>", lambda e, m=m: self._rs_start(e, m))
            f.bind("<B1-Motion>",     lambda e, m=m: self._rs_drag(e, m))
        tk.Label(self._inner, text="◢", bg=BG_INPUT, fg=TEXT_DIM,
                 font=("Segoe UI", 8)).place(relx=1.0, rely=1.0, x=-16, y=-16)

    def _rs_start(self, e, m) -> None:
        self._rs = (e.x_root, e.y_root,
                    self.root.winfo_width(), self.root.winfo_height(),
                    self.root.winfo_x(),     self.root.winfo_y(), m)

    def _rs_drag(self, e, m) -> None:
        x0, y0, w0, h0, ox, oy, _ = self._rs
        mdx, mdy, sdw, sdh = m
        dx, dy = e.x_root - x0, e.y_root - y0
        nw = max(WIN_MIN_W, w0 + sdw * dx)
        nh = max(WIN_MIN_H, h0 + sdh * dy)
        nx = ox + (mdx * dx if mdx else 0)
        ny = oy + (mdy * dy if mdy else 0)
        if mdx and nw == WIN_MIN_W: nx = ox + w0 - WIN_MIN_W
        if mdy and nh == WIN_MIN_H: ny = oy + h0 - WIN_MIN_H
        self.root.geometry(f"{int(nw)}x{int(nh)}+{int(nx)}+{int(ny)}")

    # ── Keys ──────────────────────────────────────────────────────────────────
    def _bind_keys(self) -> None:
        self.input_box.bind("<Return>",       self._on_enter)
        self.input_box.bind("<Shift-Return>", lambda e: None)
        self.input_box.bind("<Up>",           self._hist_up)
        self.root.bind("<Escape>",            lambda e: self._close())

    def _on_enter(self, e):
        raw = self.input_box.get("1.0", tk.END).strip()
        if not raw and self._voice_in_var.get():
            self._start_voice()
        else:
            self._submit()
        return "break"

    def _hist_up(self, _) -> None:
        if not self._cmd_hist: return
        self._cmd_idx = min(self._cmd_idx + 1, len(self._cmd_hist) - 1)
        self.input_box.delete("1.0", tk.END)
        self.input_box.insert("1.0", self._cmd_hist[-(self._cmd_idx + 1)])

    # ── Model change ──────────────────────────────────────────────────────────
    def _on_model_change(self, label: str) -> None:
        acc, dim, hot = self._accent()
        self._stripe.configure(bg=acc)
        self._mbadge.configure(bg=dim, fg=acc)

        for f in self._caps.values(): f.pack_forget()
        self._img_outer.pack_forget()
        self._img_div.pack_forget()

        if   is_sonnet(label): self._mbadge.configure(text="sonnet 4.6");        self._caps["sonnet"].pack(side=tk.LEFT, padx=(14,0))
        elif is_haiku(label):  self._mbadge.configure(text="haiku 4.5");          self._caps["haiku"].pack(side=tk.LEFT, padx=(14,0))
        elif is_gemini(label): self._mbadge.configure(text="gemini 3.1 flash-lite"); self._caps["gemini"].pack(side=tk.LEFT, padx=(14,0)); self._img_outer.pack(fill=tk.X, before=self._chat_frame); self._img_div.pack(fill=tk.X, before=self._chat_frame)
        else:                  self._mbadge.configure(text="groq llama-3.1");     self._caps["groq"].pack(side=tk.LEFT, padx=(14,0)); self._img_panel.clear()

        self._batch([("warn", f"⚙ {model_api_id(label)}\n"), ("sep", "─" * 56 + "\n")])

    # ─────────────────────────────────────────────────────────────────────────
    # CHAT HELPERS
    # ─────────────────────────────────────────────────────────────────────────

    def _append(self, tag: str, text: str) -> None:
        bot = self.chat.yview()[1] >= 0.97
        self.chat.config(state=tk.NORMAL)
        self.chat.insert(tk.END, text, tag)
        self.chat.config(state=tk.DISABLED)
        if bot: self.chat.see(tk.END)

    def _batch(self, parts) -> None:
        bot = self.chat.yview()[1] >= 0.97
        self.chat.config(state=tk.NORMAL)
        for tag, text in parts:
            self.chat.insert(tk.END, text, tag)
        self.chat.config(state=tk.DISABLED)
        if bot: self.chat.see(tk.END)

    def _set_status(self, t: str) -> None:
        self.status_var.set(f"  {t}")

    # ─────────────────────────────────────────────────────────────────────────
    # VOICE
    # ─────────────────────────────────────────────────────────────────────────

    def _on_vi(self) -> None:
        on = self._voice_in_var.get()
        self._batch([("voice", ("🎙 Voice input on — press Enter on empty box to record.\n" if on else "🎙 Voice input off.\n")), ("sep", "─"*56+"\n")])

    def _on_vo(self) -> None:
        on = self._voice_out_var.get()
        self._batch([("voice", (f"🔊 Voice output on — {self._voice_name_var.get()}.\n" if on else "🔊 Voice output off.\n")), ("sep", "─"*56+"\n")])

    def _start_voice(self) -> None:
        if self._mic_active or self._running: return
        self._mic_active = True
        self._set_status(f"recording… ({_voice.RECORD_SECONDS}s)")
        self._mic_ind.pack(side=tk.RIGHT, padx=8)
        def work():
            try:
                path = _voice.record_audio()
                self.root.after(0, self._set_status, "transcribing…")
                text = _voice.transcribe(path)
                os.unlink(path)
                self.root.after(0, self._finish_voice, text)
            except Exception as ex:
                self.root.after(0, self._voice_err, ex)
        threading.Thread(target=work, daemon=True).start()

    def _finish_voice(self, text: str) -> None:
        self._mic_active = False; self._mic_ind.pack_forget()
        if not text.strip(): self._set_status("idle"); self._append("voice","🎙 (nothing detected)\n"); return
        self.input_box.delete("1.0", tk.END); self.input_box.insert("1.0", text); self._submit()

    def _voice_err(self, ex: Exception) -> None:
        self._mic_active = False; self._mic_ind.pack_forget(); self._set_status("voice error")
        self._batch([("err", f"❌ Voice: {ex}\n"), ("sep", "─"*56+"\n")])

    def _speak_reply(self, text: str) -> None:
        v = self._voice_name_var.get(); self._set_status(f"speaking ({v})…")
        def work():
            try: _voice.speak(text, v); self.root.after(0, self._set_status, "idle")
            except Exception as ex: self.root.after(0, self._voice_err, ex)
        threading.Thread(target=work, daemon=True).start()

    # ─────────────────────────────────────────────────────────────────────────
    # DRAG
    # ─────────────────────────────────────────────────────────────────────────

    def _drag_start(self, e) -> None: self._drag_x, self._drag_y = e.x_root-self.root.winfo_x(), e.y_root-self.root.winfo_y()
    def _drag_move(self,  e) -> None: self.root.geometry(f"+{e.x_root-self._drag_x}+{e.y_root-self._drag_y}")

    # ─────────────────────────────────────────────────────────────────────────
    # SUBMIT
    # ─────────────────────────────────────────────────────────────────────────

    def _trim(self, hist, label: str):
        if len(hist) > self.MAX_HISTORY:
            hist = hist[-(self.MAX_HISTORY//2):]
            self.root.after(0, self._append, "warn", f"⚠ {label} history trimmed.\n")
        return hist

    def _submit(self) -> None:
        raw = self.input_box.get("1.0", tk.END).strip()
        if not raw or self._running: return
        self.input_box.delete("1.0", tk.END)
        self._cmd_hist.append(raw); self._cmd_idx = -1
        cmd = raw.lower()

        if cmd in ("clear","cls"):
            self.chat.config(state=tk.NORMAL); self.chat.delete("1.0",tk.END); self.chat.config(state=tk.DISABLED); return

        if cmd == "reset":
            for k in self._history: self._history[k].clear()
            self._img_panel.clear()
            self._batch([("warn","⚠ Histories cleared.\n"),("sep","─"*56+"\n")]); return

        if cmd in ("workflows","wf"):
            from workflows import workflow_list
            self._batch([("wf_tool", workflow_list()+"\n"),("sep","─"*56+"\n")])
            if self._wf_open: self._refresh_wf_list()
            return

        if cmd == "packages":
            res = subprocess.run([str(UV),"pip","list","--python",str(VENV_PYTHON)],capture_output=True,text=True)
            self._batch([("you_lbl","YOU\n"),("you",raw+"\n"),("bot_lbl","AGENT\n"),("bot",res.stdout or res.stderr or "(none)\n"),("sep","─"*56+"\n")]); return

        if cmd == "reload tools":
            self._reload_tools(); return

        img_paths = self._img_panel.get_paths() if self._is_gemini() else []
        sfx = f" [+{len(img_paths)} images]\n" if img_paths else "\n"
        self._batch([("you_lbl","YOU\n"),("you", raw+sfx+"\n")])
        self._running = True; self._set_status("thinking…")

        if   self._is_gemini(): coro = self._t_gemini(raw, img_paths)
        elif self._is_groq():   coro = self._t_groq(raw)
        elif self._is_sonnet(): coro = self._t_claude(raw, "sonnet")
        else:                   coro = self._t_claude(raw, "haiku")

        asyncio.run_coroutine_threadsafe(coro, _loop).add_done_callback(self._on_done)

    def _on_done(self, fut) -> None:
        if exc := fut.exception():
            self.root.after(0, self._handle_exc, exc)

    def _handle_exc(self, exc: Exception) -> None:
        s = str(exc).lower()
        if "authentication" in s or "api_key" in s: disp = "❌ API key error."
        elif "rate_limit"   in s:                   disp = "❌ Rate limited — wait a moment."
        elif "context"      in s:                   disp = "❌ Context too long — type 'reset'."
        else:                                        disp = f"❌ {exc}"
        self._batch([("bot_lbl","AGENT\n"),("err",disp+"\n"),("sep","─"*56+"\n")])
        self._set_status("error"); self._running = False

    def _show(self, lbl_tag, lbl_text, reply, calls, speak) -> None:
        wf  = [c for c in calls if "workflow" in c.lower()]
        nor = [c for c in calls if "workflow" not in c.lower()]
        parts = [(lbl_tag, lbl_text), ("bot", reply+"\n")]
        if wf:  parts.append(("wf_tool", "\n".join(wf)+"\n"))
        if nor: parts.append(("tool",    "\n".join(nor)+"\n"))
        parts.append(("sep","─"*56+"\n"))
        self._batch(parts)
        self._set_status("idle"); self._running = False
        if wf and self._wf_open: self.root.after(300, self._refresh_wf_list)
        if speak: self._speak_reply(reply)

    # ─────────────────────────────────────────────────────────────────────────
    # ASYNC TASKS
    # ─────────────────────────────────────────────────────────────────────────

    async def _t_claude(self, prompt: str, variant: str) -> None:
        agent    = _agent_sonnet if variant=="sonnet" else _agent_haiku
        lbl_tag  = "snnt_lbl" if variant=="sonnet" else "bot_lbl"
        lbl_text = "SONNET 4.6\n" if variant=="sonnet" else "HAIKU 4.5\n"
        name     = "Claude Sonnet" if variant=="sonnet" else "Claude Haiku"
        self.root.after(0, self._set_status, f"calling {name.lower()}…")
        try:
            result = await agent.run(prompt, deps=Deps(), message_history=self._history[variant])
            calls  = []
            for msg in result.new_messages():
                if hasattr(msg,"parts"):
                    for part in msg.parts:
                        if hasattr(part,"tool_name"):
                            calls.append(f"  🔧 {part.tool_name}")
            self._history[variant] = self._trim(list(result.all_messages()), name)
            self.root.after(0, self._show, lbl_tag, lbl_text, result.output, calls, self._voice_out_var.get())
        except Exception as e:
            self.root.after(0, self._handle_exc, e)

    async def _t_gemini(self, prompt: str, imgs: List[str]) -> None:
        self.root.after(0, self._set_status, "calling gemini 3.1 flash-lite…")
        self.root.after(0, self._img_panel.clear)
        try:
            reply, hist, calls = await run_gemini(prompt, self._history["gemini"], registry, image_paths=imgs or None, root_win=self.root)
            self._history["gemini"] = self._trim(hist, "Gemini")
            self.root.after(0, self._show, "gem_lbl", "GEMINI 3.1 FLASH-LITE\n", reply, calls, self._voice_out_var.get())
        except Exception as e:
            self.root.after(0, self._handle_exc, e)

    async def _t_groq(self, prompt: str) -> None:
        self.root.after(0, self._set_status, "calling groq llama…")
        try:
            reply, hist, calls = await run_groq(prompt, self._history["groq"], registry, root_win=self.root)
            self._history["groq"] = self._trim(hist, "Groq")
            self.root.after(0, self._show, "groq_lbl", "GROQ LLAMA 3.1\n", reply, calls, self._voice_out_var.get())
        except Exception as e:
            self.root.after(0, self._handle_exc, e)

    # ─────────────────────────────────────────────────────────────────────────
    # LIFECYCLE
    # ─────────────────────────────────────────────────────────────────────────

    def _fade_in(self, a: float = 0.0) -> None:
        a = min(a+0.08, WIN_ALPHA); self.root.attributes("-alpha", a)
        if a < WIN_ALPHA: self.root.after(16, self._fade_in, a)

    def _close(self) -> None:
        _loop.call_soon_threadsafe(_loop.stop); self.root.destroy()

    def _minimize(self) -> None:
        self.root.overrideredirect(False); self.root.update_idletasks(); self.root.iconify()
        def _r(e): self.root.overrideredirect(True); self.root.unbind("<Map>")
        self.root.bind("<Map>", _r)

    def run(self) -> None:
        self.root.mainloop()


# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    for var, label in [("ANTHROPIC_API_KEY","Claude"),("GROQ_API_KEY","voice/Groq")]:
        if not os.getenv(var): print(f"⚠️  {var} not set — {label} will fail.")
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        print("⚠️  GEMINI_API_KEY not set — Gemini will fail if selected.")
    AgentUI().run()
