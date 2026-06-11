#!/usr/bin/env python3
"""
hotkey_launcher.py
==================
Registers Shift+F9 as a global hotkey that toggles the PC Agent UI.
Run this once at Windows startup (add to Task Scheduler or Startup folder).

    python hotkey_launcher.py

Requirements:
    pip install keyboard

The UI process (agent_ui.py) must be in the same folder as this file.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

try:
    import keyboard
except ImportError:
    sys.exit("❌  Run:  pip install keyboard")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

THIS_DIR   = Path(__file__).parent
PYTHON_EXE = sys.executable          # same interpreter that's running this
UI_SCRIPT  = THIS_DIR / "agent_ui.py"

if not UI_SCRIPT.exists():
    sys.exit(f"❌  agent_ui.py not found at {UI_SCRIPT}")

# ---------------------------------------------------------------------------
# Process tracker
# ---------------------------------------------------------------------------

_ui_proc: subprocess.Popen | None = None


def _is_running() -> bool:
    global _ui_proc
    if _ui_proc is None:
        return False
    poll = _ui_proc.poll()
    if poll is not None:
        _ui_proc = None
        return False
    return True


def _toggle():
    global _ui_proc
    if _is_running():
        # Kill existing window (acts as toggle-off)
        _ui_proc.terminate()
        _ui_proc = None
        print("  UI closed")
    else:
        # Launch fresh UI window
        _ui_proc = subprocess.Popen(
            [PYTHON_EXE, str(UI_SCRIPT)],
            creationflags=subprocess.CREATE_NO_WINDOW
            if sys.platform == "win32" else 0,
        )
        print("  UI opened")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

HOTKEY = "shift+f9"

def main():
    print(f"""
  ┌─────────────────────────────────────────────┐
  │  PC Agent Hotkey Launcher                   │
  │  Hotkey : {HOTKEY:<35}│
  │  UI     : {str(UI_SCRIPT):<35}│
  │  Press Ctrl+C to stop                       │
  └─────────────────────────────────────────────┘
""")

    keyboard.add_hotkey(HOTKEY, _toggle, suppress=True)
    print(f"  ✅ Listening for {HOTKEY} ...")

    try:
        keyboard.wait()          # blocks forever
    except KeyboardInterrupt:
        print("\n  Stopped.")
        if _is_running():
            _ui_proc.terminate()


if __name__ == "__main__":
    main()
