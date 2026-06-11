#!/usr/bin/env python3
"""
PC Hotkey Agent
===============
Three tools:
  1. run_command    - runs any shell command directly (no terminal needed)
  2. open_terminal  - opens a terminal window and GUARANTEES focus via win32
  3. keyboard       - hotkey / press / type

Setup:
    pip install fire pydantic-ai anthropic pyautogui pywin32
    set ANTHROPIC_API_KEY=sk-ant-...

Run:
    python pc_hotkey_agent.py
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import time
from dataclasses import dataclass

import fire

# ---------------------------------------------------------------------------
# Dependency checks
# ---------------------------------------------------------------------------
missing = []
for pkg, pip_name in [
    ("anthropic", "anthropic"),
    ("pydantic_ai", "pydantic-ai"),
    ("pyautogui", "pyautogui"),
]:
    try:
        __import__(pkg)
    except ImportError:
        missing.append(pip_name)

if missing:
    sys.exit(f"❌  Run:  pip install {' '.join(missing)}")

import pyautogui
from pydantic_ai import Agent, RunContext
from pydantic_ai.models.anthropic import AnthropicModel

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.05

# win32 is optional but massively improves focus reliability
try:
    import win32gui
    import win32con
    import win32process
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False
    print("⚠️  pywin32 not installed. Terminal focus may be less reliable.")
    print("   Install with:  pip install pywin32\n")


# ---------------------------------------------------------------------------
# Tool 1 — run_command
# Runs a shell command and returns its output. No terminal window needed.
# This is the preferred way for the AI to run commands silently.
# ---------------------------------------------------------------------------

def run_command(command: str, timeout: int = 30) -> str:
    """
    Run a shell command via PowerShell and return stdout + stderr.
    Use this whenever you just need command output — no visible terminal required.
    Returns the combined output string.
    """
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = ""
        if result.stdout.strip():
            output += result.stdout.strip()
        if result.stderr.strip():
            output += ("\n" if output else "") + "STDERR: " + result.stderr.strip()
        return output if output else "✅ Command completed (no output)"
    except subprocess.TimeoutExpired:
        return f"❌ Command timed out after {timeout}s"
    except Exception as e:
        return f"❌ Error: {e}"


# ---------------------------------------------------------------------------
# Tool 2 — open_terminal
# Opens a VISIBLE terminal and focuses it using every trick available.
# ---------------------------------------------------------------------------

def _focus_window_win32(title_fragment: str, retries: int = 10) -> bool:
    """Find a window by partial title and force-focus it."""
    for _ in range(retries):
        time.sleep(0.5)
        found = []

        def _enum(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title_fragment.lower() in title.lower():
                    found.append(hwnd)

        win32gui.EnumWindows(_enum, None)

        if found:
            hwnd = found[0]
            # Restore if minimized
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.1)
            # Force foreground
            win32gui.SetForegroundWindow(hwnd)
            time.sleep(0.2)
            # Click center of window to ensure keyboard focus
            rect = win32gui.GetWindowRect(hwnd)
            cx = (rect[0] + rect[2]) // 2
            cy = (rect[1] + rect[3]) // 2
            pyautogui.click(cx, cy)
            time.sleep(0.2)
            return True

    return False


def open_terminal() -> str:
    """
    Open a visible terminal window and guarantee keyboard focus.
    After this call succeeds, use keyboard(action='type', value='...') 
    followed by keyboard(action='press', value='enter') to run commands.
    """
    # Try terminals in order of preference
    terminals = [
        ("wt.exe",          "Windows PowerShell"),   # Windows Terminal
        ("pwsh.exe",        "pwsh"),                 # PowerShell 7
        ("powershell.exe",  "Windows PowerShell"),   # PowerShell 5
        ("cmd.exe",         "cmd"),                  # CMD
    ]

    launched = None
    title_hint = None

    for exe, title in terminals:
        try:
            subprocess.Popen([exe])
            launched = exe
            title_hint = title
            break
        except FileNotFoundError:
            continue

    if not launched:
        return "❌ No terminal found (tried wt.exe, pwsh.exe, powershell.exe, cmd.exe)"

    time.sleep(1.8)  # wait for window to render

    # Method 1: win32 focus (most reliable)
    if HAS_WIN32:
        focused = _focus_window_win32(title_hint)
        if focused:
            return f"✅ Opened {launched} and focused it. Ready — use keyboard to type commands."

    # Method 2: Alt+Tab fallback
    pyautogui.hotkey("alt", "tab")
    time.sleep(0.5)

    # Method 3: taskbar click via keyboard shortcut
    # Win+number doesn't work reliably so just try clicking the center-bottom area
    screen_w, screen_h = pyautogui.size()
    pyautogui.click(screen_w // 2, screen_h - 20)
    time.sleep(0.3)
    pyautogui.hotkey("alt", "tab")
    time.sleep(0.4)

    return (
        f"✅ Opened {launched}. Focus attempted via Alt+Tab. "
        f"If the terminal isn't focused, call open_terminal() again."
    )


# ---------------------------------------------------------------------------
# Tool 3 — keyboard
# ---------------------------------------------------------------------------

def keyboard(action: str, value: str) -> str:
    """
    Control the keyboard.

    action = "hotkey"  → press a combo.  value = "ctrl+c" / "win+r" / "ctrl+alt+t"
    action = "press"   → single key.     value = "enter" / "esc" / "tab" / "f5" / "up"
    action = "type"    → type text.      value = "ping google.com"

    Common keys: ctrl alt shift win enter esc tab backspace delete
                 home end pageup pagedown up down left right
                 f1-f12 space volumemute volumeup volumedown
    """
    action = action.lower().strip()

    try:
        time.sleep(0.1)

        if action == "hotkey":
            keys = [k.strip() for k in value.lower().split("+")]
            pyautogui.hotkey(*keys)
            return f"✅ hotkey: {value}"

        elif action == "press":
            pyautogui.press(value.lower().strip())
            return f"✅ pressed: {value}"

        elif action == "type":
            # pyautogui.typewrite only handles ASCII safely.
            # For anything complex, use clipboard to paste.
            safe_ascii = all(ord(c) < 128 for c in value)
            if safe_ascii:
                pyautogui.typewrite(value, interval=0.04)
            else:
                # Paste via clipboard for unicode / special chars
                _clipboard_type(value)
            return f"✅ typed: {value}"

        else:
            return f"❌ Unknown action '{action}'. Use: hotkey / press / type"

    except Exception as e:
        return f"❌ keyboard error: {e}"


def _clipboard_type(text: str):
    """Type text by putting it in clipboard and pasting."""
    subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"Set-Clipboard -Value {repr(text)}"],
        capture_output=True, timeout=5
    )
    time.sleep(0.1)
    pyautogui.hotkey("ctrl", "v")


# ---------------------------------------------------------------------------
# pydantic-ai Agent
# ---------------------------------------------------------------------------

@dataclass
class Deps:
    pass


model = AnthropicModel("claude-sonnet-4-6")

agent: Agent[Deps, str] = Agent(
    model,
    deps_type=Deps,
    system_prompt="""You are a Windows PC automation assistant with three tools:

1. run_command(command)
   → Runs any PowerShell/shell command SILENTLY and returns the output.
   → USE THIS FIRST when you just need to run something and see output.
   → Faster and more reliable than using the visible terminal.
   → Examples: run_command("ipconfig"), run_command("Get-Process"), run_command("dir C:\\")

2. open_terminal()
   → Opens a VISIBLE terminal window and focuses it for interactive use.
   → Use this when the user wants to SEE the terminal, or for interactive programs.
   → After calling this, use keyboard to type and press enter.

3. keyboard(action, value)
   → action="hotkey"  value="ctrl+c"        — key combinations
   → action="press"   value="enter"         — single keys  
   → action="type"    value="ping 8.8.8.8"  — type text
   → Use after open_terminal to interact with it.

STRATEGY:
- Need command output quietly? → run_command()
- User wants visible terminal? → open_terminal() then keyboard(type) then keyboard(press, enter)
- Any other hotkey/shortcut?  → keyboard(hotkey, ...)

Always confirm what happened and show relevant output.""",
)


@agent.tool_plain
def tool_run_command(command: str) -> str:
    """Run a shell/PowerShell command silently and return its output. Fastest way to execute commands."""
    return run_command(command)


@agent.tool_plain
def tool_open_terminal() -> str:
    """Open a visible terminal window and focus it. Call this before typing commands interactively."""
    return open_terminal()


@agent.tool_plain
def tool_keyboard(action: str, value: str) -> str:
    """
    Send keyboard input.
    action='hotkey' value='ctrl+c'       → key combination
    action='press'  value='enter'        → single key press
    action='type'   value='dir C:\\'    → type text string
    """
    return keyboard(action, value)


# ---------------------------------------------------------------------------
# Chatbot loop
# ---------------------------------------------------------------------------

BANNER = """
╔══════════════════════════════════════════════╗
║    🤖  PC Agent  •  Windows                  ║
║    powered by claude-sonnet-4-6              ║
╠══════════════════════════════════════════════╣
║  Speak naturally. Examples:                  ║
║  "what's my ip address"                      ║
║  "open a terminal and run ipconfig"          ║
║  "open notepad"                              ║
║  "take a screenshot"                         ║
║  exit → quit                                 ║
╚══════════════════════════════════════════════╝
"""


async def chat_loop():
    deps = Deps()
    history = []

    print(BANNER)

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("⚠️  Set your API key first:\n   set ANTHROPIC_API_KEY=sk-ant-...\n")

    while True:
        try:
            raw = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n👋 Goodbye!")
            break

        if not raw:
            continue
        if raw.lower() in ("exit", "quit", "q"):
            print("👋 Goodbye!")
            break

        if not os.getenv("ANTHROPIC_API_KEY"):
            print("Agent: ⚠️  No API key set.\n")
            continue

        try:
            print("Agent: ", end="", flush=True)
            result = await agent.run(raw, deps=deps, message_history=history)
            print(result.output)

            calls = []
            for msg in result.new_messages():
                if hasattr(msg, "parts"):
                    for part in msg.parts:
                        if hasattr(part, "tool_name"):
                            args = getattr(part, "args", {})
                            arg_str = (
                                ", ".join(f"{k}={repr(v)}" for k, v in args.items())
                                if isinstance(args, dict) else str(args)
                            )
                            calls.append(f"{part.tool_name}({arg_str})")
            if calls:
                print("  🔧", " → ".join(calls))
            print()

            history = result.all_messages()

        except Exception as e:
            print(f"\n❌ {e}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

class CLI:
    """PC Agent. Run with no args to start chatbot."""

    def chat(self):
        asyncio.run(chat_loop())

    def ask(self, prompt: str):
        """Single prompt: ask "what is my ip" """
        async def _run():
            result = await agent.run(prompt, deps=Deps())
            print(result.output)
        asyncio.run(_run())


def main():
    if len(sys.argv) == 1:
        asyncio.run(chat_loop())
    else:
        fire.Fire(CLI)


if __name__ == "__main__":
    main()