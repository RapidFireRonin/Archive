#!/usr/bin/env python3
"""
PC Hotkey Agent
===============
Tools:
  1. install_library  - uv pip install into a permanent venv, blocks until done
  2. run_python       - run python code inside that same venv
  3. run_command      - run any PowerShell / shell command, returns output
  4. keyboard         - hotkey / press / type

The venv lives at  %USERPROFILE%\\.agent_venv  and persists between sessions.
uv is used for all package management — fast, reliable, no ensurepip issues.

Setup:
    pip install fire pydantic-ai anthropic pyautogui
    set ANTHROPIC_API_KEY=sk-ant-...

    uv is auto-installed if not found.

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
from pathlib import Path

import fire

# ---------------------------------------------------------------------------
# Dependency checks
# ---------------------------------------------------------------------------
for pkg, pip_name in [
    ("anthropic",   "anthropic"),
    ("pydantic_ai", "pydantic-ai"),
    ("pyautogui",   "pyautogui"),
]:
    try:
        __import__(pkg)
    except ImportError:
        sys.exit(f"❌  Run:  pip install {pip_name}")

import pyautogui
from pydantic_ai import Agent, RunContext
from pydantic_ai.models.anthropic import AnthropicModel

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.05


# ---------------------------------------------------------------------------
# uv — locate or install
# ---------------------------------------------------------------------------

def _find_uv() -> str | None:
    """Return the path to the uv executable, or None if not found."""
    import shutil
    # Check PATH first
    found = shutil.which("uv")
    if found:
        return found
    # Check the default uv install location on Windows
    local_uv = Path.home() / ".local" / "bin" / "uv.exe"
    if local_uv.exists():
        return str(local_uv)
    cargo_uv = Path.home() / ".cargo" / "bin" / "uv.exe"
    if cargo_uv.exists():
        return str(cargo_uv)
    return None


def _install_uv() -> str:
    """Install uv via the official PowerShell installer and return its path."""
    print("  📦 uv not found — installing uv ...")
    result = subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            "irm https://astral.sh/uv/install.ps1 | iex",
        ],
        capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        sys.exit(f"❌ Failed to install uv:\n{result.stderr}")

    # Refresh PATH search after install
    uv = _find_uv()
    if not uv:
        sys.exit("❌ uv installed but still not found on PATH. Restart your terminal and try again.")
    print(f"  ✅ uv installed at {uv}\n")
    return uv


# Resolve uv once at startup
UV = _find_uv() or _install_uv()


def _uv(*args: str, timeout: int = 120) -> subprocess.CompletedProcess:
    """Run a uv command and return the CompletedProcess."""
    return subprocess.run(
        [UV, *args],
        capture_output=True, text=True, timeout=timeout,
    )


# ---------------------------------------------------------------------------
# Permanent virtual environment
# ---------------------------------------------------------------------------

VENV_DIR    = Path.home() / ".agent_venv"
VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe"


def _ensure_venv():
    """Create the permanent venv with uv if it doesn't exist yet."""
    if VENV_PYTHON.exists():
        return

    print(f"  📦 Creating permanent venv at {VENV_DIR} ...")
    result = _uv("venv", str(VENV_DIR))
    if result.returncode != 0:
        sys.exit(f"❌ uv venv failed:\n{result.stderr}")
    print(f"  ✅ Venv ready at {VENV_DIR}\n")


_ensure_venv()


# ---------------------------------------------------------------------------
# Tool 1 — install_library
# ---------------------------------------------------------------------------

def install_library(library: str) -> str:
    """
    Install one or more packages into the permanent venv using uv.
    Blocks until fully installed, then confirms with version info.

    Examples:
        install_library("requests")
        install_library("numpy pandas matplotlib")
        install_library("opencv-python==4.9.0.80")
    """
    packages = library.strip().split()
    if not packages:
        return "❌ No package name provided."

    results = []
    for pkg in packages:
        try:
            proc = _uv("pip", "install", pkg, "--python", str(VENV_PYTHON), timeout=180)
            if proc.returncode == 0:
                # Confirm with version
                pkg_name = pkg.split("==")[0].split(">=")[0].split("<=")[0].split("[")[0]
                check = _uv("pip", "show", pkg_name, "--python", str(VENV_PYTHON), timeout=15)
                version_line = next(
                    (l for l in check.stdout.splitlines() if l.startswith("Version:")),
                    "Version: unknown",
                )
                results.append(f"✅ {pkg}  ({version_line.strip()})")
            else:
                last_err = (proc.stderr.strip().splitlines() or ["unknown error"])[-1]
                results.append(f"❌ {pkg}  →  {last_err}")
        except subprocess.TimeoutExpired:
            results.append(f"❌ {pkg}  →  timed out after 180s")
        except Exception as e:
            results.append(f"❌ {pkg}  →  {e}")

    return f"Venv: {VENV_DIR}\n" + "\n".join(results)


# ---------------------------------------------------------------------------
# Tool 2 — run_python
# ---------------------------------------------------------------------------

def run_python(code: str, timeout: int = 30) -> str:
    """
    Execute Python code inside the permanent venv via uv run.
    All previously installed libraries are available.
    Returns stdout + stderr combined.
    """
    import tempfile

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(code)
        tmp_path = f.name

    try:
        proc = subprocess.run(
            [UV, "run", "--python", str(VENV_PYTHON), tmp_path],
            capture_output=True, text=True, timeout=timeout,
        )
        output = ""
        if proc.stdout.strip():
            output += proc.stdout.strip()
        if proc.stderr.strip():
            output += ("\n" if output else "") + proc.stderr.strip()
        return output if output else "✅ Ran successfully (no output)"
    except subprocess.TimeoutExpired:
        return f"❌ Timed out after {timeout}s"
    except Exception as e:
        return f"❌ Error: {e}"
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Tool 3 — run_command
# ---------------------------------------------------------------------------

def run_command(command: str, timeout: int = 30) -> str:
    """
    Run a PowerShell command and return its output.
    Use for file ops, system info, launching apps — anything non-Python.
    """
    try:
        # After
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace",
        )
        output = ""
        if proc.stdout.strip():
            output += proc.stdout.strip()
        if proc.stderr.strip():
            output += ("\n" if output else "") + "STDERR: " + proc.stderr.strip()
        return output if output else "✅ Completed (no output)"
    except subprocess.TimeoutExpired:
        return f"❌ Timed out after {timeout}s"
    except Exception as e:
        return f"❌ Error: {e}"


# ---------------------------------------------------------------------------
# Tool 4 — keyboard
# ---------------------------------------------------------------------------

def keyboard(action: str, value: str) -> str:
    """
    Send keyboard input to the focused window.

    action = "hotkey"  →  key combo     value = "ctrl+c" / "win+r" / "alt+f4"
    action = "press"   →  single key    value = "enter" / "esc" / "f5" / "tab"
    action = "type"    →  type text     value = "hello world"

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
            if all(ord(c) < 128 for c in value):
                pyautogui.typewrite(value, interval=0.04)
            else:
                subprocess.run(
                    ["powershell", "-NoProfile", "-Command",
                     f"Set-Clipboard -Value {repr(value)}"],
                    capture_output=True, timeout=5,
                )
                time.sleep(0.1)
                pyautogui.hotkey("ctrl", "v")
            return f"✅ typed: {value}"
        else:
            return f"❌ Unknown action '{action}'. Use: hotkey / press / type"
    except Exception as e:
        return f"❌ keyboard error: {e}"


# ---------------------------------------------------------------------------
# pydantic-ai Agent
# ---------------------------------------------------------------------------

@dataclass
class Deps:
    pass


model = AnthropicModel("claude-haiku-4-5-20251001")

agent: Agent[Deps, str] = Agent(
    model,
    deps_type=Deps,
    system_prompt=f"""You are a Windows PC automation assistant.

PERMANENT VENV: {VENV_DIR}
Package manager: uv (fast, reliable)
Packages installed here persist forever between sessions.

Your four tools:

1. install_library(library)
   → uv pip install into the permanent venv. Blocks until fully installed, confirms version.
   → ALWAYS call this before run_python if a library might not be installed yet.
   → If run_python raises ImportError, call install_library then retry.
   → Examples: install_library("requests")  /  install_library("numpy pandas")

2. run_python(code)
   → Run Python code in the permanent venv via uv run. All installed libraries available.
   → Returns stdout + stderr. Use for any logic, computation, or scripting.

3. run_command(command)
   → Run any PowerShell command. Returns output.
   → Use for system tasks, file ops, launching apps.

4. keyboard(action, value)
   → action='hotkey'  value='ctrl+c'    — key combinations
   → action='press'   value='enter'     — single key press
   → action='type'    value='hello'     — type text into focused window

Be concise. Show relevant output. Confirm what you did.""",
)


@agent.tool_plain
def tool_install_library(library: str) -> str:
    """Install pip package(s) into the permanent venv using uv. Blocks until done."""
    return install_library(library)


@agent.tool_plain
def tool_run_python(code: str) -> str:
    """Run Python code inside the permanent venv. All installed libraries are available."""
    return run_python(code)


@agent.tool_plain
def tool_run_command(command: str) -> str:
    """Run a PowerShell/shell command and return its output."""
    return run_command(command)


@agent.tool_plain
def tool_keyboard(action: str, value: str) -> str:
    """Send keyboard input: action=hotkey/press/type, value=the keys or text."""
    return keyboard(action, value)


# ---------------------------------------------------------------------------
# Chatbot loop
# ---------------------------------------------------------------------------

BANNER = f"""
╔══════════════════════════════════════════════════════╗
║   🤖  PC Agent  •  Windows                           ║
║   powered by claude- Haiku •  uv                ║
╠══════════════════════════════════════════════════════╣
║   Venv : {str(VENV_DIR):<44}║
║   uv   : {str(UV):<44}║
╚══════════════════════════════════════════════════════╝
"""


async def chat_loop():
    deps = Deps()
    history = []

    print(BANNER)

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("⚠️  Set your API key:  set ANTHROPIC_API_KEY=sk-ant-...\n")

    # Show package count
    check = _uv("pip", "list", "--python", str(VENV_PYTHON))
    if check.returncode == 0:
        count = max(0, len(check.stdout.strip().splitlines()) - 2)
        print(f"  📦 {count} package(s) in permanent venv\n")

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

        if raw.lower() in ("packages", "list packages", "installed"):
            r = _uv("pip", "list", "--python", str(VENV_PYTHON))
            print(r.stdout if r.returncode == 0 else "Could not list packages.\n")
            continue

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
    """PC Agent. Run with no args to start the chatbot."""

    def chat(self):
        """Start the interactive chatbot."""
        asyncio.run(chat_loop())

    def ask(self, prompt: str):
        """Single prompt then exit.  ask "install requests and fetch example.com" """
        async def _run():
            result = await agent.run(prompt, deps=Deps())
            print(result.output)
        asyncio.run(_run())

    def packages(self):
        """List all packages installed in the permanent venv."""
        r = _uv("pip", "list", "--python", str(VENV_PYTHON))
        print(r.stdout if r.returncode == 0 else f"Error: {r.stderr}")

    def venv_path(self):
        """Print the venv path."""
        print(VENV_DIR)

    def uv_path(self):
        """Print the uv executable path."""
        print(UV)

    def reset_venv(self):
        """Delete and recreate the venv from scratch."""
        import shutil
        if VENV_DIR.exists():
            print(f"Removing {VENV_DIR} ...")
            shutil.rmtree(VENV_DIR)
        _ensure_venv()
        print("✅ Venv reset.")


def main():
    if len(sys.argv) == 1:
        asyncio.run(chat_loop())
    else:
        fire.Fire(CLI)


if __name__ == "__main__":
    main()