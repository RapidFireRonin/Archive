"""
widgets.py — Reusable themed tkinter widgets.

Classes:
    Dropdown      — Custom dark dropdown with per-model colour coding
    ImagePanel    — Attachment tray for Gemini vision
    RecordingBar  — Animated indicator while a workflow recording is active
"""
from __future__ import annotations
import tkinter as tk
from pathlib import Path
from typing import Callable, List, Optional

from config import (
    BG, BG_INPUT, BG_PANEL,
    CL_P, CL_DIM, CL_HOT,
    GM_P, GM_DIM, GM_HOT,
    GQ_P, GQ_DIM, GQ_HOT,
    WF_P, WF_DIM, WF_HOT,
    TEXT, TEXT_DIM, TEXT_ERR,
    BORDER,
    F_SMALL, F_TINY, F_BADGE,
)
from workflows import recorder as _wf_recorder


# ═══════════════════════════════════════════════════════════════════════════════
# §1  DROPDOWN
# ═══════════════════════════════════════════════════════════════════════════════

class Dropdown:
    """
    Floating dark dropdown with per-model accent colours.
    Not a tk.Frame subclass (avoids the Python 3.14 _options collision).
    """

    _ACCENT_MAP = {
        "Sonnet": (CL_HOT, CL_DIM),
        "Haiku":  (CL_HOT, CL_DIM),
        "Gemini": (GM_HOT, GM_DIM),
        "Groq":   (GQ_HOT, GQ_DIM),
    }

    def __init__(
        self,
        parent,
        variable:  tk.StringVar,
        options:   List[str],
        on_change: Optional[Callable] = None,
    ) -> None:
        self._var       = variable
        self._choices   = options
        self._on_change = on_change
        self._popup:    Optional[tk.Toplevel] = None

        self.widget = tk.Frame(parent, bg=BG_INPUT)
        self._btn   = tk.Label(
            self.widget, text=self._fmt(),
            bg=CL_DIM, fg=CL_HOT, font=F_SMALL,
            padx=12, pady=5, cursor="hand2", anchor="w",
        )
        self._btn.pack(fill=tk.X)
        self._btn.bind("<Button-1>", self._toggle)

    # ── helpers ───────────────────────────────────────────────────────────────
    def _fmt(self) -> str:
        return f"  {self._var.get()}  ▾"

    def _accent(self, opt: str):
        for key, pair in self._ACCENT_MAP.items():
            if key in opt:
                return pair
        return (CL_HOT, CL_DIM)

    # ── open / close ──────────────────────────────────────────────────────────
    def _toggle(self, _=None):
        (self._close if self._popup else self._open)()

    def _open(self):
        self._popup = tk.Toplevel(self.widget)
        self._popup.overrideredirect(True)
        self._popup.configure(bg=BORDER)
        self._popup.attributes("-topmost", True)

        x = self._btn.winfo_rootx()
        y = self._btn.winfo_rooty() + self._btn.winfo_height() + 2
        w = max(self._btn.winfo_width(), 260)
        h = len(self._choices) * 34
        self._popup.geometry(f"{w}x{h}+{x}+{y}")

        inner = tk.Frame(self._popup, bg=BG_INPUT)
        inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        for opt in self._choices:
            hot, dim = self._accent(opt)
            sel = (opt == self._var.get())
            row = tk.Label(
                inner, text=f"  {opt}",
                bg=dim if sel else BG_INPUT,
                fg=hot if sel else TEXT,
                font=F_SMALL, anchor="w", padx=8, pady=7, cursor="hand2",
            )
            row.pack(fill=tk.X)
            row.bind("<Button-1>",  lambda e, o=opt:       self._pick(o))
            row.bind("<Enter>",     lambda e, r=row, o=opt: r.configure(bg=self._accent(o)[1], fg=self._accent(o)[0]))
            row.bind("<Leave>",     lambda e, r=row, o=opt: r.configure(
                bg=self._accent(o)[1] if o == self._var.get() else BG_INPUT,
                fg=self._accent(o)[0] if o == self._var.get() else TEXT,
            ))

        self._popup.bind("<FocusOut>", lambda e: self._close())
        self._popup.focus_set()

    def _pick(self, opt: str) -> None:
        hot, dim = self._accent(opt)
        self._var.set(opt)
        self._btn.configure(text=self._fmt(), bg=dim, fg=hot)
        self._close()
        if self._on_change:
            self._on_change(opt)

    def _close(self) -> None:
        if self._popup:
            try:
                self._popup.destroy()
            except Exception:
                pass
            self._popup = None


# ═══════════════════════════════════════════════════════════════════════════════
# §2  IMAGE PANEL
# ═══════════════════════════════════════════════════════════════════════════════

class ImagePanel(tk.Frame):
    """Image attachment tray shown when Gemini is selected."""

    def __init__(self, parent, on_change: Optional[Callable] = None, **kw) -> None:
        super().__init__(parent, bg=BG_PANEL, **kw)
        self._paths:    List[str]          = []
        self._on_change: Optional[Callable] = on_change
        self._build()

    def _build(self) -> None:
        from tkinter import filedialog as _fd
        self._fd = _fd

        hdr = tk.Frame(self, bg=BG_PANEL, padx=10, pady=5)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="📎  IMAGES", bg=BG_PANEL, fg=GM_P, font=F_TINY).pack(side=tk.LEFT)
        clr = tk.Label(hdr, text="clear", bg=BG_PANEL, fg=TEXT_DIM, font=F_TINY, cursor="hand2")
        clr.pack(side=tk.RIGHT, padx=(0, 4))
        clr.bind("<Button-1>", lambda e: self.clear())
        clr.bind("<Enter>",    lambda e: clr.configure(fg=TEXT_ERR))
        clr.bind("<Leave>",    lambda e: clr.configure(fg=TEXT_DIM))

        body = tk.Frame(self, bg=BG_PANEL, padx=10)
        body.pack(fill=tk.X)

        brw = tk.Label(body, text="＋  Browse…", bg=GM_DIM, fg=GM_HOT,
                       font=F_SMALL, padx=10, pady=5, cursor="hand2")
        brw.pack(side=tk.LEFT, padx=(0, 8))
        brw.bind("<Button-1>", lambda e: self._browse())
        brw.bind("<Enter>",    lambda e: brw.configure(bg=GM_P,   fg=BG))
        brw.bind("<Leave>",    lambda e: brw.configure(bg=GM_DIM, fg=GM_HOT))

        self._chips = tk.Frame(body, bg=BG_PANEL)
        self._chips.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._refresh()

    def _browse(self) -> None:
        paths = self._fd.askopenfilenames(
            title="Select images",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.webp"), ("All", "*.*")],
        )
        for p in paths:
            if p not in self._paths:
                self._paths.append(p)
        self._refresh()
        if self._on_change:
            self._on_change(self._paths)

    def _refresh(self) -> None:
        for w in self._chips.winfo_children():
            w.destroy()
        if not self._paths:
            tk.Label(self._chips, text="No images attached.",
                     bg=BG_PANEL, fg=TEXT_DIM, font=F_TINY).pack(side=tk.LEFT, padx=4)
            return
        for i, path in enumerate(self._paths):
            name  = Path(path).name
            short = name if len(name) <= 16 else name[:13] + "…"
            chip  = tk.Frame(self._chips, bg=GM_DIM, padx=1, pady=1)
            chip.pack(side=tk.LEFT, padx=(0, 6), pady=2)
            tk.Label(chip, text=f"🖼 {short}", bg=GM_DIM, fg=GM_HOT,
                     font=F_TINY, padx=6, pady=3).pack()
            x_btn = tk.Label(chip, text="✕", bg=GM_DIM, fg=TEXT_DIM,
                             font=F_TINY, cursor="hand2", padx=6)
            x_btn.pack()
            x_btn.bind("<Button-1>", lambda e, idx=i: self._remove(idx))
            x_btn.bind("<Enter>",    lambda e, b=x_btn: b.configure(fg=TEXT_ERR))
            x_btn.bind("<Leave>",    lambda e, b=x_btn: b.configure(fg=TEXT_DIM))

    def _remove(self, i: int) -> None:
        if 0 <= i < len(self._paths):
            self._paths.pop(i)
        self._refresh()
        if self._on_change:
            self._on_change(self._paths)

    # ── public ────────────────────────────────────────────────────────────────
    def get_paths(self) -> List[str]:
        return list(self._paths)

    def clear(self) -> None:
        self._paths.clear()
        self._refresh()
        if self._on_change:
            self._on_change(self._paths)


# ═══════════════════════════════════════════════════════════════════════════════
# §3  RECORDING BAR
# ═══════════════════════════════════════════════════════════════════════════════

class RecordingBar(tk.Frame):
    """
    Pulsing indicator rendered inside the chat column when workflow_recorder is active.
    Polls _wf_recorder.is_active every 600ms and hides itself automatically.
    """

    def __init__(self, parent, **kw) -> None:
        super().__init__(parent, bg=WF_DIM, **kw)
        self._pulse = False

        self._dot   = tk.Label(self, bg=WF_DIM, fg=TEXT_ERR, font=F_BADGE, padx=8, pady=4)
        self._name  = tk.Label(self, bg=WF_DIM, fg=WF_HOT,   font=F_TINY,  pady=4)
        self._steps = tk.Label(self, bg=WF_DIM, fg=WF_P,     font=F_BADGE, padx=4)
        self._abort = tk.Label(
            self, text="⛔ abort", bg=WF_DIM, fg=TEXT_ERR,
            font=F_TINY, padx=8, cursor="hand2",
        )

        for w in (self._dot, self._name, self._steps):
            w.pack(side=tk.LEFT)
        self._abort.pack(side=tk.RIGHT, padx=4)

        self._abort.bind("<Button-1>", lambda e: self._do_abort())
        self._abort.bind("<Enter>",    lambda e: self._abort.configure(bg=TEXT_ERR, fg=BG))
        self._abort.bind("<Leave>",    lambda e: self._abort.configure(bg=WF_DIM,   fg=TEXT_ERR))

        self._tick()

    def _do_abort(self) -> None:
        from workflows import workflow_abort
        workflow_abort()

    def _tick(self) -> None:
        if _wf_recorder.is_active:
            self._pulse = not self._pulse
            self._dot.configure(text="● REC" if self._pulse else "○ REC")
            self._name.configure(text=f"  '{_wf_recorder.name}'")
            self._steps.configure(text=f"  {_wf_recorder.step_count} steps")
            self.pack(fill=tk.X, side=tk.BOTTOM)
        else:
            self.pack_forget()
        self.after(600, self._tick)
