# tools.py

import os
import sys
import platform
import subprocess
import json
import time
import datetime
import shlex
from pynput.mouse import Controller as MouseController, Button
from pynput.keyboard import Controller as KeyboardController, Key
if platform.system() == "Windows":
    import win32gui

# --- Global State and Controllers ---
_current_working_directory = os.getcwd()
_mouse = MouseController()
_keyboard = KeyboardController()

# ==============================================================================
# UNCHANGED TOOLS
# ==============================================================================
# The code for the first several tools remains identical.
def get_current_datetime() -> str:
    """Returns the current date and time in a structured JSON format."""
    try:
        now = datetime.datetime.now()
        formatted_datetime = now.strftime("%Y-%m-%d %H:%M:%S")
        return json.dumps({ "status": "success", "data": { "full_datetime": formatted_datetime, "year": now.year, "month": now.month, "day": now.day, "hour": now.hour, "minute": now.minute } })
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)})

def run_browser_agent_task(task_description: str) -> str:
    """Launches an autonomous web browsing agent for complex tasks."""
    agent_script_code = f"""
import asyncio, os
from dotenv import load_dotenv
load_dotenv()
if not os.getenv("OPENAI_API_KEY"): print("FATAL ERROR: OPENAI_API_KEY is not set.")
else:
    from browser_use import Agent
    from browser_use.llm import ChatOpenAI
    async def main():
        agent = Agent(task="{task_description}", llm=ChatOpenAI(model="gpt-4o", temperature=0.0))
        await agent.run()
    if __name__ == "__main__": asyncio.run(main())
"""
    script_path = "_temp_browser_agent.py"
    try:
        with open(script_path, "w", encoding="utf-8") as f: f.write(agent_script_code)
        result = subprocess.run([sys.executable, script_path], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0: return json.dumps({"status": "error", "error": result.stderr or "Agent failed."})
        return json.dumps({"status": "success", "data": result.stdout})
    except Exception as e:
        return json.dumps({"status": "error", "error": f"Error launching agent: {e}"})
    finally:
        if os.path.exists(script_path): os.remove(script_path)

def get_current_system_state() -> str:
    """Checks active window title and directory contents."""
    state = {"active_window_title": None, "directory_contents": None, "current_working_directory": _current_working_directory}
    try:
        if platform.system() == "Windows":
            hwnd = win32gui.GetForegroundWindow()
            state["active_window_title"] = win32gui.GetWindowText(hwnd)
        state["directory_contents"] = os.listdir(_current_working_directory)
        return json.dumps({"status": "success", "data": state})
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e), "data": state})

def execute_system_command(command: str) -> str:
    """Executes one command in a stateful shell."""
    global _current_working_directory
    if not command: return json.dumps({"status": "error", "error": "Command cannot be empty.", "cwd": _current_working_directory})
    try: args = shlex.split(command)
    except ValueError as e: return json.dumps({"status": "error", "error": f"Invalid command syntax: {e}", "cwd": _current_working_directory})
    if args[0] == 'cd':
        if len(args) > 1:
            try:
                target_dir = os.path.expandvars(args[1])
                new_path = os.path.abspath(os.path.join(_current_working_directory, target_dir))
                if os.path.isdir(new_path):
                    _current_working_directory = new_path
                    return json.dumps({"status": "success", "output": f"Changed directory to: {_current_working_directory}", "cwd": _current_working_directory})
                else: return json.dumps({"status": "error", "error": f"Directory not found: {new_path}", "cwd": _current_working_directory})
            except Exception as e: return json.dumps({"status": "error", "error": str(e), "cwd": _current_working_directory})
        else: return json.dumps({"status": "success", "output": f"Current directory is: {_current_working_directory}", "cwd": _current_working_directory})
    try:
        result = subprocess.run(command, shell=True, cwd=_current_working_directory, capture_output=True, text=True, encoding='utf-8', errors='replace')
        return json.dumps({"status": "success", "output": result.stdout, "error": result.stderr, "cwd": _current_working_directory})
    except Exception as e:
        return json.dumps({"status": "error", "error": f"Failed to execute command: {str(e)}", "cwd": _current_working_directory})

def type_text(text: str) -> str:
    """Types the given text."""
    try: time.sleep(1.0); _keyboard.type(text); return json.dumps({"status": "success"})
    except Exception as e: return json.dumps({"status": "error", "error": str(e)})

def press_key(key_name: str) -> str:
    """Presses a special key like 'enter', 'esc', 'tab'."""
    try: key = getattr(Key, key_name.lower()); _keyboard.press(key); _keyboard.release(key); return json.dumps({"status": "success"})
    except Exception as e: return json.dumps({"status": "error", "error": f"Invalid key: '{key_name}'"})

def click_mouse() -> str:
    """Performs a left mouse click."""
    try: _mouse.click(Button.left, 1); return json.dumps({"status": "success"})
    except Exception as e: return json.dumps({"status": "error", "error": str(e)})


# ==============================================================================
# CORRECTED PLOTTING TOOLS
# ==============================================================================

def display_plot(filepath: str) -> str:
    """
    Displays a saved plot image in a new, non-blocking window.
    This launches a separate, isolated process to show the plot, which is safe and will not
    freeze the main application. The plot file is automatically deleted after the window is closed.

    Args:
        filepath (str): The path to the plot image file (e.g., 'my_plot.png').

    Returns:
        str: A JSON string indicating if the plot viewer was launched.
    """
    full_filepath = os.path.abspath(os.path.join(_current_working_directory, filepath))
    if not os.path.exists(full_filepath):
        return json.dumps({"status": "error", "error": f"Plot file not found at: {full_filepath}"})

    # This code will be executed in a completely separate Python process.
    # It's safe to use blocking plt.show() here.
    viewer_code = f"""
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import os
import sys

# The filepath is passed in from the parent process
filepath = r'{full_filepath}'

try:
    if os.path.exists(filepath):
        img = mpimg.imread(filepath)
        fig, ax = plt.subplots()
        ax.imshow(img)
        ax.axis('off')
        # This blocks the new process, but not our main application.
        plt.show()
finally:
    # This code runs after the user closes the plot window.
    if os.path.exists(filepath):
        try:
            os.remove(filepath)
        except Exception:
            # Ignore cleanup errors if the file is locked, etc.
            pass
"""
    try:
        # Popen starts a new process and immediately returns, not blocking.
        # We pass the code directly to the Python interpreter using the -c flag.
        subprocess.Popen([sys.executable, "-c", viewer_code])
        return json.dumps({"status": "success", "data": f"Plot viewer launched for {filepath}."})
    except Exception as e:
        return json.dumps({"status": "error", "error": f"Failed to launch plot viewer: {e}"})


def install_and_run_script(dependencies: str, script_code: str) -> str:
    """
    Installs dependencies and runs a Python script.
    CRITICAL: For plotting, the script MUST save the plot to a file (e.g., `plt.savefig('plot.png')`)
    and then print the filename. The AI must then use the `display_plot` tool to show it.
    DO NOT use `plt.show()` inside this tool.

    Args:
        dependencies (str): Space-separated package names (e.g., "matplotlib numpy").
        script_code (str): The Python code to execute.

    Returns:
        str: A JSON object with the output of the script.
    """
    # This implementation is unchanged and works perfectly with the new display_plot tool.
    runner_script = f"""
import sys, subprocess, os
PIP_COMMAND = [sys.executable, "-m", "pip", "install"]
dependencies = {dependencies.split()!r}
if dependencies:
    print("--- Installing dependencies... ---")
    proc = subprocess.run(PIP_COMMAND + dependencies, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(proc.stdout)
    print(proc.stderr, file=sys.stderr)
    if proc.returncode != 0:
        print("--- Dependency installation failed. ---", file=sys.stderr)
        sys.exit(1)
else:
    print("--- No dependencies to install. ---")
print("\\n--- Executing script... ---")
user_script_code = {script_code!r}
try:
    os.chdir({_current_working_directory!r})
    exec(user_script_code, {{'__name__': '__main__'}})
    print("\\n--- Script execution finished successfully. ---")
except Exception as e:
    import traceback
    print(f"--- An error occurred during script execution: {{e}} ---", file=sys.stderr)
    traceback.print_exc(file=sys.stderr)
    sys.exit(1)
"""
    script_path = "_temp_runner_script.py"
    try:
        with open(script_path, "w", encoding="utf-8") as f: f.write(runner_script)
        process = subprocess.run([sys.executable, script_path], capture_output=True, text=True, encoding='utf-8', errors='replace')
        status = "success" if process.returncode == 0 else "error"
        return json.dumps({
            "status": status,
            "data": { "combined_output": process.stdout, "error_output": process.stderr, "exit_code": process.returncode }
        })
    except Exception as e:
        return json.dumps({"status": "error", "error": f"Failed to launch script runner: {str(e)}"})
    finally:
        if os.path.exists(script_path): os.remove(script_path)