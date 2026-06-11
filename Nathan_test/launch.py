import subprocess, sys, os
from pathlib import Path

DIR = Path(__file__).parent

# Main agent — own console as before
subprocess.Popen(
    [sys.executable, str(DIR / "agent_ui_w_voice_models.py")],
    creationflags=subprocess.CREATE_NEW_CONSOLE,
    cwd=str(DIR),
)

# Companion — log stdout/stderr to a file so crashes are visible
log = open(DIR / "companion_launch.log", "w")
subprocess.Popen(
    [sys.executable, "-u", str(DIR / "agent_companion.py")],
    stdout=log,
    stderr=log,
    cwd=str(DIR),
)

print("Both launched. Check companion_launch.log if companion didn't appear.")