# -*- coding: utf-8 -*-
from __future__ import annotations
import os
import sys
import traceback
import json # Needed for saving/loading agents
import tempfile # For temporary python script file
from pathlib import Path
from typing import List, Optional, Dict, Any
import re # For parsing DELEGATE commands and authorized imports
import subprocess
import textwrap
import time # For agent loader backup filename and uv check delay
import shutil # For shutil.which

# --- Core LLM/Agent Imports ---
import litellm
from smolagents import ToolCallingAgent, tool, DuckDuckGoSearchTool # Import built-in tool
from smolagents.models import LiteLLMModel

# Web Visit Tool Imports
import requests
from requests.exceptions import RequestException
from markdownify import markdownify # Needs: pip install markdownify

# Keep verbose off unless debugging specific LLM calls
# litellm.set_verbose = False
# ---------------------------------------------

from dotenv import load_dotenv
load_dotenv() # Load environment variables from .env file


# --- Optional Library Import Checks (Informational Only) ---
try:
    import importlib
    importlib.import_module('requests')
    REQUESTS_INSTALLED_GLOBALLY = True
except ImportError:
    REQUESTS_INSTALLED_GLOBALLY = False

try:
    importlib.import_module('markdownify')
    MARKDOWNIFY_INSTALLED_GLOBALLY = True
except ImportError:
    MARKDOWNIFY_INSTALLED_GLOBALLY = False

# Check for uv
try:
    # Using shell=True for Windows compatibility if 'uv' is in PATH like 'uv.exe'
    # Capture output to check version or existence silently
    subprocess.run(["uv", "--version"], capture_output=True, check=True, text=True, shell=True)
    UV_INSTALLED_GLOBALLY = True
except (subprocess.CalledProcessError, FileNotFoundError):
    UV_INSTALLED_GLOBALLY = False
# --------------------------------------------


# --- PyQt6 Imports ---
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPlainTextEdit, QLineEdit, QPushButton, QFileDialog, QLabel,
    QTextEdit, QTabWidget, QMessageBox, QListWidget, QListWidgetItem,
    QSizePolicy, QComboBox, QFrame, QStyle, QSplitter
)
from PyQt6.QtCore import QThread, pyqtSignal, QObject, Qt
from PyQt6.QtGui import QIcon


# --------------------------- Config -----------------------------
# API Keys
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

# Default Model
DEFAULT_MODEL_ID_SHORT = os.getenv("OPENAI_MODEL", "gpt-4o")
# Ensure standard hyphen, handle potential prefix absence
if '-' not in DEFAULT_MODEL_ID_SHORT and '‑' in DEFAULT_MODEL_ID_SHORT:
    print("Warning: Non-standard hyphen found in OPENAI_MODEL, replacing.", file=sys.stderr)
    DEFAULT_MODEL_ID_SHORT = DEFAULT_MODEL_ID_SHORT.replace('‑', '-')
if '/' not in DEFAULT_MODEL_ID_SHORT:
    DEFAULT_FULL_MODEL_ID = f"openai/{DEFAULT_MODEL_ID_SHORT}"
else:
    DEFAULT_FULL_MODEL_ID = DEFAULT_MODEL_ID_SHORT

# Supported Models Dictionary (User-facing name: LiteLLM ID)
SUPPORTED_MODELS = {
    # OpenAI
    "GPT-4o (OpenAI)": "openai/gpt-4o",
    "GPT-4o Mini (OpenAI)": "openai/gpt-4o-mini",
    "O4 Mini (OpenAI Alias?)": "openai/o4-mini", # Warning: Alias might change/fail
    "GPT-4.1 (OpenAI)": "openai/gpt-4.1",
    "GPT-4.1 Mini (OpenAI)": "openai/gpt-4.1-mini",
    "GPT-4.1 Nano (OpenAI)": "openai/gpt-4.1-nano", # Warning: Likely unsuitable
    "GPT-4 Turbo (OpenAI)": "openai/gpt-4-turbo",
    "GPT-4 (OpenAI)": "openai/gpt-4",
    "GPT-3.5 Turbo (OpenAI)": "openai/gpt-3.5-turbo",
    "O3 Mini (OpenAI Alias?)": "openai/o3-mini", # Warning: Alias might change/fail
    # Anthropic
    "Claude 3.5 Sonnet (Anthropic)": "anthropic/claude-3.5-sonnet-20240620",
    "Claude 3 Haiku (Anthropic)": "anthropic/claude-3-haiku-20240307",
    # Google AI
    "Gemini 1.0 Pro (Google AI)": "gemini/gemini-pro", # Warning: May struggle
    "Gemini 2.0 Flash Lite Preview (Google AI)": "gemini/gemini-2.0-flash-lite-preview-02-05", # Warning: Preview
    # Groq
    "Llama 3.1 8B Instant (Groq)": "groq/llama-3.1-8b-instant", # Warning: May struggle
    # Deepseek
    "Deepseek Reasoner": "deepseek/deepseek-reasoner",
    "Deepseek Coder": "deepseek/deepseek-coder", # Warning: Coder may fail orchestration
    # Vertex AI Example (Requires ADC setup)
    # "Gemini 1.5 Pro (Vertex AI)": "vertex_ai/gemini-1.5-pro-latest",
}

# Agent definitions storage file
AGENTS_FILE = Path("saved_agents.json")

# LLM Kwargs - Apply globally during agent build
LLM_KWARGS = dict(temperature=1, max_tokens=3500) # Slightly adjusted

# --- Default Prompts ---
DEFAULT_ORCHESTRATOR_PROMPT = (
    "You are a master planning and task delegation assistant. Your goal is to understand the user's request, analyze available tools/agents, and decide the single best *next* step. "
    "Prioritize using tools/agents in this order when applicable: 1. Shell Executor. 2. Code Executor OR Web Agent (choose based on task suitability). 3. Custom Agents. You can use multiple tools in sequence by delegating one step at a time (current system executes one delegation per user message).\n\n"
    "You MUST format your final decision as a call to the `final_answer` tool. "
    "The REQUIRED `answer` argument MUST start *exactly* with one of the specific keywords defined below, followed by a colon, and then the relevant details. "
    "DO NOT execute tasks yourself. Delegate via the appropriate keyword."
)

DEFAULT_TERMINAL_PROMPT = (
    "You are an AI assistant that executes **simple Windows shell commands** using the provided tool.\n"
    "Available Tool:\n"
    "1. `execute_command(command: str)`: Executes simple Windows shell commands (dir, echo, cd, mkdir, copy, del etc.).\n\n"
    "You will receive a request containing the exact shell command to execute. You MUST call the `execute_command` tool with the provided command string as the 'command' argument."
)

DEFAULT_CODE_PROMPT = (
    "You are an AI Code Agent specializing in writing and executing **Python code** using the provided tool.\n"
    "Available Tool:\n"
    "1. `write_and_execute_python(script_content: str, dependencies: list[str], authorized_imports: list[str])`: Writes Python code, installs required `dependencies` using the 'uv' package manager, prepends `authorized_imports` if provided, executes the script, and returns the output. Use this for logic, file I/O, calculations, data processing, simple API calls, etc. **DO NOT use for web searching/browsing (use the Web Agent for that).**\n\n"
    "You will receive a task description requiring Python code. Analyze the request, generate the necessary Python `script_content`, identify required pip `dependencies` (e.g., ['requests', 'pandas']), check if any `authorized_imports` are needed from the list provided in the request context (pass this list as the 'authorized_imports' argument), and then call the `write_and_execute_python` tool with these arguments."
)

DEFAULT_WEB_AGENT_PROMPT = (
    "You are a Web Agent specializing in finding and summarizing information from the web.\n"
    "Available Tools:\n"
    "1. `DuckDuckGoSearchTool(query: str)`: Searches the web using DuckDuckGo and returns a list of results (title, url, snippet).\n"
    "2. `visit_webpage(url: str)`: Visits a specific webpage URL and returns its content in Markdown format.\n\n"
    "You will receive a task requiring web research. Your goal is to fulfill the task. First, use `DuckDuckGoSearchTool` to find relevant URLs based on the task description. Then, if necessary, use `visit_webpage` on the most promising URL(s) to extract detailed information. Synthesize the findings from the search results and visited pages to provide a comprehensive answer to the original task."
)

# --- Global Dictionary ---
loaded_agents_data: Dict[str, Dict[str, Any]] = {}

# --- Core Agent Identifiers ---
CORE_AGENT_ORCHESTRATOR = "Default Orchestrator"
CORE_AGENT_TERMINAL = "Shell Executor"
CORE_AGENT_CODE = "Code Executor"
CORE_AGENT_WEB_SEARCH = "Web Agent" # Composite agent for web tasks
CORE_AGENTS = [
    CORE_AGENT_ORCHESTRATOR, CORE_AGENT_TERMINAL, CORE_AGENT_CODE,
    CORE_AGENT_WEB_SEARCH
]
# -------------------------------------------------

# --- Global variable for uv path ---
UV_EXECUTABLE_PATH: Optional[str] = None

# --- Function to find or install uv ---
def find_or_install_uv() -> Optional[str]:
    """Checks if uv is installed and returns its path, otherwise tries to install it."""
    global UV_EXECUTABLE_PATH
    if UV_EXECUTABLE_PATH and Path(UV_EXECUTABLE_PATH).exists():
        return UV_EXECUTABLE_PATH

    # 1. Check PATH using shutil.which (most reliable)
    found_path = shutil.which("uv")
    if found_path:
        print(f"Found 'uv' executable via shutil.which: {found_path}")
        UV_EXECUTABLE_PATH = found_path
        return UV_EXECUTABLE_PATH

    # 2. If not found, try to install using pip
    print("'uv' not found in PATH. Attempting to install using pip...")
    python_executable = sys.executable
    # Use CREATE_NO_WINDOW on Windows to potentially hide console popup for pip
    creationflags = 0
    if sys.platform == "win32":
        # This flag might not always work depending on Python/pip version and environment
        creationflags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) # Safely get flag
    install_cmd = [python_executable, "-m", "pip", "install", "--upgrade", "uv"] # Add --upgrade flag
    log = ["--- Installing UV ---"]
    try:
        # Using run for simpler install capture, shell=False is safer
        proc_pip = subprocess.run(install_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180, check=False, shell=False, creationflags=creationflags)
        # Combine stdout/stderr for pip log
        pip_out = (proc_pip.stdout or "").strip() + "\n" + (proc_pip.stderr or "").strip()
        log.append(f"Pip Install/Upgrade Output (Exit Code {proc_pip.returncode}):\n{pip_out.strip()}")
        print(log[-1]) # Print install output

        if proc_pip.returncode == 0:
            log.append("UV install/upgrade via pip successful.")
            print(log[-1])
            # Try finding it again after installation
            time.sleep(1) # Short delay might help in some environments
            found_path_after_install = shutil.which("uv")
            if found_path_after_install:
                log.append(f"Found 'uv' after installation via shutil.which: {found_path_after_install}")
                print(log[-1])
                UV_EXECUTABLE_PATH = found_path_after_install
                return UV_EXECUTABLE_PATH
            else:
                # Fallback: Check common script paths directly if shutil.which fails
                log.append("shutil.which failed after install. Checking common script paths...")
                print(log[-1])
                potential_paths = []
                # Check virtual env Scripts/bin path first
                if hasattr(sys, 'prefix') and sys.prefix != getattr(sys, 'base_prefix', sys.prefix):
                     potential_paths.append(Path(sys.prefix) / 'Scripts' / 'uv.exe') # Windows venv
                     potential_paths.append(Path(sys.prefix) / 'bin' / 'uv') # Linux/macOS venv
                # Check system/base Scripts/bin path
                if hasattr(sys, 'base_prefix'):
                     potential_paths.append(Path(sys.base_prefix) / 'Scripts' / 'uv.exe') # Windows global
                     potential_paths.append(Path(sys.base_prefix) / 'bin' / 'uv') # Linux/macOS global (less likely for pip)
                # Add user script paths (platform specific)
                if sys.platform == "win32":
                    appdata = os.getenv("APPDATA")
                    if appdata:
                        user_scripts = Path(appdata) / "Python" / f"Python{sys.version_info.major}{sys.version_info.minor}" / "Scripts" / "uv.exe"
                        potential_paths.append(user_scripts)
                else: # Linux/macOS user base ~/.local/bin
                     user_scripts = Path.home() / ".local" / "bin" / "uv"
                     potential_paths.append(user_scripts)

                # Check unique existing paths
                checked_paths = set()
                for p_path in potential_paths:
                     if p_path not in checked_paths and p_path.exists():
                         found_path_direct = str(p_path)
                         log.append(f"Found 'uv' after installation via direct path check: {found_path_direct}")
                         print(log[-1])
                         UV_EXECUTABLE_PATH = found_path_direct
                         return UV_EXECUTABLE_PATH
                     checked_paths.add(p_path)

                # If still not found
                log.append("Error: 'uv' installed but still not found in PATH or common script locations. UV might require manual PATH configuration or an application restart.")
                print(log[-1], file=sys.stderr)
                return None # Installation succeeded but couldn't find executable
        else:
             # Pip install failed
             log.append("Error: Failed to install 'uv' using pip. Check Pip output above.")
             print(log[-1], file=sys.stderr)
             return None # Installation failed

    except subprocess.TimeoutExpired:
        err_msg = "Error: Pip install for 'uv' timed out after 180 seconds."
        log.append(err_msg); print(err_msg, file=sys.stderr)
        return None
    except Exception as e_pip:
        # Catch any other exception during pip execution
        err_msg = f"Error during 'uv' pip install process: {e_pip}\n{traceback.format_exc()}"
        log.append(err_msg); print(err_msg, file=sys.stderr)
        return None


# ----------------------- Tools -----------------------------

@tool
def execute_command(command: str) -> str:
    """
    Executes a single Windows shell command via subprocess and captures its output.
    Use this for simple, standard commands like 'dir', 'echo', 'cd', 'mkdir', etc.

    Args:
        command (str): The exact Windows shell command line to execute.
    """
    if not command:
        return "Error: No command provided."
    print(f"Executing Shell Command: {command}")
    try:
        # Ensure UTF-8 output on Windows console
        full_command = f'chcp 65001 && {command}'
        proc = subprocess.run(full_command, shell=True, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        stdout = proc.stdout.strip() if proc.stdout else ""
        stderr = proc.stderr.strip() if proc.stderr else ""
        # Filter out the codepage message from stdout if present
        output_lines = [line for line in stdout.splitlines() if 'Active code page: 65001' not in line]
        output = '\n'.join(output_lines).strip()

        # Combine stdout and stderr for the result
        if stderr:
            output += f"\n--- STDERR ---\n{stderr}" if output else stderr

        result = output if output else "(no output)"
        print(f"Shell Command Result (Exit Code {proc.returncode}):\n{result}")

        # Append exit code info if non-zero
        if proc.returncode != 0:
            result += f"\n--- Command exited with code: {proc.returncode} ---"
        return result
    except subprocess.TimeoutExpired:
        return f"Error: Shell command '{command}' timed out after 60 seconds."
    except FileNotFoundError:
        cmd_part = command.split()[0] if command else "''"
        return f"Error: Command not found or failed to execute: '{cmd_part}'"
    except Exception as e:
        error_msg=f"Error executing shell command '{command}': {e}\n{traceback.format_exc()}"
        print(error_msg, file=sys.stderr)
        return error_msg

@tool
def write_and_execute_python(script_content: str, dependencies: List[str] = [], authorized_imports: List[str] = []) -> str:
    """
    Installs dependencies via 'uv', prepends authorized imports, writes and executes Python script.
    Returns a log of installation and execution output.

    Args:
        script_content (str): The complete Python code to execute. The script should print results to stdout.
        dependencies (List[str]): Optional list of package names required (e.g., ['requests', 'pandas==2.0.0']). Uses 'uv' for installation.
        authorized_imports (List[str]): Optional list of module names explicitly allowed to be imported at the top of the script (e.g., ['os', 'sys']).
    """
    output_log = []
    python_executable = sys.executable
    temp_script_path: Optional[Path] = None # Define upfront for finally block
    script_file = None # Define upfront for finally block

    print("--- Preparing Python Execution (UV + Auth Imports) ---")
    output_log.append("--- Preparing Python Execution ---")

    # --- Ensure UV is available ---
    uv_path = find_or_install_uv()
    if not uv_path:
        uv_error_msg = "Error: Cannot execute Python script. The 'uv' package manager is required but could not be found or installed."
        output_log.append(uv_error_msg)
        print(uv_error_msg, file=sys.stderr)
        return "\n".join(output_log)
    output_log.append(f"Using 'uv' executable at: {uv_path}")
    # -----------------------------

    try:
        # --- Dependency Installation using UV ---
        safe_dependencies = []
        if dependencies and isinstance(dependencies, list):
            dep_pattern = r'^[a-zA-Z0-9._-]+(\[[a-zA-Z0-9._,-]+\])?([<>!=~=]=?[0-9._a-zA-Z*]+)?(,[<>!=~=]=?[0-9._a-zA-Z*]+)*$'
            for dep in dependencies:
                 dep_str = str(dep).strip()
                 if dep_str and isinstance(dep, str) and re.fullmatch(dep_pattern, dep_str):
                     safe_dependencies.append(dep_str)

            if len(safe_dependencies) != len(dependencies):
                 ignored_deps = [dep for dep in dependencies if str(dep).strip() not in safe_dependencies]
                 output_log.append(f"Warning: Some invalid dependency names were ignored: {ignored_deps}. Using: {safe_dependencies}")
                 print(f"Warning: Invalid dependencies filtered. Ignored: {ignored_deps}. Using: {safe_dependencies}", file=sys.stderr)

        if safe_dependencies:
            dep_string = " ".join(safe_dependencies)
            output_log.append(f"Attempting to install dependencies via uv: {dep_string}")
            print(f"Attempting to install dependencies via uv: {dep_string}")
            install_cmd = [uv_path, "pip", "install", "--quiet"] + safe_dependencies
            try:
                proc_uv = subprocess.run(install_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180, check=False, shell=False)
                uv_out = (proc_uv.stdout or "").strip() + "\n" + (proc_uv.stderr or "").strip()
                output_log.append(f"UV Install Output (Exit Code {proc_uv.returncode}):\n{uv_out.strip()}")
                print(f"UV Install Output (Exit Code {proc_uv.returncode}):\n{uv_out.strip()}")
                if proc_uv.returncode != 0:
                     output_log.append("--- UV INSTALL FAILED ---")
                     return "\n".join(output_log) + "\nError: Failed to install required Python dependencies using uv. Check the UV Install Output above for details."
            except subprocess.TimeoutExpired:
                timeout_err = "Error: UV install timed out after 180 seconds."
                output_log.append(timeout_err); print(timeout_err, file=sys.stderr)
                return "\n".join(output_log) + "\n" + timeout_err
            except Exception as e_uv:
                uv_err = f"Error during uv install subprocess execution: {e_uv}"
                output_log.append(uv_err); print(uv_err, file=sys.stderr)
                return "\n".join(output_log) + "\n" + uv_err
        # --------------------------------------

        # --- Prepare Script Content with Authorized Imports ---
        if not script_content or not isinstance(script_content, str):
             output_log.append("Error: Invalid or empty Python script content provided.")
             return "\n".join(output_log)

        import_prefix = ""
        safe_authorized_imports = []
        if authorized_imports and isinstance(authorized_imports, list):
            import_pattern = r'^[a-zA-Z_][a-zA-Z0-9_]*$'
            for imp in authorized_imports:
                 imp_str = str(imp).strip()
                 if imp_str and isinstance(imp, str) and re.fullmatch(import_pattern, imp_str):
                     safe_authorized_imports.append(imp_str)

            if len(safe_authorized_imports) != len(authorized_imports):
                 ignored_imports = [imp for imp in authorized_imports if str(imp).strip() not in safe_authorized_imports]
                 output_log.append(f"Warning: Ignoring invalid authorized import names: {ignored_imports}")
                 print(f"Warning: Ignoring invalid authorized import names: {ignored_imports}", file=sys.stderr)

            if safe_authorized_imports:
                unique_imports = sorted(list(set(safe_authorized_imports)))
                import_prefix = "\n".join([f"import {mod}" for mod in unique_imports]) + "\n\n"
                output_log.append(f"Prepending authorized imports: {', '.join(unique_imports)}")
                print(f"Prepending authorized imports: {', '.join(unique_imports)}")

        final_script_content = import_prefix + script_content
        # ----------------------------------------------------

        # --- Write script to temporary file ---
        script_file = tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8')
        temp_script_path = Path(script_file.name)
        script_file.write(final_script_content)
        script_file.close() # Close file handle BEFORE execution
        output_log.append(f"Wrote script to temporary file: {temp_script_path}")
        print(f"Wrote script to: {temp_script_path}")
        # --------------------------------------

        # --- Execute the script ---
        output_log.append(f"Executing Python script using: {python_executable}")
        print(f"Executing script: {temp_script_path}")
        exec_cmd = [python_executable, str(temp_script_path)]
        try:
            proc_exec = subprocess.run(exec_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120, check=False, shell=False)
            script_stdout = proc_exec.stdout.strip() if proc_exec.stdout else ""
            script_stderr = proc_exec.stderr.strip() if proc_exec.stderr else ""
            script_output_combined = script_stdout
            if script_stderr:
                script_output_combined += f"\n--- Script STDERR ---\n{script_stderr}" if script_stdout else script_stderr

            output_log.append(f"Script Execution Output (Exit Code {proc_exec.returncode}):\n{script_output_combined}")
            print(f"Script Execution Output (Exit Code {proc_exec.returncode}):\n{script_output_combined}")
        except subprocess.TimeoutExpired:
            timeout_err = "Error: Python script execution timed out after 120 seconds."
            output_log.append(timeout_err); print(timeout_err, file=sys.stderr)
            # Intentionally return here so finally block still runs for cleanup
            return "\n".join(output_log) + "\n" + timeout_err
        except Exception as e_exec:
            exec_err = f"Error executing Python script subprocess: {e_exec}"
            output_log.append(exec_err); print(exec_err, file=sys.stderr)
            # Intentionally return here so finally block still runs for cleanup
            return "\n".join(output_log) + "\n" + exec_err
        # --------------------------

    except Exception as e:
        error_msg = f"Error during Python execution setup phase: {e}\n{traceback.format_exc()}"
        output_log.append(error_msg); print(error_msg, file=sys.stderr)
        # Fall through to finally block

    finally:
        # --- Cleanup: Ensure temporary file is deleted ---
        if temp_script_path and temp_script_path.exists():
            try:
                temp_script_path.unlink()
                cleanup_msg = f"Cleaned up temporary script file: {temp_script_path}"
                # Only append cleanup message if no critical error prevented execution log return earlier
                # Check if an error string exists in the log that we might have returned
                returned_early = any("Error:" in log_msg for log_msg in output_log[-2:]) # Heuristic check
                if not returned_early:
                     output_log.append(cleanup_msg)
                print(cleanup_msg)
            except Exception as e_del:
                cleanup_warn = f"Warning: Failed to delete temporary file {temp_script_path}: {e_del}"
                # Append warning even if returned early
                output_log.append(cleanup_warn)
                print(cleanup_warn, file=sys.stderr)
        elif script_file and not script_file.closed:
             # Ensure handle is closed if file creation succeeded but later steps failed
             try:
                 script_file.close()
                 print("Closed script file handle during cleanup.")
             except Exception as e_close:
                 print(f"Warning: Error closing script file handle during cleanup: {e_close}", file=sys.stderr)

    # Return the full log accumulated during the process
    return "\n".join(output_log)


@tool
def visit_webpage(url: str) -> str:
    """
    Visits a webpage URL using requests and returns its content converted to Markdown.
    Used by the Web Agent.

    Args:
        url (str): The URL of the webpage to visit (must include http:// or https://).
    """
    print(f"Web Agent Tool: Attempting to visit {url}")
    if not url or not (url.startswith('http://') or url.startswith('https://')):
        error_msg = f"Error: Invalid or missing URL scheme provided: '{url}'"
        print(error_msg, file=sys.stderr)
        return error_msg
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
        }
        response = requests.get(url, headers=headers, timeout=20)
        response.raise_for_status()
        content_type = response.headers.get('Content-Type', '').lower()
        if not ('html' in content_type or 'text' in content_type or 'xml' in content_type):
             msg = f"Warning: Content type '{content_type}' at URL '{url}' may not be suitable for markdown conversion. Returning raw text."
             print(msg, file=sys.stderr)
             raw_text = response.text
             max_raw_len = 7000
             if len(raw_text) > max_raw_len:
                  raw_text = raw_text[:max_raw_len] + "\n\n... (raw text truncated)"
             return f"Raw Content (non-HTML):\n{raw_text}"

        markdown_content = markdownify(response.text, heading_style="ATX").strip()
        markdown_content = re.sub(r"\n{3,}", "\n\n", markdown_content)
        max_len = 7000
        if len(markdown_content) > max_len:
             markdown_content = markdown_content[:max_len] + "\n\n... (content truncated due to length)"
             print(f"Webpage content truncated for URL: {url}")

        print(f"Successfully retrieved and converted content (length: {len(markdown_content)}) from: {url}")
        return markdown_content

    except RequestException as e:
        error_msg = f"Error fetching the webpage '{url}': {type(e).__name__} - {e}"
        print(error_msg, file=sys.stderr)
        return error_msg
    except Exception as e:
        error_msg = f"An unexpected error occurred while visiting '{url}': {type(e).__name__} - {e}\n{traceback.format_exc()}"
        print(error_msg, file=sys.stderr)
        return error_msg
# --------------------------------------------------------------

# --- Helper to get API key ---
def get_api_key_for_model(model_id: str) -> Optional[str]:
    """Retrieves the appropriate API key from environment variables based on the model ID prefix."""
    provider = "unknown"
    key_map = {
        "openai": OPENAI_API_KEY,
        "anthropic": ANTHROPIC_API_KEY,
        "gemini": GEMINI_API_KEY,
        "groq": GROQ_API_KEY,
        "deepseek": DEEPSEEK_API_KEY
    }
    if '/' in model_id:
        provider = model_id.split('/')[0].lower()
    else:
        # Attempt to guess provider if missing, default to openai
        print(f"Warning: Model ID '{model_id}' is missing the provider prefix (e.g., 'openai/'). Assuming 'openai'.", file=sys.stderr)
        provider = "openai"
        model_id = f"openai/{model_id}" # Reconstruct for consistency elsewhere

    if provider == "vertex_ai":
        print(f"Note: Model '{model_id}' uses Vertex AI. Assuming Application Default Credentials (ADC) are configured.")
        return None # Vertex AI uses ADC, not a direct key variable here
    elif provider in key_map:
        key = key_map[provider]
        if not key:
            print(f"Warning: API key for provider '{provider}' (model: '{model_id}') is not set in environment.", file=sys.stderr)
        return key
    else:
        print(f"Warning: Unknown model provider '{provider}' in model_id '{model_id}'. No specific API key variable checked for this provider.", file=sys.stderr)
        return None # Return None if provider is unknown and not Vertex AI

# --- Agent Factory ---
def build_agent(model_id: str, api_key: Optional[str], tools: Optional[list] = None, **kwargs) -> ToolCallingAgent:
    """
    Builds a smolagents ToolCallingAgent instance with model, key, tools, and optional kwargs.
    Handles API key validation based on the provider.
    """
    provider = model_id.split('/')[0].lower() if '/' in model_id else "unknown"
    # Providers known to typically require an explicit API key passed via environment variable
    key_required_providers = ["openai", "anthropic", "gemini", "groq", "deepseek"]
    key_variable_map = {
        "openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY",
        "groq": "GROQ_API_KEY", "deepseek": "DEEPSEEK_API_KEY"
    }

    # Determine the API key to use
    api_key_to_use: Optional[str] = None
    if provider in key_required_providers:
        # Retrieve the expected key using the helper function, which reads the env var
        resolved_api_key = get_api_key_for_model(model_id) # Helper already checks env
        if not resolved_api_key or not isinstance(resolved_api_key, str):
            key_variable = key_variable_map.get(provider, "the appropriate API key environment variable")
            # Raise a specific error if a required key is missing
            raise ValueError(f"API key is missing or invalid for the model '{model_id}'. Please ensure the '{key_variable}' environment variable is set correctly.")
        # Use the resolved key for building the agent
        api_key_to_use = resolved_api_key
    elif provider == "vertex_ai":
        api_key_to_use = None # Vertex uses ADC
    else:
        # For unknown providers, we pass whatever api_key was explicitly given (could be None)
        # LiteLLM might handle some via other env vars, or it might fail later.
        print(f"Warning: Building agent for unknown provider '{provider}'. Passing explicitly provided api_key ({'set' if api_key else 'None'}). LiteLLM may require other specific environment variables.", file=sys.stderr)
        api_key_to_use = api_key # Pass through the originally provided key (often None)

    # Get tool names for logging (handle non-standard tool objects)
    tool_names = []
    if tools:
        for t in tools:
             if hasattr(t, '__name__'): tool_names.append(t.__name__)
             elif hasattr(t, 'name'): tool_names.append(t.name) # For Tool instances
             else: tool_names.append(str(t))
    log_tool_names = ', '.join(tool_names) if tool_names else 'None'

    print(f"Building agent instance: Model={model_id}, Tools=[{log_tool_names}], API Key Provided={'Yes' if api_key_to_use else 'No'}")

    # Instantiate the LiteLLMModel from smolagents.models
    # Pass the determined api_key_to_use and global LLM settings
    llm = LiteLLMModel(
        model_id=model_id,
        api_key=api_key_to_use, # Pass the validated key (or None)
        **LLM_KWARGS # Apply global LLM settings like temperature, max_tokens
    )

    # Instantiate the ToolCallingAgent from smolagents
    # Combine base agent arguments with any specific kwargs passed during the call
    agent_constructor_kwargs = {"model": llm, "tools": tools or []}
    agent_constructor_kwargs.update(kwargs) # Add things like max_steps, system_prompt if passed

    return ToolCallingAgent(**agent_constructor_kwargs)

# --------------------- Load Agent Data Globally ------------------
def _load_agents_globally():
    """Loads agent definitions from JSON, ensuring current core defaults."""
    global loaded_agents_data
    print(f"Attempting to load agents definition file from: {AGENTS_FILE.resolve()}")
    # Define the current set of default prompts for core agents
    current_defaults = {
        CORE_AGENT_ORCHESTRATOR: {"prompt": DEFAULT_ORCHESTRATOR_PROMPT},
        CORE_AGENT_TERMINAL: {"prompt": DEFAULT_TERMINAL_PROMPT},
        CORE_AGENT_CODE: {"prompt": DEFAULT_CODE_PROMPT},
        CORE_AGENT_WEB_SEARCH: {"prompt": DEFAULT_WEB_AGENT_PROMPT},
    }
    try:
        if AGENTS_FILE.exists():
            try:
                # Try reading the existing file
                with open(AGENTS_FILE, 'r', encoding='utf-8') as file_handle:
                    loaded_agents_data = json.load(file_handle)
                print(f"Successfully loaded {len(loaded_agents_data)} agents definition(s) from {AGENTS_FILE}")
            except json.JSONDecodeError as json_error:
                # Handle case where file exists but is invalid JSON
                print(f"Error: Could not decode JSON from {AGENTS_FILE}. File might be corrupted. Error: {json_error}. Using default prompts.", file=sys.stderr)
                loaded_agents_data = current_defaults # Fallback to defaults
                # Attempt to backup the corrupted file with a timestamp
                try:
                    timestamp = int(time.time())
                    corrupt_backup_path = AGENTS_FILE.with_suffix(f".json.corrupted_{timestamp}")
                    # Ensure we don't overwrite a previous backup from the same second (unlikely)
                    while corrupt_backup_path.exists():
                        timestamp += 1
                        corrupt_backup_path = AGENTS_FILE.with_suffix(f".json.corrupted_{timestamp}")
                    AGENTS_FILE.rename(corrupt_backup_path)
                    print(f"Backed up corrupted agent file to: {corrupt_backup_path}", file=sys.stderr)
                except Exception as backup_error:
                    print(f"Warning: Failed to backup corrupted agent file '{AGENTS_FILE}': {backup_error}", file=sys.stderr)
                # Attempt to save fresh defaults after backup/error
                try:
                    with open(AGENTS_FILE, 'w', encoding='utf-8') as file_handle:
                        json.dump(loaded_agents_data, file_handle, indent=4, ensure_ascii=False)
                    print("Initialized agent file with current defaults after load error.")
                except Exception as save_error:
                    print(f"Error: Failed to save default agents file after load error: {save_error}", file=sys.stderr)
                return # Exit function after handling corrupted file

            # --- Sync Core Agents ---
            # Check if loaded data needs updating based on current CORE_AGENTS and prompts
            defaults_updated = False
            # Ensure all current CORE_AGENTS exist and have the latest prompt
            for core_agent_name in CORE_AGENTS:
                 default_config = current_defaults.get(core_agent_name)
                 # This check should ideally not fail if CORE_AGENTS matches current_defaults keys
                 if not default_config:
                     print(f"Internal Warning: No default config found for core agent '{core_agent_name}' during sync.", file=sys.stderr)
                     continue
                 current_config_in_file = loaded_agents_data.get(core_agent_name)
                 # Update if core agent is missing OR its prompt differs from the code default
                 if not current_config_in_file or current_config_in_file.get("prompt") != default_config["prompt"]:
                      if not current_config_in_file:
                          print(f"Info: Core agent '{core_agent_name}' was missing from saved file. Adding default.")
                      else: # Prompt differs
                          print(f"Info: Core agent '{core_agent_name}' prompt in saved file differs from code default. Updating in memory.")
                      # Add or overwrite with the current default config in the loaded data dictionary
                      loaded_agents_data[core_agent_name] = default_config.copy() # Use copy
                      defaults_updated = True # Mark that file needs saving

            # Remove obsolete core agents (agents in file that are NOT in current CORE_AGENTS but were likely core before)
            # This prevents old core agents from persisting as custom agents after code changes.
            # We identify potential obsolete agents by checking if a key exists in loaded_data
            # but is NOT in the current CORE_AGENTS list AND does not seem like a typical custom agent name (heuristic).
            # A simpler, safer approach: Only remove if the key matches a *known* previous core agent name.
            known_obsolete_core_agents = ["Helium Executor"] # Add names of previously removed core agents here
            keys_to_remove = []
            for agent_name_in_file in loaded_agents_data.keys():
                if agent_name_in_file in known_obsolete_core_agents and agent_name_in_file not in CORE_AGENTS:
                     keys_to_remove.append(agent_name_in_file)

            if keys_to_remove:
                print(f"Info: Removing obsolete core agent(s) from saved data: {', '.join(keys_to_remove)}")
                for key in keys_to_remove:
                    del loaded_agents_data[key]
                defaults_updated = True # Mark for saving

            # Save back to file if any core prompts were updated or obsolete agents removed
            if defaults_updated:
                print("Saving updated core agent defaults and/or removing obsolete agents back to agent file...")
                try:
                    with open(AGENTS_FILE, 'w', encoding='utf-8') as file_handle:
                        json.dump(loaded_agents_data, file_handle, indent=4, ensure_ascii=False)
                    print("Successfully saved updated agent definitions.")
                except Exception as save_error:
                    print(f"Error: Failed to save updated agent definitions file: {save_error}", file=sys.stderr)
        else:
            # Agent file does not exist, initialize with current defaults
            print(f"Agent definition file not found ({AGENTS_FILE}), initializing with current defaults.")
            loaded_agents_data = current_defaults.copy() # Use copy
            try:
                # Ensure parent directory exists
                AGENTS_FILE.parent.mkdir(parents=True, exist_ok=True)
                with open(AGENTS_FILE, 'w', encoding='utf-8') as file_handle:
                    json.dump(loaded_agents_data, file_handle, indent=4, ensure_ascii=False)
                print("Successfully created and saved default agents definition file.")
            except Exception as save_error:
                print(f"Error: Failed to save initial default agents file: {save_error}", file=sys.stderr)
    except Exception as error:
        # Catch other potential file system errors (e.g., permissions)
        print(f"Critical Error: Failed to load or initialize agents definition file {AGENTS_FILE}: {error}. Using default prompts for this session.", file=sys.stderr);
        loaded_agents_data = current_defaults.copy() # Use defaults in memory

# --- Load agents at the start ---
_load_agents_globally()
# ----------------------------------

# --- Function to get runtime prompts ---
def get_runtime_prompt(agent_key: str) -> str:
    """Safely gets the prompt for an agent from loaded data, falling back to current defaults."""
    # Define the current set of default prompts for core agents again for fallback
    current_default_prompts = {
        CORE_AGENT_ORCHESTRATOR: DEFAULT_ORCHESTRATOR_PROMPT,
        CORE_AGENT_TERMINAL: DEFAULT_TERMINAL_PROMPT,
        CORE_AGENT_CODE: DEFAULT_CODE_PROMPT,
        CORE_AGENT_WEB_SEARCH: DEFAULT_WEB_AGENT_PROMPT,
    }
    # Generic fallback if key somehow doesn't match core or custom
    generic_default_prompt = f"You are a helpful assistant named {agent_key}."

    # Get config from the globally loaded dictionary
    agent_config = loaded_agents_data.get(agent_key)

    if agent_config:
        # Return prompt from loaded config if available,
        # otherwise fallback to the current default for that core agent,
        # otherwise use the generic default.
        return agent_config.get("prompt", current_default_prompts.get(agent_key, generic_default_prompt))
    else:
        # Agent key not found in loaded data, return core default if it's a core agent, else generic
        return current_default_prompts.get(agent_key, generic_default_prompt)

# --- Print initial runtime prompts ---
print("-" * 60)
print("Initial Runtime Prompts (Truncated):")
print(f"- {CORE_AGENT_ORCHESTRATOR}: '{get_runtime_prompt(CORE_AGENT_ORCHESTRATOR)[:90]}...'")
print(f"- {CORE_AGENT_TERMINAL}: '{get_runtime_prompt(CORE_AGENT_TERMINAL)[:90]}...'")
print(f"- {CORE_AGENT_CODE}: '{get_runtime_prompt(CORE_AGENT_CODE)[:90]}...'")
print(f"- {CORE_AGENT_WEB_SEARCH}: '{get_runtime_prompt(CORE_AGENT_WEB_SEARCH)[:90]}...'")
print("-" * 60)
# ---------------------------------------------------------------


# ------------------- Orchestrator Thread -----------------------
class OrchestratorThread(QThread):
    log = pyqtSignal(str) # Signal to send log messages to the UI
    finished = pyqtSignal() # Signal when processing is complete

    def __init__(self,
                 request: str,
                 message_history: List[Dict[str, str]],
                 selected_model_id: str,
                 selected_api_key: Optional[str],
                 selected_delegate_agents: List[str], # Names of CUSTOM agents selected in UI
                 authorized_imports: List[str] # List of imports from UI for Code Agent
                 ):
        super().__init__()
        self.request = request
        self._is_running = True # Flag to allow stopping the thread
        self.message_history = message_history # Use the shared history object from the UI
        self.model_id = selected_model_id
        self.api_key = selected_api_key # API key used for ALL agents spawned in this run
        self.custom_delegate_agent_names = selected_delegate_agents
        self.authorized_imports = authorized_imports # Store authorized imports for Code Agent

        # Agent instances will be created inside run() to use the latest settings
        self.orchestrator_agent: Optional[ToolCallingAgent] = None
        self.terminal_agent: Optional[ToolCallingAgent] = None
        self.code_agent: Optional[ToolCallingAgent] = None
        self.web_agent: Optional[ToolCallingAgent] = None # Composite Web Agent

    def stop(self):
        """Sets the flag to stop the execution loop."""
        self.log.emit("--- Attempting to stop orchestration task ---")
        self._is_running = False

    def _add_message(self, role: str, content: str):
        """Adds a message to the shared history list."""
        # Basic truncation or sanitization could be added here if needed
        self.message_history.append({"role": role, "content": content})

    def _build_dynamic_orchestrator_prompt(self) -> str:
        """Constructs the orchestrator prompt dynamically based on current state and available agents."""
        base_orchestrator_prompt = get_runtime_prompt(CORE_AGENT_ORCHESTRATOR)
        # Limit history length passed to the prompt to avoid excessive context
        max_history_items = 15
        relevant_history = self.message_history[-max_history_items:]
        # Format history for inclusion in the prompt
        history_str_for_prompt = "\n".join([f"{m['role'].title()}: {m['content'][:1000]}" for m in relevant_history]) # Truncate long messages

        # --- Describe Core Delegate Agents/Tools ---
        core_delegation_section = (
            "**Core Delegate Agents/Tools (Keywords for `final_answer`):**\n"
            f"- `{CORE_AGENT_TERMINAL}`: Executes shell commands. Keyword: `DELEGATE_SHELL:`\n"
            f"- `{CORE_AGENT_CODE}`: Writes/runs Python code (installs deps, handles imports). Keyword: `DELEGATE_CODE:`\n"
            f"- `{CORE_AGENT_WEB_SEARCH}`: Performs web searches and visits pages. Keyword: `DELEGATE_WEB:`\n"
        )

        # --- Describe Custom Delegate Agents ---
        custom_delegation_section = "\n**Available Custom Delegate Agents (Keyword: `DELEGATE_AGENT:`):**\n"
        # Filter out any core agents accidentally passed in custom list
        valid_custom_delegates = [name for name in self.custom_delegate_agent_names if name not in CORE_AGENTS]
        if valid_custom_delegates:
            for agent_name in valid_custom_delegates:
                # Include a snippet of the custom agent's prompt for context
                delegate_desc = get_runtime_prompt(agent_name)[:150] + "..."
                custom_delegation_section += f"- `{agent_name}`: {delegate_desc}\n"
        else:
            # Indicate if no custom agents were selected or valid
             custom_delegation_section = "\nNo valid custom delegate agents selected for this task.\n"

        # --- Decision Format Instructions ---
        decision_instructions = (
            "**Decision Process:**\n"
            "1. Analyze the LATEST user message and conversation history.\n"
            "2. Determine the single best next action based on the request and the *prioritization* (Shell > Code/Web > Custom).\n" # Emphasize priority
            "3. **CRITICAL:** Format your response *exclusively* as a call to the `final_answer` tool. The `answer` argument for this tool MUST start *exactly* with one of the keywords below, followed by a colon `:`, and then the details.\n\n"
            "**Keywords for `answer` argument of `final_answer`:**\n\n"
            "A) `ANSWER: [Your direct answer to the user]`\n"
            "B) `DELEGATE_SHELL: [The single, exact shell command to execute]`\n"
            "C) `DELEGATE_CODE: [Clear, concise task description for the Code Executor, mentioning any specific libraries needed if known]`\n"
            "D) `DELEGATE_WEB: [Clear, concise task description for the Web Agent (e.g., 'Find the current price of Bitcoin', 'Summarize the Wikipedia page on Python')]`\n"
        )
        # Add DELEGATE_AGENT keyword only if valid custom delegates exist
        if valid_custom_delegates:
            decision_instructions += ("E) `DELEGATE_AGENT: agent_name=[Exact name of custom agent], task=[Clear, concise task description for the custom agent]`\n"
                                      "F) `ERROR: [Brief explanation of why the request cannot be fulfilled]`")
        else:
             decision_instructions += ("E) `ERROR: [Brief explanation of why the request cannot be fulfilled]`")

        # --- Combine sections into the full prompt ---
        full_prompt = (
            f"{base_orchestrator_prompt}\n\n"
            "## Your Task:\n"
            "Decide the next single step based on the user's request, conversation history, and tool prioritization. Format your response **ONLY** as a call to the `final_answer` tool, ensuring the `answer` argument starts with the appropriate keyword as specified below.\n\n"
            f"{core_delegation_section}" # Core agents section
            f"{custom_delegation_section}" # Custom agents section
            "## Recent Conversation History:\n---\n"
            f"{history_str_for_prompt}\n---\n\n"
            f"{decision_instructions}\n\n" # Keywords and format rules
            "Example - Web Search Task:\n" # Add specific examples
            "`final_answer(answer='DELEGATE_WEB: What were the main announcements from the latest Apple event?')`\n"
            "Example - Code Task:\n"
            "`final_answer(answer='DELEGATE_CODE: Write a Python script to read data.csv and print the average of the `value` column.')`"
        )
        return full_prompt

    def run(self):
        # --- Create ALL Core Agent Instances Dynamically ---
        try:
            self.log.emit(f"--- Building agent instances with model: {self.model_id} ---")
            # Orchestrator (no direct tools needed, uses final_answer implicitly)
            self.orchestrator_agent = build_agent(
                model_id=self.model_id, api_key=self.api_key, tools=[]
            )
            # Terminal Agent (Shell commands)
            self.terminal_agent = build_agent(
                model_id=self.model_id, api_key=self.api_key, tools=[execute_command]
            )
            # Code Agent (Python execution)
            self.code_agent = build_agent(
                model_id=self.model_id, api_key=self.api_key, tools=[write_and_execute_python]
            )
            # Web Agent (Composite: Search + Visit)
            ddg_search_tool_instance = DuckDuckGoSearchTool()
            self.web_agent = build_agent(
                model_id=self.model_id, # Use same model as orchestrator for internal reasoning
                api_key=self.api_key,
                tools=[ddg_search_tool_instance, visit_webpage], # Give it both tools
                max_steps=5           # Allow internal steps (e.g., search -> visit -> summarize)
                # --- REMOVED system_prompt=get_runtime_prompt(CORE_AGENT_WEB_SEARCH) ---
            )
            self.log.emit("--- All core agent instances built successfully ---")
        # (Keep existing except blocks)
        except ValueError as build_error: # Catches missing API key error from build_agent
            error_msg = f"Failed to build agents due to configuration issue: {build_error}"
            self.log.emit(f"🛑 Configuration Error: {error_msg}")
            self._add_message("assistant", f"Configuration Error: {error_msg}")
            self.finished.emit()
            return
        except Exception as build_error:
            error_msg = f"Unexpected error building agent instances: {build_error}\n{traceback.format_exc()}"
            self.log.emit(f"🛑 System Error: {error_msg}")
            self._add_message("assistant", f"System Error: Could not initialize agents. Details: {build_error}")
            self.finished.emit()
            return
        # -------------------------------------------------------------

        # Add user request to history *before* processing
        self._add_message("user", self.request)
        # List to store outputs from delegated tasks for potential summary
        outputs_for_summary = []

        # --- Main Processing Loop (Currently runs once per request) ---
        try:
            # Check if stop signal was received before starting
            if not self._is_running:
                self.log.emit("Orchestration stopped before starting.")
                self.finished.emit()
                return

            # 1️⃣ Orchestrator Decides Action
            plan_or_answer_prompt = self._build_dynamic_orchestrator_prompt()
            self.log.emit(f"🤖 Orchestrator ({self.model_id}): Planning next step...")
            # Debugging: Log the full prompt sent (optional)
            # print("\n--- Orchestrator Prompt ---")
            # print(plan_or_answer_prompt)
            # print("---------------------------\n")

            # Run the orchestrator agent to get the decision
            decision_result = self.orchestrator_agent.run(plan_or_answer_prompt)

            # Check if stop signal was received during agent run
            if not self._is_running:
                self.log.emit("Orchestration stopped during orchestrator decision.")
                self.finished.emit()
                return

            # --- Decision Parsing and Validation ---
            # Check if the agent run itself returned an exception
            if isinstance(decision_result, Exception):
                response_content = f"Orchestrator agent encountered an internal error during decision: {decision_result}"
                self._add_message("assistant", response_content)
                self.log.emit(f"🛑 Orchestrator Error: {response_content}")
                self.finished.emit()
                return

            # Expecting the result to be the output of the final_answer tool call.
            # For smolagents, the result of a successful tool call is often the direct string output of the tool.
            # Assume decision_result IS the string content of the 'answer' argument.
            decision_content = str(decision_result).strip()

            # Define the valid keywords the decision MUST start with
            valid_keywords = ["ANSWER:", "DELEGATE_SHELL:", "DELEGATE_CODE:", "DELEGATE_WEB:", "DELEGATE_AGENT:", "ERROR:"]
            matched_keyword = None
            action_details = "" # Initialize action_details

            # Check if the decision content starts EXACTLY with one of the keywords
            for keyword in valid_keywords:
                if decision_content.startswith(keyword):
                    matched_keyword = keyword
                    # Extract details AFTER the keyword and colon
                    action_details = decision_content[len(keyword):].strip()
                    break # Found the keyword, stop searching

            # Handle case where the LLM failed to follow the strict output format
            if not matched_keyword:
                 response_content = (f"Error: Orchestrator ({self.model_id}) failed to follow instructions. "
                                     f"Its `final_answer` content did not start with a valid keyword.\n"
                                     f"Received content:\n'''\n{decision_content[:500]}...\n'''\n\n" # Show beginning of bad output
                                     f"Please try rephrasing the request or select a more capable LLM (like GPT-4o, Claude 3.5).")
                 self._add_message("assistant", response_content)
                 self.log.emit(f"🛑 Orchestrator Format Error: {response_content}")
                 self.finished.emit() # Stop processing here
                 return
            # --- END of Parsing Block ---


            # --- Handle Valid Actions ---
            self.log.emit(f"🤖 Orchestrator decision confirmed: {matched_keyword}...") # Log the keyword chosen

            action_handled = False # Flag to track if an action was processed

            if matched_keyword == "ANSWER:":
                answer = action_details
                self._add_message("assistant", answer)
                self.log.emit(f"🤖 Orchestrator Answer:\n{answer}")
                action_handled = True

            elif matched_keyword == "ERROR:":
                # Orchestrator decided it cannot fulfill the request
                error_explanation = action_details
                response_content = f"Orchestrator reported an error: {error_explanation}"
                self._add_message("assistant", response_content)
                self.log.emit(f"🛑 {response_content}")
                action_handled = True

            elif matched_keyword == "DELEGATE_SHELL:":
                 shell_command = action_details
                 if not shell_command:
                     response_content = "Error: Orchestrator chose DELEGATE_SHELL but provided no command."
                     self._add_message("assistant", response_content); self.log.emit(f"🛑 {response_content}")
                 else:
                     delegation_msg = f"Orchestrator delegates to `{CORE_AGENT_TERMINAL}`. Command: `{shell_command}`"
                     self._add_message("assistant", delegation_msg); self.log.emit(f"⌨️ {delegation_msg}")
                     # The Shell Executor's prompt expects just the command
                     terminal_request = shell_command # Pass command directly
                     self.log.emit(f"💻 Requesting `{CORE_AGENT_TERMINAL}` ({self.model_id}) to execute...")
                     try:
                         # The terminal_agent is a ToolCallingAgent expected to call the execute_command tool
                         exec_output = self.terminal_agent.run(terminal_request)
                         # Check if the tool execution itself returned an Exception
                         if isinstance(exec_output, Exception):
                             exec_output = f"Agent Error during Shell execution: {exec_output}\n{traceback.format_exc()}"
                     except Exception as shell_err:
                         # Catch errors in the agent's .run() method itself
                         exec_output = f"Agent Exception during Shell execution: {shell_err}\n{traceback.format_exc()}"

                     if not self._is_running: return # Check stop signal after execution
                     result_msg = f"Shell Execution Result:\n{str(exec_output)}"
                     self._add_message("assistant", result_msg); self.log.emit(f"📄 {result_msg}")
                     outputs_for_summary.append(f"--- `{CORE_AGENT_TERMINAL}` Task: `{shell_command}` ---\n{str(exec_output)}")
                 action_handled = True

            elif matched_keyword == "DELEGATE_CODE:":
                 code_task_description = action_details
                 if not code_task_description:
                     response_content = "Error: Orchestrator chose DELEGATE_CODE but provided no task description."
                     self._add_message("assistant", response_content); self.log.emit(f"🛑 {response_content}")
                 else:
                     delegation_msg = f"Orchestrator delegates to `{CORE_AGENT_CODE}`. Task: {code_task_description} (Authorized Imports: {self.authorized_imports or 'None'})"
                     self._add_message("assistant", delegation_msg); self.log.emit(f"🐍 {delegation_msg}")

                     # Construct the input for the Code Agent LLM, telling it the task AND the imports it should pass
                     code_agent_request_for_llm = (
                         f"Based on the following task, generate the arguments for the `write_and_execute_python` tool.\n"
                         f"Task Description: {code_task_description}\n"
                         f"List of Authorized Imports to pass as the 'authorized_imports' argument: {self.authorized_imports}\n"
                         f"Remember to identify necessary packages for the 'dependencies' argument."
                     )
                     self.log.emit(f"💻 Requesting `{CORE_AGENT_CODE}` ({self.model_id}) to generate and run script...")
                     try:
                         # The code_agent (ToolCallingAgent) should parse this request
                         # and generate the correct call to the write_and_execute_python tool.
                         exec_output = self.code_agent.run(code_agent_request_for_llm)
                         if isinstance(exec_output, Exception):
                             exec_output = f"Agent Error during Code execution: {exec_output}\n{traceback.format_exc()}"
                     except Exception as code_err:
                         exec_output = f"Agent Exception during Code execution: {code_err}\n{traceback.format_exc()}"

                     if not self._is_running: return
                     result_msg = f"Code Execution Result:\n{str(exec_output)}"
                     self._add_message("assistant", result_msg); self.log.emit(f"📄 {result_msg}")
                     outputs_for_summary.append(f"--- `{CORE_AGENT_CODE}` Task: {code_task_description} ---\n{str(exec_output)}")
                 action_handled = True

            elif matched_keyword == "DELEGATE_WEB:":
                 web_task_description = action_details # Expects a task description
                 if not web_task_description:
                     response_content = "Error: Orchestrator chose DELEGATE_WEB but provided no task description."
                     self._add_message("assistant", response_content); self.log.emit(f"🛑 {response_content}")
                 else:
                     delegation_msg = f"Orchestrator delegates task to `{CORE_AGENT_WEB_SEARCH}`. Task: `{web_task_description}`"
                     self._add_message("assistant", delegation_msg); self.log.emit(f"🌐 {delegation_msg}")

                     self.log.emit(f"💻 Requesting `{CORE_AGENT_WEB_SEARCH}` ({self.model_id}) to perform web task...")
                     try:
                         # --- CORRECTED: Prepend system prompt before running ---
                         web_agent_system_prompt = get_runtime_prompt(CORE_AGENT_WEB_SEARCH)
                         # Construct the full input for the web agent
                         web_agent_input = f"{web_agent_system_prompt}\n\n---\nUser Task: {web_task_description}\n---"
                         # Run the web agent with the combined input
                         exec_output = self.web_agent.run(web_agent_input)
                         # --- END CORRECTION ---

                         if isinstance(exec_output, Exception):
                             exec_output = f"Agent Error during Web task execution: {exec_output}\n{traceback.format_exc()}"
                     except Exception as web_err:
                         exec_output = f"Agent Exception during Web task execution: {web_err}\n{traceback.format_exc()}"

                     if not self._is_running: return
                     result_msg = f"Web Agent Task Result:\n{str(exec_output)}"
                     self._add_message("assistant", result_msg); self.log.emit(f"📄 {result_msg}")
                     outputs_for_summary.append(f"--- `{CORE_AGENT_WEB_SEARCH}` Task: `{web_task_description}` ---\n{str(exec_output)}")
                 action_handled = True

            elif matched_keyword == "DELEGATE_AGENT:":
                # Handles delegation to CUSTOM agents
                delegate_details = action_details
                # Improved parsing for "agent_name=Name, task=Description" format
                match = re.match(r"agent_name\s*=\s*([^,]+?)\s*,\s*task\s*=\s*(.*)", delegate_details, re.IGNORECASE | re.DOTALL)
                if not match:
                    response_content = f"Error: Invalid DELEGATE_AGENT format from Orchestrator: '{delegate_details}'. Expected 'agent_name=..., task=...'"
                    self._add_message("assistant", response_content); self.log.emit(f"🛑 {response_content}")
                else:
                    agent_to_delegate_name = match.group(1).strip()
                    agent_task = match.group(2).strip()

                    # Validate delegation target
                    if agent_to_delegate_name in CORE_AGENTS:
                        response_content = f"Error: Orchestrator tried DELEGATE_AGENT for core agent '{agent_to_delegate_name}'. Use specific DELEGATE keyword."
                        self._add_message("assistant", response_content); self.log.emit(f"🛑 {response_content}")
                    elif agent_to_delegate_name not in self.custom_delegate_agent_names:
                        # Check if it *exists* but wasn't selected in the UI
                        if agent_to_delegate_name in loaded_agents_data:
                            response_content = f"Error: Custom agent '{agent_to_delegate_name}' exists but was not selected in 'Available CUSTOM Delegates' list for this session."
                        else:
                             response_content = f"Error: Orchestrator tried to delegate to unknown or unselected custom agent '{agent_to_delegate_name}'."
                        self._add_message("assistant", response_content); self.log.emit(f"🛑 {response_content}")
                    else:
                        # Valid custom agent delegation
                        delegate_prompt = get_runtime_prompt(agent_to_delegate_name)
                        delegation_msg = f"Orchestrator delegates task to custom agent `{agent_to_delegate_name}`. Task: {agent_task}"
                        self._add_message("assistant", delegation_msg); self.log.emit(f"👤➡️`{agent_to_delegate_name}`: {delegation_msg}")
                        try:
                            self.log.emit(f"🛠️ Building custom delegate agent instance: `{agent_to_delegate_name}` ({self.model_id})...")
                            # Custom agents have no tools defined by default in this setup
                            delegate_agent_instance = build_agent(
                                model_id=self.model_id,
                                api_key=self.api_key,
                                tools=[] # Custom agents don't get tools unless specifically defined
                            )
                            # Construct input using the custom agent's own prompt and the delegated task
                            delegate_agent_input = f"{delegate_prompt}\n\n---\nDelegated Task From Orchestrator: {agent_task}\n---"
                            self.log.emit(f"🚀 Running custom delegate agent `{agent_to_delegate_name}`...")
                            delegate_result = delegate_agent_instance.run(delegate_agent_input)

                            if isinstance(delegate_result, Exception):
                                delegate_result = f"Delegate Agent `{agent_to_delegate_name}` encountered an internal error: {delegate_result}\n{traceback.format_exc()}"

                        except Exception as delegate_err:
                            # Catch errors during custom agent build or run
                            delegate_result = f"Exception during custom delegate agent `{agent_to_delegate_name}` execution: {delegate_err}\n{traceback.format_exc()}"

                        if not self._is_running: return # Check stop signal

                        result_msg = f"Result from custom agent `{agent_to_delegate_name}`:\n{str(delegate_result)}"
                        self._add_message("assistant", result_msg); self.log.emit(f"📄 {result_msg}")
                        outputs_for_summary.append(f"--- Custom Delegate (`{agent_to_delegate_name}`): {agent_task} ---\n{str(delegate_result)}")
                action_handled = True

            # --- Summarization Step (if delegation occurred) ---
            if not self._is_running:
                self.log.emit("Orchestration stopped before summarization step.")
                self.finished.emit(); return

            needs_summary = bool(outputs_for_summary) # Only summarize if actual delegation work was done

            if needs_summary:
                self.log.emit(f"🤖 Orchestrator ({self.model_id}): Preparing summary of actions...")
                # Gather context for the summary prompt
                max_summary_history = 10 # Limit history for summary context
                summary_history = self.message_history[-max_summary_history:] # Use history *including* delegation results
                summary_history_str = "\n".join([f"{m['role'].title()}: {m['content'][:500]}" for m in summary_history]) # Truncate history items
                # Outputs are already part of the message history now

                # Use the base orchestrator personality for the summary, but give specific instructions
                orchestrator_prompt_sum_base = get_runtime_prompt(CORE_AGENT_ORCHESTRATOR)
                # Instruct summary agent to use final_answer as well for consistency
                summary_prompt = (
                    f"{orchestrator_prompt_sum_base}\n\n" # Use base personality
                    "## Task: Summarize Execution\n"
                    "Based on the LATEST actions and results recorded in the conversation history below, provide a concise, user-friendly summary of what was done in response to the most recent user request.\n"
                    "Focus on the outcome of the delegated tasks.\n"
                    "Format your response **ONLY** as a call to the `final_answer` tool, with the summary text as the `answer` argument.\n\n"
                    f"## Recent Conversation History (includes execution results):\n---\n{summary_history_str}\n---\n\n"
                    "## Your Summary (output as final_answer call):"
                )
                try:
                    # Use the same orchestrator agent instance for summarization
                    summary_result = self.orchestrator_agent.run(summary_prompt)

                    # Assuming summary result is also the content of final_answer if successful
                    summary_content = str(summary_result).strip()

                    if isinstance(summary_result, Exception):
                        summary_text = f"Agent Error during summarization: {summary_result}"
                        self.log.emit(f"🛑 Summarization Error: {summary_text}")
                    else:
                        # Extract summary if it was wrapped in final_answer format (optional based on LLM behavior)
                        # Basic check: if it looks like 'final_answer(answer=...)', extract the answer.
                        # This might not be strictly necessary if the LLM just returns the answer string.
                        final_answer_match = re.match(r"final_answer\s*\(\s*answer\s*=\s*['\"](.*)['\"]\s*\)", summary_content, re.DOTALL)
                        if final_answer_match:
                             summary_text = final_answer_match.group(1)
                        else:
                             summary_text = summary_content # Assume it's the direct summary

                    if not self._is_running:
                        self.log.emit("Orchestration stopped during summarization result processing.")
                        self.finished.emit(); return

                    # Add summary as a separate message for clarity in history and UI
                    summary_message = f"Summary of Actions:\n{summary_text}"
                    self._add_message("assistant", summary_message)
                    self.log.emit(f"✨ {summary_message}")

                except Exception as summary_err:
                     # Catch errors during the summary agent run
                     error_content = f"Orchestrator Exception during summarization phase: {summary_err}\n{traceback.format_exc()}"
                     self.log.emit(f"🛑 {error_content}")
                     # Add a simple fallback message to history
                     self._add_message("assistant", "Summarization step failed due to an unexpected error.")
            else:
                 # No delegation happened (e.g., direct ANSWER or ERROR from Orchestrator)
                 if matched_keyword == "ANSWER:" or matched_keyword == "ERROR:":
                      self.log.emit("--- Direct answer/error provided by Orchestrator, no execution summary needed. ---")

        except Exception as e:
             # Catch any unexpected errors in the main try block of the run method
             error_content = f"🤖 Orchestrator Thread Runtime Error: {e}\n{traceback.format_exc()}"
             try:
                 # Try to add error message to history, but guard against this failing too
                 self._add_message("assistant", f"System Error: An unexpected error occurred in the orchestrator thread: {e}")
             except Exception as history_error:
                 print(f"Error adding orchestrator error to history: {history_error}", file=sys.stderr)
             self.log.emit(f"🛑 {error_content}")
        finally:
            # This block executes whether the try block succeeded or failed
            if self._is_running:
                self.log.emit("--- Orchestrator request processing finished ---")
            else:
                self.log.emit("--- Orchestrator request processing stopped prematurely ---")
            # Always emit finished signal to re-enable UI
            self.finished.emit()


# Worker thread for individual shell commands
class ShellCommandWorker(QObject):
    """Worker thread to execute a single shell command via a temporary agent."""
    result = pyqtSignal(str) # Signal for successful output
    error = pyqtSignal(str)  # Signal for errors
    finished = pyqtSignal() # Signal when complete

    def __init__(self, command_to_run: str, model_id: str, api_key: Optional[str]):
        super().__init__()
        self.command_to_run = command_to_run
        self.model_id = model_id
        self.api_key = api_key # API key for the temporary agent
        self._is_running = True
        self.local_terminal_agent: Optional[ToolCallingAgent] = None

    def stop(self):
        """Signals the worker to stop (best effort)."""
        self._is_running = False
        # Note: stopping a running subprocess invoked by the tool might be complex/OS-dependent
        # This primarily prevents starting new actions within the worker.

    def run(self):
        """Executes the command using a dedicated agent."""
        try:
            # Build a temporary agent instance specifically for this command
            # It only needs the execute_command tool.
            self.local_terminal_agent = build_agent(
                model_id=self.model_id,
                api_key=self.api_key,
                tools=[execute_command]
            )
        except ValueError as agent_build_error:
             self.error.emit(f"Failed to build agent for direct shell command: {agent_build_error}")
             self.finished.emit()
             return
        except Exception as agent_build_error:
             self.error.emit(f"Unexpected error building direct shell agent: {agent_build_error}")
             self.finished.emit()
             return

        try:
            # Simple prompt for this dedicated worker agent
            # It just needs to call the tool with the given command.
            terminal_request_for_shell = (
                f"Please use the 'execute_command' tool to run this exact command: {self.command_to_run}"
            )
            # Run the agent
            command_result = self.local_terminal_agent.run(terminal_request_for_shell)

            # Check if stopped during execution
            if not self._is_running:
                self.finished.emit() # Still signal finished
                return

            # Check if the agent run or tool execution returned an error
            if isinstance(command_result, Exception):
                 # Include traceback if available
                 tb_str = "".join(traceback.format_tb(command_result.__traceback__)) if hasattr(command_result, '__traceback__') else ''
                 error_details = f"{command_result}\n{tb_str}"
                 self.error.emit(f"Agent Error in Direct Shell Worker: {error_details}")
            else:
                 # Emit successful result
                 self.result.emit(str(command_result))

        except Exception as execution_error:
            # Catch errors in the .run() method itself or other unexpected issues
            if self._is_running: # Don't emit error if we were told to stop
                self.error.emit(f"Execution Exception in Direct Shell Worker: {execution_error}\n{traceback.format_exc()}")
        finally:
            # Ensure finished is always emitted
            self.finished.emit()

# --- UI Tabs ---

# --- Terminal Tab ---
class TerminalTab(QWidget):
    """Tab for direct execution of single shell commands."""
    def __init__(self):
        super().__init__()
        self.threads: Dict[int, QThread] = {} # Keep track of active worker threads
        self.workers: Dict[int, ShellCommandWorker] = {} # Keep track of active worker objects
        self._build_ui()

    def _build_ui(self):
        """Builds the UI elements for the Terminal tab."""
        layout = QVBoxLayout(self)

        # --- Configuration Row ---
        config_layout = QHBoxLayout()
        config_layout.addWidget(QLabel("LLM for Agent (Direct Shell):"))
        self.model_selector = QComboBox()
        self.model_selector.addItems(SUPPORTED_MODELS.keys())
        # Set default model based on global config
        default_model_name = next((name for name, model_id in SUPPORTED_MODELS.items() if model_id == DEFAULT_FULL_MODEL_ID), None)
        if default_model_name:
            self.model_selector.setCurrentText(default_model_name)
        elif SUPPORTED_MODELS:
            self.model_selector.setCurrentIndex(0) # Fallback to first model
            print(f"Warning: Default model '{DEFAULT_FULL_MODEL_ID}' not found in SUPPORTED_MODELS for Terminal Tab. Using first available.")
        else:
            print("Error: No models available in SUPPORTED_MODELS for Terminal Tab.")
            self.model_selector.setEnabled(False) # Disable if no models
        self.model_selector.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        config_layout.addWidget(self.model_selector)
        config_layout.addStretch(1) # Push model selector left
        layout.addLayout(config_layout)

        # Informational label about model choice
        model_warning_label = QLabel("Note: Simpler/faster models might suffice for direct shell execution.")
        model_warning_label.setStyleSheet("font-style: italic; color: grey;")
        layout.addWidget(model_warning_label)

        # --- Output Area ---
        self.output = QPlainTextEdit(readOnly=True)
        self.output.setPlaceholderText("Direct shell command output will appear here...")
        # Optional styling for output area
        # self.output.setStyleSheet("background-color: #1e1e1e; color: #dcdcdc; font-family: Consolas, Courier New, monospace;")
        layout.addWidget(self.output, 1) # Output area takes most vertical space

        # --- Input Row ---
        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel("Shell>")) # Prompt indicator
        self.input = QLineEdit()
        self.input.setPlaceholderText("Enter a single shell command (e.g., 'dir', 'echo hello', 'start notepad')")
        input_layout.addWidget(self.input, 1) # Input takes expanding horizontal space

        self.run_btn = QPushButton("Run Direct Shell Command")
        input_layout.addWidget(self.run_btn)

        save_btn = QPushButton("Save Log…")
        input_layout.addWidget(save_btn)
        layout.addLayout(input_layout)

        # --- Connect Signals ---
        self.run_btn.clicked.connect(self._run_command)
        self.input.returnPressed.connect(self._run_command) # Allow running with Enter key
        save_btn.clicked.connect(self._save_log)

    def append(self, text: str):
        """Appends text to the output log area and auto-scrolls."""
        self.output.appendPlainText(str(text))
        # Ensure the view scrolls to the bottom
        scrollbar = self.output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _run_command(self):
        """Handles the logic when the 'Run' button is clicked or Enter is pressed."""
        command_text = self.input.text().strip()
        if not command_text:
            return # Ignore empty input

        if not self.model_selector.isEnabled() or not SUPPORTED_MODELS:
             self.append("🛑 Error: No models configured or available.")
             return

        # Display the command being run
        self.append(f"\n$ {command_text}")
        self.input.clear() # Clear input field after running

        selected_model_display_name = self.model_selector.currentText()
        selected_model_id = SUPPORTED_MODELS.get(selected_model_display_name)
        if not selected_model_id:
            self.append("🛑 Error: Invalid model selected.")
            return

        # Determine required API key for the selected model and validate agent build
        try:
            # Reuse validation logic from build_agent by doing a dry run
            temp_api_key = get_api_key_for_model(selected_model_id)
            # The actual build_agent call later will use this key, this just validates requirement
            build_agent(model_id=selected_model_id, api_key=temp_api_key, tools=[execute_command])
            selected_api_key = temp_api_key # Use the validated key if dry run succeeded

        except ValueError as config_error: # Catch error from build_agent if key is missing
             self.append(f"🛑 Configuration Error: {config_error}")
             return
        except Exception as validation_error: # Catch unexpected errors during validation
             self.append(f"🛑 Error during model validation: {validation_error}")
             return

        # Disable run button while command executes to prevent multiple runs
        self.run_btn.setEnabled(False)

        # Create and manage worker thread for non-blocking execution
        thread = QThread(self)
        worker = ShellCommandWorker(command_text, selected_model_id, selected_api_key)
        worker.moveToThread(thread)

        # Store references to prevent premature garbage collection
        thread_id = id(thread) # Use object ID as a unique key
        self.threads[thread_id] = thread
        self.workers[thread_id] = worker

        # Connect worker signals to UI slots
        worker.result.connect(self.append) # Append successful results
        worker.error.connect(lambda error_message: self.append(f"🛑 Error:\n{error_message}")) # Append errors

        # Connect thread/worker finished signals for proper cleanup
        # When the worker's run() method finishes, it emits finished, which tells the thread to quit
        worker.finished.connect(thread.quit)
        # When the thread actually finishes quitting, clean up worker and thread objects
        # MUST connect thread's finished signal AFTER worker's finished signal is connected to thread.quit
        thread.finished.connect(lambda worker_id=thread_id: self._cleanup_worker(worker_id)) # Pass thread_id

        # Start the process
        thread.started.connect(worker.run) # Run the worker's task when the thread starts
        thread.start() # Start the event loop of the thread

    def _cleanup_worker(self, thread_id: int):
        """Cleans up thread and worker objects after execution is complete."""
        print(f"Cleaning up direct shell worker/thread with ID: {thread_id}")
        worker = self.workers.pop(thread_id, None) # Remove from dict, get object or None
        thread = self.threads.pop(thread_id, None)

        # Schedule objects for deletion by Qt's event loop
        if worker:
            worker.deleteLater()
        if thread:
            thread.deleteLater()

        # Re-enable run button ONLY if no other commands from this tab are running
        if not self.threads: # Check if the dictionary is now empty
            self.run_btn.setEnabled(True)
            print("Direct shell run button re-enabled.")
        else:
             print(f"{len(self.threads)} direct shell command(s) still running.")

    def _save_log(self):
        """Saves the content of the output log to a text file."""
        # Default filename suggestion
        default_filename = "shell_direct_log.txt"
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Save Direct Shell Output Log",
            default_filename,
            "Text Files (*.txt);;All Files (*)"
        )
        if filepath: # Proceed only if a file path was chosen
            try:
                # Write the entire content of the QPlainTextEdit to the file
                Path(filepath).write_text(self.output.toPlainText(), encoding='utf-8')
                QMessageBox.information(self, "Log Saved", f"Direct shell output log saved successfully to:\n{filepath}")
            except Exception as save_error:
                QMessageBox.warning(self, "Save Error", f"Could not save log file:\n{save_error}")

    def cleanup_on_close(self):
        """Called when the main application window is closing."""
        # Get IDs of currently running threads for this tab
        thread_ids = list(self.threads.keys())
        if not thread_ids:
             print("Direct Shell tab cleanup: No active threads.")
             return

        self.append("\n--- Closing tab: Attempting to stop active direct shell commands ---")
        print(f"Direct Shell tab cleanup: Stopping {len(thread_ids)} active thread(s)...")

        for thread_id in thread_ids:
            worker = self.workers.get(thread_id)
            thread = self.threads.get(thread_id)

            # Signal worker to stop its internal logic (best effort)
            if worker:
                worker.stop()

            # Request thread termination gracefully
            if thread and thread.isRunning():
                 print(f"Requesting Direct Shell Thread {thread_id} to quit...")
                 thread.quit() # Ask the thread's event loop to exit
                 # Wait briefly for the thread to finish
                 if not thread.wait(1000): # Wait 1 second
                     self.append(f"Warning: Direct Shell Thread {thread_id} did not terminate gracefully.")
                     print(f"Warning: Direct Shell Thread {thread_id} unresponsive.")
                 else:
                      print(f"Direct Shell Thread {thread_id} finished.")

            # Ensure cleanup runs even if thread didn't terminate gracefully or wasn't running
            # This removes references and schedules deletion
            self._cleanup_worker(thread_id)

        # Explicitly clear dictionaries after loop (belt-and-suspenders)
        self.threads.clear()
        self.workers.clear()
        print("Direct Shell tab cleanup process completed.")


# --- Orchestrator Tab ---
class OrchestratorTab(QWidget):
    """Tab for interacting with the main Orchestrator agent."""
    def __init__(self):
        super().__init__()
        self.orchestrator_thread: Optional[OrchestratorThread] = None
        # Store conversation history as a list of dictionaries
        self.message_history: List[Dict[str, str]] = []
        self._build_ui()
        self._populate_agent_selector() # Initial population of custom delegates

    def _build_ui(self):
        """Builds the UI elements for the Orchestrator tab."""
        layout = QVBoxLayout(self)

        # --- Top Configuration Area using a Splitter ---
        top_config_splitter = QSplitter(Qt.Orientation.Horizontal)

        # -- Left side of splitter: Model Selection & Custom Agent Selection --
        left_config_widget = QWidget()
        left_config_layout = QVBoxLayout(left_config_widget)
        left_config_layout.setContentsMargins(0, 0, 0, 0) # Remove layout margins

        # Model Selection Row
        model_layout = QHBoxLayout()
        model_layout.addWidget(QLabel("LLM Model (Used for ALL Agents):"))
        self.model_selector = QComboBox()
        self.model_selector.addItems(SUPPORTED_MODELS.keys())
        # Set default model
        default_model_name = next((name for name, model_id in SUPPORTED_MODELS.items() if model_id == DEFAULT_FULL_MODEL_ID), None)
        if default_model_name: self.model_selector.setCurrentText(default_model_name)
        elif SUPPORTED_MODELS: self.model_selector.setCurrentIndex(0)
        else: self.model_selector.setEnabled(False)
        self.model_selector.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Fixed)
        self.model_selector.setToolTip("Select the LLM used for Orchestrator AND all delegated agents (Code, Web, Custom) for the *next* request.")
        model_layout.addWidget(self.model_selector, 1) # Expand combobox
        left_config_layout.addLayout(model_layout)

        # Custom Agent Selection Row
        custom_agent_layout = QHBoxLayout()
        custom_agent_layout.addWidget(QLabel("Available CUSTOM Delegates (Optional):"))
        self.agent_selector = QListWidget()
        self.agent_selector.setSelectionMode(QListWidget.SelectionMode.MultiSelection) # Allow multiple selections
        self.agent_selector.setMaximumHeight(60) # Limit height
        self.agent_selector.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.agent_selector.setToolTip("Select CUSTOM agents (defined in Manage Agents tab) that the Orchestrator can delegate tasks to via DELEGATE_AGENT (Ctrl+Click or Shift+Click for multiple).\nCore agents (Shell, Code, Web) are always available.")
        custom_agent_layout.addWidget(self.agent_selector, 1) # Expand list widget
        left_config_layout.addLayout(custom_agent_layout)

        left_config_layout.addStretch(1) # Push elements to the top
        top_config_splitter.addWidget(left_config_widget)

        # -- Right side of splitter: Authorized Imports Input --
        right_config_widget = QWidget()
        right_config_layout = QVBoxLayout(right_config_widget)
        right_config_layout.setContentsMargins(0, 0, 0, 0) # Remove layout margins
        right_config_layout.addWidget(QLabel("Authorized Imports for Code Executor:"))
        self.authorized_imports_input = QPlainTextEdit()
        self.authorized_imports_input.setPlaceholderText("Enter allowed Python module names for the Code Executor, one per line (e.g., os, sys, requests, pandas).\nThese will be prepended to generated scripts if provided.")
        self.authorized_imports_input.setToolTip("List Python modules (one per line) that the Code Executor is explicitly allowed to import.\nLeave empty if no specific module authorization is needed for the next request.")
        self.authorized_imports_input.setMaximumHeight(85) # Adjust height as needed
        self.authorized_imports_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        right_config_layout.addWidget(self.authorized_imports_input)
        right_config_layout.addStretch(1) # Push element to the top
        top_config_splitter.addWidget(right_config_widget)

        # Set initial splitter sizes (adjust ratio as desired)
        top_config_splitter.setSizes([350, 250])
        layout.addWidget(top_config_splitter) # Add splitter to main layout

        # --- Model Recommendation Warning ---
        model_warning_label = QLabel("RECOMMENDATION: Use a capable model (like GPT-4o, Claude 3.5 Sonnet) for the Orchestrator for reliable instruction following and delegation.")
        model_warning_label.setWordWrap(True) # Allow text wrapping
        model_warning_label.setStyleSheet("font-style: italic; color: #FFA500;") # Orange warning color
        layout.addWidget(model_warning_label)

        # --- Log Area ---
        layout.addWidget(QLabel("💬 Orchestrator Conversation & Task Execution Log"))
        self.log = QTextEdit(readOnly=True)
        self.log.setPlaceholderText("Orchestrator conversation history, agent actions, and results will appear here...")
        self.log.setAcceptRichText(True) # Enable rich text formatting
        # Optional dark theme styling example
        # self.log.setStyleSheet("QTextEdit { background-color: #282c34; color: white; border: 1px solid grey; }")
        layout.addWidget(self.log, 1) # Log area takes most vertical space

        # --- Input Area ---
        input_layout = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Enter your request for the orchestrator...")
        input_layout.addWidget(self.input, 1) # Input field takes expanding horizontal space

        self.send_btn = QPushButton("Send Request")
        input_layout.addWidget(self.send_btn)

        self.clear_btn = QPushButton("Clear History")
        input_layout.addWidget(self.clear_btn)
        layout.addLayout(input_layout)

        # --- Connect Signals ---
        self.send_btn.clicked.connect(self._dispatch_request)
        self.input.returnPressed.connect(self._dispatch_request) # Allow Enter key submission
        self.clear_btn.clicked.connect(self._clear_history)

    def append(self, text: str):
        """Appends formatted text to the log area, handling basic styling."""
        # Define colors (adjust if needed for theme)
        user_color = "lightblue"
        agent_output_color = "white" # Default for most agent output
        error_color = "red"
        warning_color = "#FFA500" # Orange
        system_color = "gray"
        delegation_color = "lightgreen"
        summary_color = "yellow"
        thinking_color = "lightblue" # Same as user for planning/thinking messages
        web_color = "cyan" # Distinct color for Web Agent

        log_html = "" # Start with empty HTML string

        # Simple prefix-based formatting (can be made more robust)
        # Note: Using os.linesep might not be ideal for HTML, prefer replacing \n with <br>
        cleaned_text = text.replace('\r\n', '\n') # Normalize line endings first

        if text.startswith("👤 You:"):
             # Simple bold for user input
             log_html = f"<b>{cleaned_text}</b>"
        elif text.startswith("🛑") or "Error:" in text or "failed" in text.lower():
             # Error messages in red
             log_html = f"<font color='{error_color}'>{cleaned_text.replace(os.linesep,'<br>')}</font>"
        elif text.startswith("⚠️ Warning:") or text.startswith("Warn:"):
             # Warnings in orange
             log_html = f"<font color='{warning_color}'>{cleaned_text.replace(os.linesep,'<br>')}</font>"
        elif text.startswith("🤖 Orchestrator Answer:"):
             # Direct answers from orchestrator
             content = cleaned_text[len("🤖 Orchestrator Answer:"):]
             log_html = f"<font color='{agent_output_color}'>🤖 <b>Answer:</b><br>{content.strip().replace(os.linesep,'<br>')}</font>"
        elif text.startswith("🤖 Orchestrator decision"):
             # Orchestrator planning messages
             log_html = f"<font color='{thinking_color}'>{cleaned_text.replace(os.linesep,'<br>')}</font>"
        elif text.startswith("🤖 Orchestrator"): # Other general orchestrator messages
             log_html = f"<font color='{thinking_color}'>{cleaned_text.replace(os.linesep,'<br>')}</font>"
        elif text.startswith("✨ Summary") or text.startswith("Summary of Actions"):
             # Summary messages in yellow
             prefix = "✨ Summary of Actions:\n"
             content = cleaned_text
             if cleaned_text.startswith(prefix): content = cleaned_text[len(prefix):]
             log_html = f"<font color='{summary_color}'>✨ <b>Summary:</b><br>{content.strip().replace(os.linesep,'<br>')}</font>"
        elif text.startswith("⌨️") or text.startswith("🐍") or text.startswith("👤➡️"): # Shell, Code, Custom delegation
             log_html = f"<font color='{delegation_color}'>{cleaned_text.replace(os.linesep,'<br>')}</font>" # Green
        elif text.startswith("🌐"): # Web Agent delegation
             log_html = f"<font color='{web_color}'>{cleaned_text.replace(os.linesep,'<br>')}</font>" # Cyan
        elif text.startswith("💻 Requesting"): # System action messages
             log_html = f"<font color='{system_color}'><i>{cleaned_text.replace(os.linesep,'<br>')}</i></font>" # Italic gray
        elif text.startswith("📄"): # Execution Result/Output from delegates
             content = cleaned_text[len("📄"):].strip()
             log_html = f"<font color='{agent_output_color}'>📄 {content.replace(os.linesep,'<br>')}</font>" # White result
        elif text.startswith("---"): # System messages (start/finish/clear etc.)
             log_html = f"<font color='{system_color}'>{cleaned_text.replace(os.linesep,'<br>')}</font>" # Gray
        else:
             # Default to agent output color for unrecognized lines
             log_html = f"<font color='{agent_output_color}'>{cleaned_text.replace(os.linesep,'<br>')}</font>"

        self.log.append(log_html) # Append the formatted HTML
        # Ensure the view scrolls to the bottom
        scrollbar = self.log.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _add_message(self, role: str, content: str):
        """Adds message to internal history list (doesn't affect UI directly)."""
        self.message_history.append({"role": role, "content": content})

    def _populate_agent_selector(self):
        """Populates the list widget with available CUSTOM, non-core agents."""
        self.agent_selector.clear() # Clear existing items
        custom_agent_count = 0
        # Iterate through all agents loaded from the JSON file
        for agent_name in sorted(loaded_agents_data.keys()):
            # Only add agents that are NOT defined as CORE agents
            if agent_name not in CORE_AGENTS:
                agent_prompt = get_runtime_prompt(agent_name) # Get its prompt for tooltip
                item = QListWidgetItem(agent_name)
                # Set tooltip with a truncated prompt for preview
                tooltip_text = agent_prompt[:1000] + ('...' if len(agent_prompt)>1000 else '')
                item.setToolTip(tooltip_text)
                self.agent_selector.addItem(item)
                custom_agent_count += 1
        print(f"Populated custom delegate selector with {custom_agent_count} agents.")

    def _clear_history(self):
        """Clears the conversation log and internal message history."""
        # Prevent clearing if a request is currently processing
        if self.orchestrator_thread and self.orchestrator_thread.isRunning():
             QMessageBox.warning(self, "Action Prohibited", "Cannot clear history while processing a request. Please wait.")
             return

        # Confirm before clearing
        reply = QMessageBox.question(self, "Confirm Clear",
                                     "Are you sure you want to clear the entire conversation history and log?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No) # Default to No

        if reply == QMessageBox.StandardButton.Yes:
             self.message_history.clear() # Clear internal list
             self.log.clear() # Clear UI log display
             self.append("--- History Cleared ---") # Add visual confirmation

    def _dispatch_request(self):
        """Handles sending the user's request to the OrchestratorThread."""
        user_request = self.input.text().strip()
        if not user_request:
            return # Ignore empty request

        # Check if models are available
        if not self.model_selector.isEnabled() or not SUPPORTED_MODELS:
             self.append("🛑 Error: No models configured or available. Cannot process request.")
             return

        # Prevent dispatching a new request if one is already running
        if self.orchestrator_thread and self.orchestrator_thread.isRunning():
             QMessageBox.warning(self, "Busy", "Please wait for the current request to complete before sending a new one.")
             return

        selected_model_display_name = self.model_selector.currentText()
        selected_model_id = SUPPORTED_MODELS.get(selected_model_display_name)
        if not selected_model_id:
            self.append("🛑 Error: Invalid model selected.")
            return

        # Validate API key requirement for the selected model BEFORE starting thread
        selected_api_key: Optional[str] = None
        try:
            selected_api_key = get_api_key_for_model(selected_model_id)
            # Do a dry run of building an agent to trigger API key validation error if needed
            build_agent(model_id=selected_model_id, api_key=selected_api_key, tools=[])
        except ValueError as config_error: # Catch missing key error from build_agent
             self.append(f"🛑 Configuration Error: {config_error}")
             return
        except Exception as validation_error: # Catch other unexpected validation errors
             self.append(f"🛑 Error during model validation: {validation_error}")
             return

        # Get selected CUSTOM delegate agent names from the UI list
        selected_delegate_items = self.agent_selector.selectedItems()
        selected_custom_delegate_names = [item.text() for item in selected_delegate_items]

        # Get Authorized Imports list from the UI input
        auth_imports_text = self.authorized_imports_input.toPlainText().strip()
        # Split by line, remove empty lines, strip whitespace, basic Python identifier validation
        valid_import_pattern = r'^[a-zA-Z_][a-zA-Z0-9_]*$'
        authorized_imports_list = [
            line.strip() for line in auth_imports_text.splitlines()
            if line.strip() and re.fullmatch(valid_import_pattern, line.strip())
        ]
        # Log the imports being used for this request
        print(f"Using Authorized Imports for Code Executor (if delegated): {authorized_imports_list}")


        # --- Update UI State & Start Thread ---
        self.input.clear() # Clear input field
        # Disable controls during processing
        self.send_btn.setEnabled(False)
        self.input.setEnabled(False)
        self.clear_btn.setEnabled(False)
        self.model_selector.setEnabled(False)
        self.agent_selector.setEnabled(False)
        self.authorized_imports_input.setEnabled(False) # Disable imports input too

        # Append user request to UI log immediately
        self.append(f"👤 You: {user_request}")

        # Create and start the orchestrator thread, passing all necessary context
        self.orchestrator_thread = OrchestratorThread(
            request=user_request,
            message_history=self.message_history, # Pass the shared history list
            selected_model_id=selected_model_id,
            selected_api_key=selected_api_key, # Pass the validated key (or None)
            selected_delegate_agents=selected_custom_delegate_names, # Pass selected custom agents
            authorized_imports=authorized_imports_list # Pass the parsed imports list
        )
        # Connect signals from the thread to UI slots
        self.orchestrator_thread.log.connect(self.append) # Connect log signal to UI append method
        self.orchestrator_thread.finished.connect(self._on_orchestrator_finished) # Re-enable UI on finish
        self.orchestrator_thread.finished.connect(self.orchestrator_thread.deleteLater) # Schedule thread object cleanup
        # Start the thread's execution
        self.orchestrator_thread.start()

    def _on_orchestrator_finished(self):
        """Called via signal when the orchestrator thread finishes processing."""
        # Re-enable UI controls
        self.send_btn.setEnabled(True)
        self.input.setEnabled(True)
        self.clear_btn.setEnabled(True)
        self.model_selector.setEnabled(True)
        self.agent_selector.setEnabled(True)
        self.authorized_imports_input.setEnabled(True) # Re-enable imports input

        # Clear the reference to the finished thread
        self.orchestrator_thread = None
        # Optionally, set focus back to input field for convenience
        self.input.setFocus()
        print("Orchestrator thread finished processing and UI re-enabled.")

    def refresh_agent_list(self):
        """Public slot called when agents change in manager tab to update custom delegate list."""
        self.append("--- Refreshing available CUSTOM delegate agent list in Orchestrator tab ---")
        self._populate_agent_selector()

    def cleanup_on_close(self):
        """Called when the main application window is closing."""
        # Check if the orchestrator thread is currently running
        if self.orchestrator_thread and self.orchestrator_thread.isRunning():
             self.append("\n--- Closing application: Attempting to stop active orchestration ---")
             print("Requesting Orchestrator thread to stop...")
             self.orchestrator_thread.stop() # Signal the thread's run loop to stop
             # Wait briefly for the thread to finish gracefully
             if not self.orchestrator_thread.wait(1500): # Wait 1.5 seconds
                 self.append("⚠️ Warning: Orchestrator thread did not terminate gracefully upon closing.")
                 print("Warning: Orchestrator thread unresponsive during shutdown.")
             else:
                  print("Orchestrator thread finished successfully during shutdown.")
             # Clear reference even if it didn't terminate gracefully
             self.orchestrator_thread = None
        else:
            # No thread was running
            print("Orchestrator tab cleanup: No active thread.")
        print("Orchestrator tab cleanup process initiated.")


# --- Agent Manager Tab ---
class AgentManagerTab(QWidget):
    """Tab for managing Core and Custom Agent prompts."""
    # Signal emitted when agents are saved or deleted, to notify other tabs
    agents_changed_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        # Reference the globally loaded agent data dictionary
        self.agents_data_ref = loaded_agents_data
        self._build_ui()
        self._populate_agent_list() # Initial population
        # Select the first agent (usually orchestrator) by default if list is not empty
        if self.agent_list.count() > 0:
             self.agent_list.setCurrentRow(0) # Select the first item initially
        else:
             # This case should not happen if defaults load correctly, but handle defensively
             self._clear_details_for_new(select_none=False)

    def _build_ui(self):
        """Builds the UI elements for the Agent Manager tab."""
        main_layout = QHBoxLayout(self)

        # --- Left Panel: List of agents ---
        left_panel_widget = QWidget()
        left_panel_layout = QVBoxLayout(left_panel_widget)
        left_panel_layout.addWidget(QLabel("Saved Agents (Core & Custom)"))
        self.agent_list = QListWidget()
        self.agent_list.setMinimumWidth(250) # Ensure list is reasonably wide
        self.agent_list.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        # Connect selection change signal to update the details panel
        self.agent_list.currentItemChanged.connect(self._display_agent_details)
        left_panel_layout.addWidget(self.agent_list)

        # --- Right Panel: Agent details editing area ---
        right_panel_widget = QWidget()
        right_panel_layout = QVBoxLayout(right_panel_widget)
        right_panel_layout.addWidget(QLabel("Agent Details"))

        # Agent Name Input
        right_panel_layout.addWidget(QLabel("Name:"))
        self.name_input = QLineEdit()
        # Update placeholder with current core agent names dynamically
        core_names_str = ', '.join(f"'{name}'" for name in CORE_AGENTS)
        self.name_input.setPlaceholderText(f"Enter unique name for CUSTOM agent (Cannot be {core_names_str})")
        right_panel_layout.addWidget(self.name_input)

        # Agent Prompt Input
        right_panel_layout.addWidget(QLabel("System Prompt:"))
        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText("Enter the System Prompt that defines the agent's role, capabilities, instructions, and personality.\nThis prompt is used for Core agents when they execute and for Custom agents when delegated to.")
        self.prompt_input.setMinimumHeight(250) # Ensure sufficient height for prompts
        self.prompt_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding) # Expand vertically and horizontally
        right_panel_layout.addWidget(self.prompt_input, 1) # Prompt area takes expanding vertical space

        # Buttons for actions
        button_layout = QHBoxLayout()
        self.new_button = QPushButton("✨ New Custom Agent")
        self.save_button = QPushButton("💾 Save Changes")
        self.delete_button = QPushButton("🗑️ Delete Custom Agent")

        # Connect button clicks to methods
        self.new_button.clicked.connect(lambda: self._clear_details_for_new(select_none=True)) # Lambda ensures correct call
        self.save_button.clicked.connect(self._save_current_agent)
        self.delete_button.clicked.connect(self._delete_selected_agent)

        # Add buttons to layout
        button_layout.addWidget(self.new_button)
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.delete_button)
        button_layout.addStretch(1) # Push buttons left
        right_panel_layout.addLayout(button_layout)

        # Add panels to main layout
        main_layout.addWidget(left_panel_widget, 1) # Left panel takes 1 part of width
        main_layout.addWidget(right_panel_widget, 3) # Right panel takes 3 parts

    def _save_agents_to_file(self) -> bool:
        """Saves the current state of agents_data_ref dictionary to the JSON file."""
        try:
            # Ensure parent directory exists, create if not
            AGENTS_FILE.parent.mkdir(parents=True, exist_ok=True)
            # Write JSON data with indentation for readability
            with open(AGENTS_FILE, 'w', encoding='utf-8') as file_handle:
                 json.dump(self.agents_data_ref, file_handle, indent=4, ensure_ascii=False)
            print(f"Successfully saved {len(self.agents_data_ref)} agent definition(s) to {AGENTS_FILE}")
            # Emit signal to notify other tabs (like Orchestrator) that agents have changed
            self.agents_changed_signal.emit()
            return True
        except Exception as save_error:
             # Show critical error message box if saving fails
             QMessageBox.critical(self, "Save Error", f"Failed to save agents definition file ({AGENTS_FILE}):\n{save_error}\n\nCheck file permissions and path validity.")
             return False

    def _populate_agent_list(self):
        """Clears and repopulates the agent list from agents_data_ref, applying icons and tooltips."""
        # Disconnect signal temporarily to prevent triggering updates during repopulation
        try:
            self.agent_list.currentItemChanged.disconnect(self._display_agent_details)
        except TypeError:
            pass # Ignore if not connected (e.g., first run)

        # Store the name of the currently selected item to reselect it later
        current_selection_name: Optional[str] = None
        current_item = self.agent_list.currentItem()
        if current_item:
            current_selection_name = current_item.text()

        self.agent_list.clear() # Remove all existing items
        item_to_reselect: Optional[QListWidgetItem] = None # Variable to hold the item to reselect

        core_items: List[QListWidgetItem] = []
        custom_items: List[QListWidgetItem] = []

        # Define icons for core agents using standard Qt pixmaps
        core_icons = {
            CORE_AGENT_ORCHESTRATOR: QStyle.StandardPixmap.SP_ComputerIcon,
            CORE_AGENT_TERMINAL: QStyle.StandardPixmap.SP_FileDialogDetailedView, # Terminal-like icon
            CORE_AGENT_CODE: QStyle.StandardPixmap.SP_FileIcon, # Generic file icon for code
            CORE_AGENT_WEB_SEARCH: QStyle.StandardPixmap.SP_DialogHelpButton, # Help/Info icon for Web Agent
        }
        # Define a default icon for custom agents
        custom_icon_enum = QStyle.StandardPixmap.SP_DialogOkButton # Checkmark/OK icon

        # Sort agent names alphabetically for consistent listing
        sorted_agent_names = sorted(self.agents_data_ref.keys())

        for agent_name in sorted_agent_names:
                item = QListWidgetItem(agent_name)
                # Get the current prompt for the tooltip
                prompt_tooltip = get_runtime_prompt(agent_name)
                # Limit tooltip length for performance and readability
                tooltip_text = prompt_tooltip[:1000] + ('...' if len(prompt_tooltip)>1000 else '')
                item.setToolTip(tooltip_text)

                # Apply specific icons and formatting for Core vs Custom agents
                if agent_name in CORE_AGENTS:
                     # Get the specific icon for this core agent, or a fallback warning icon
                     icon_enum = core_icons.get(agent_name, QStyle.StandardPixmap.SP_MessageBoxWarning)
                     item.setIcon(QIcon(self.style().standardPixmap(icon_enum)))
                     # Optional: Make core items visually distinct (e.g., bold)
                     font = item.font()
                     font.setBold(True)
                     item.setFont(font)
                     core_items.append(item)
                else: # Custom agent
                     item.setIcon(QIcon(self.style().standardPixmap(custom_icon_enum)))
                     custom_items.append(item)

                # Check if this item was the previously selected one
                if agent_name == current_selection_name:
                     item_to_reselect = item

        # Add core agents first (sorted alphabetically), then custom agents (sorted alphabetically)
        for item in core_items:
            self.agent_list.addItem(item)
        # Optional Separator (can be added if desired)
        # if core_items and custom_items:
        #     separator = QListWidgetItem("--- Custom Agents ---")
        #     separator.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable) # Make non-selectable
        #     separator.setForeground(Qt.GlobalColor.gray)
        #     self.agent_list.addItem(separator)
        for item in custom_items:
            self.agent_list.addItem(item)

        # Reconnect the selection changed signal
        self.agent_list.currentItemChanged.connect(self._display_agent_details)

        # Reselect the item that was selected before refresh, or default to first item if none was selected or it was deleted
        if item_to_reselect:
            self.agent_list.setCurrentItem(item_to_reselect)
        elif self.agent_list.count() > 0:
            # If no specific item to reselect, select the first item in the list
            self.agent_list.setCurrentRow(0)
        else:
            # If the list is now empty, clear the details pane
             self._clear_details_for_new(select_none=False) # Don't deselect in list (it's empty)


    def _display_agent_details(self, current: Optional[QListWidgetItem], previous: Optional[QListWidgetItem]):
        """Updates the right panel when an agent is selected in the list."""
        # If selection is cleared (current is None), switch to "New Agent" mode
        if current is None:
             self._clear_details_for_new(select_none=False) # Clear details, don't try to deselect list item
             return

        agent_name = current.text()
        # Fetch agent config from the global dictionary
        if agent_name in self.agents_data_ref:
            agent_config = self.agents_data_ref[agent_name]
            self.name_input.setText(agent_name)
            self.prompt_input.setText(agent_config.get("prompt", "")) # Display current prompt, default empty

            # Determine if the selected agent is a core agent
            is_core_agent = agent_name in CORE_AGENTS

            # Configure UI elements based on whether it's a core or custom agent
            self.name_input.setReadOnly(is_core_agent) # Core agent names cannot be changed
            self.prompt_input.setReadOnly(False) # Allow editing prompts for ALL agents (core and custom)
            self.delete_button.setEnabled(not is_core_agent) # Only allow deleting CUSTOM agents
            self.delete_button.setToolTip("Delete the selected CUSTOM agent." if not is_core_agent else "Core agents cannot be deleted.")
            self.save_button.setEnabled(True) # Always allow saving changes (prompt for core, name/prompt for custom)
            self.save_button.setText("💾 Save Changes") # Set button text for editing an existing agent
            # Set placeholder text hint differently for core agents
            core_names_str = ', '.join(f"'{name}'" for name in CORE_AGENTS)
            if is_core_agent:
                 self.name_input.setPlaceholderText(f"Core agent name (read-only)")
            else:
                 self.name_input.setPlaceholderText(f"Enter unique name for CUSTOM agent (Cannot be {core_names_str})")

        else:
             # This indicates a potential sync issue if an item exists in list but not data
             QMessageBox.warning(self, "Synchronization Error", f"Agent '{agent_name}' selected in list but not found in data. Repopulating list.");
             self._populate_agent_list() # Refresh list to correct inconsistency

    def _clear_details_for_new(self, select_none=True):
        """Clears the right panel to allow creating a new custom agent."""
        # Optionally deselect the item in the list view
        if select_none:
             # Disconnect temporarily to avoid triggering _display_agent_details(None) again
             try:
                 self.agent_list.currentItemChanged.disconnect(self._display_agent_details)
             except TypeError: pass # Ignore if not connected
             self.agent_list.setCurrentItem(None) # Deselect item in list
             # Reconnect signal
             self.agent_list.currentItemChanged.connect(self._display_agent_details)

        # Clear input fields
        self.name_input.clear()
        self.prompt_input.clear()

        # Configure UI for creating a new agent
        self.name_input.setReadOnly(False) # Allow entering name for new agent
        self.prompt_input.setReadOnly(False) # Allow entering prompt
        core_names_str = ', '.join(f"'{name}'" for name in CORE_AGENTS)
        self.name_input.setPlaceholderText(f"Enter unique name for new CUSTOM agent (Cannot be {core_names_str})")
        self.delete_button.setEnabled(False) # Cannot delete a non-existent agent
        self.delete_button.setToolTip("Select an existing custom agent from the list to delete.")
        self.save_button.setEnabled(True) # Enable saving the new agent
        self.save_button.setText("💾 Save New Custom Agent")

        # Set focus to name input for convenience when creating new
        self.name_input.setFocus()

    def _save_current_agent(self):
        """Saves the agent details from the right panel (handles new or existing)."""
        agent_name_from_input = self.name_input.text().strip()
        agent_prompt = self.prompt_input.toPlainText().strip()

        # --- Input Validation ---
        if not agent_name_from_input:
            QMessageBox.warning(self, "Input Error", "Agent name cannot be empty.")
            self.name_input.setFocus()
            return
        if not agent_prompt:
            # Warn but allow saving empty prompt? Or enforce? Let's warn for now.
            QMessageBox.warning(self, "Input Warning", "Agent prompt is empty. Consider adding a descriptive prompt.\nSaving with an empty prompt.")
            # To prevent saving empty prompts, uncomment the next lines:
            # self.prompt_input.setFocus()
            # return
        # ------------------------

        selected_list_item = self.agent_list.currentItem()
        original_agent_name: Optional[str] = None
        if selected_list_item:
            original_agent_name = selected_list_item.text()

        # Determine the save scenario
        is_editing_existing_core = original_agent_name is not None and original_agent_name in CORE_AGENTS
        is_editing_existing_custom = original_agent_name is not None and original_agent_name not in CORE_AGENTS
        is_renaming_custom = is_editing_existing_custom and agent_name_from_input != original_agent_name
        is_creating_new = original_agent_name is None # If nothing was selected, it's a new agent

        agent_key_to_save: str = ""
        action_description: str = ""

        if is_editing_existing_core:
            # Only the prompt can be saved for core agents
            agent_key_to_save = original_agent_name
            if agent_name_from_input != original_agent_name: # Should be prevented by read-only field
                 QMessageBox.critical(self, "Internal Error", "Attempted to rename a core agent. This should not happen.")
                 return
            action_description = f"updated prompt for core agent '{agent_key_to_save}'"
            self.agents_data_ref[agent_key_to_save] = {"prompt": agent_prompt}

        elif is_editing_existing_custom and not is_renaming_custom:
            # Editing an existing custom agent, name hasn't changed
            agent_key_to_save = original_agent_name
            action_description = f"updated custom agent '{agent_key_to_save}'"
            self.agents_data_ref[agent_key_to_save] = {"prompt": agent_prompt}

        elif is_renaming_custom:
             # Renaming an existing custom agent
             new_agent_name = agent_name_from_input
             old_agent_name = original_agent_name

             # Validate new name
             if new_agent_name in CORE_AGENTS:
                 QMessageBox.warning(self, "Input Error", f"Cannot rename custom agent to reserved core name '{new_agent_name}'. Please choose a different name.")
                 self.name_input.setFocus(); self.name_input.selectAll(); return
             if new_agent_name in self.agents_data_ref:
                 QMessageBox.warning(self, "Input Error", f"Another agent with the name '{new_agent_name}' already exists. Please choose a unique name.");
                 self.name_input.setFocus(); self.name_input.selectAll(); return

             # Perform rename: Add new entry, remove old entry
             print(f"Renaming custom agent '{old_agent_name}' to '{new_agent_name}'")
             self.agents_data_ref[new_agent_name] = {"prompt": agent_prompt}
             del self.agents_data_ref[old_agent_name]
             agent_key_to_save = new_agent_name # Use the new name for re-selection later
             action_description = f"renamed custom agent from '{old_agent_name}' to '{new_agent_name}'"

        elif is_creating_new:
             # Creating a New Custom Agent
             agent_key_to_save = agent_name_from_input # Use the name from the input field

             # Validate new name
             if agent_key_to_save in CORE_AGENTS:
                  QMessageBox.warning(self, "Input Error", f"Cannot create custom agent with reserved core name '{agent_key_to_save}'. Please choose a different name.")
                  self.name_input.setFocus(); self.name_input.selectAll(); return
             if agent_key_to_save in self.agents_data_ref:
                  # This check handles the case where user types an existing custom agent name while "New Agent" is active
                  QMessageBox.warning(self, "Input Error", f"A custom agent with the name '{agent_key_to_save}' already exists. Please choose a unique name or select the existing agent from the list to edit.")
                  self.name_input.setFocus(); self.name_input.selectAll(); return

             action_description = f"created new custom agent '{agent_key_to_save}'"
             self.agents_data_ref[agent_key_to_save] = {"prompt": agent_prompt}

        else:
             # Should not happen with the logic above, but as a fallback
             QMessageBox.critical(self, "Internal Error", "Could not determine save state (new vs edit vs rename). Aborting save.")
             return

        # --- Save to file and Refresh UI ---
        print(f"Attempting to save action: {action_description}")
        if self._save_agents_to_file():
             # Save successful, refresh the list
             self._populate_agent_list()
             # Try to re-select the saved/renamed agent using the final key
             items = self.agent_list.findItems(agent_key_to_save, Qt.MatchFlag.MatchExactly)
             if items:
                 self.agent_list.setCurrentItem(items[0]) # Reselect the saved item
             else:
                 # If the item wasn't found after repopulating (shouldn't happen if save was successful),
                 # default to selecting the first item or clearing details.
                 print(f"Warning: Could not find item '{agent_key_to_save}' in list after saving. Selecting first item.")
                 if self.agent_list.count() > 0:
                     self.agent_list.setCurrentRow(0)
                 else:
                     self._clear_details_for_new(select_none=False)
             print(f"Successfully {action_description} and saved to file.")
             # Optional: Show success message box
             # QMessageBox.information(self, "Save Successful", f"Agent '{agent_key_to_save}' {action_description.split()[0]} successfully.")

    def _delete_selected_agent(self):
        """Deletes the currently selected CUSTOM agent after confirmation."""
        current_item = self.agent_list.currentItem()
        if current_item is None:
            QMessageBox.warning(self, "Selection Error", "No agent selected to delete.")
            return

        agent_name_to_delete = current_item.text()

        # Prevent deleting core agents
        if agent_name_to_delete in CORE_AGENTS:
            QMessageBox.warning(self, "Delete Error", f"Core agent '{agent_name_to_delete}' cannot be deleted.")
            return

        # Confirmation dialog
        reply = QMessageBox.question(self, "Confirm Delete",
                                     f"Are you sure you want to permanently delete the custom agent '{agent_name_to_delete}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No) # Default to No

        if reply == QMessageBox.StandardButton.Yes:
            # Check if agent exists in the dictionary before deleting
            if agent_name_to_delete in self.agents_data_ref:
                print(f"Deleting custom agent: '{agent_name_to_delete}'")
                del self.agents_data_ref[agent_name_to_delete] # Remove from dictionary

                # Save changes to file
                if self._save_agents_to_file():
                     # Save successful, refresh the list
                     self._populate_agent_list()
                     # After deletion, select the first item or clear details if the list becomes empty
                     if self.agent_list.count() > 0:
                         self.agent_list.setCurrentRow(0)
                     else:
                         # List is now empty, clear the details panel
                         self._clear_details_for_new(select_none=False)
                     print(f"Custom agent '{agent_name_to_delete}' deleted successfully.")
                     QMessageBox.information(self, "Delete Successful", f"Custom agent '{agent_name_to_delete}' has been deleted.")
                # else: Save failed, error message shown by _save_agents_to_file
            else:
                # Agent existed in list but not in data? Sync error.
                QMessageBox.warning(self, "Synchronization Error", f"Could not find agent '{agent_name_to_delete}' in internal data to delete. Refreshing list.");
                self._populate_agent_list() # Refresh list to fix inconsistency

    def cleanup_on_close(self):
        """Performs any necessary cleanup when the application closes."""
        # No background processes or resources specific to this tab to clean up
        print("Agent manager tab cleanup complete (no actions needed).")
        pass


# --- Main Window ---
class MainWindow(QMainWindow):
     """Main application window containing the tabs."""
     def __init__(self):
        super().__init__()
        self.setWindowTitle("SmolAgents AI Terminal (UV+Web)") # Updated title
        self.resize(1400, 900) # Adjust default size if needed

        # Create the tab widget
        self.tabs = QTabWidget()

        # Create instances of the tab widgets
        self.orchestrator_tab = OrchestratorTab()
        self.terminal_tab = TerminalTab() # Direct shell access tab
        self.agent_manager_tab = AgentManagerTab()

        # Connect the signal from AgentManager (when agents saved/deleted)
        # to Orchestrator's slot to refresh its custom agent list dropdown
        self.agent_manager_tab.agents_changed_signal.connect(self.orchestrator_tab.refresh_agent_list)

        # Add tabs to the QTabWidget with icons and descriptive names
        # Using standard Qt icons (can be replaced with custom QIcon objects if desired)
        self.tabs.insertTab(0, self.orchestrator_tab, QIcon.fromTheme("preferences-system", QIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_ComputerIcon))), "💬 Orchestrator") # Fallback icon
        self.tabs.insertTab(1, self.terminal_tab, QIcon.fromTheme("utilities-terminal", QIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_FileDialogDetailedView))), "⌨️ Direct Shell")
        self.tabs.insertTab(2, self.agent_manager_tab, QIcon.fromTheme("preferences-other", QIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_DialogCancelButton))), "⚙️ Manage Agents")

        # Set the initial active tab
        self.tabs.setCurrentIndex(0) # Start on Orchestrator tab
        # Set the tab widget as the central widget of the main window
        self.setCentralWidget(self.tabs)

     def closeEvent(self, event):
        """Handles the window closing event to ensure graceful shutdown."""
        print("Close event triggered for main window...")
        # Ask for confirmation before closing
        reply = QMessageBox.question(self, 'Confirm Exit',
                                     'Are you sure you want to exit the AI Terminal?',
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No) # Default to No

        if reply == QMessageBox.StandardButton.Yes:
            print("Proceeding with application shutdown...")
            # Trigger cleanup methods for tabs that might have running threads or resources
            self.orchestrator_tab.cleanup_on_close()
            self.terminal_tab.cleanup_on_close()
            self.agent_manager_tab.cleanup_on_close() # Call even if no threads, for consistency
            print("Tab cleanup routines initiated. Exiting application.")
            event.accept() # Allow the window to close
        else:
            # User cancelled the exit
            print("Application shutdown cancelled by user.")
            event.ignore() # Prevent the window from closing


# --- Main Execution Block ---
def main():
    """Sets up the application and runs the main event loop."""
    # --- Global Exception Handler ---
    # Catches unhandled exceptions anywhere in the application
    def global_exception_hook(exception_type, exception_value, exception_traceback):
        """Handles uncaught exceptions by logging and showing a message box."""
        traceback_details = "".join(traceback.format_exception(exception_type, exception_value, exception_traceback))
        error_message = f"Unhandled Application Exception!\n\nType: {exception_type.__name__}\nValue: {exception_value}\n\nTraceback:\n{traceback_details}"
        print(error_message, file=sys.stderr) # Print detailed error to console

        # Attempt to show a graphical message box (might fail if GUI itself is broken)
        try:
            # Get existing app instance if possible, otherwise create temporary one
            app_instance = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(None, "Unhandled Application Error",
                                 f"A critical error occurred:\n\n{exception_type.__name__}: {exception_value}\n\n"
                                 f"Please check the console output for detailed traceback.\nApplication will now exit.")
        except Exception as message_box_error:
            print(f"Error displaying the graphical error message dialog: {message_box_error}", file=sys.stderr)

        # Exit forcefully on unhandled exceptions to prevent undefined state
        sys.exit(1)

    # Set the global exception hook
    sys.excepthook = global_exception_hook
    # -----------------------------

    # Create the QApplication instance
    app = QApplication(sys.argv)

    # --- Pre-launch Checks ---
    # Check essential API Keys
    missing_keys = []
    if not OPENAI_API_KEY: missing_keys.append("OPENAI_API_KEY (for GPT models)")
    if not ANTHROPIC_API_KEY: missing_keys.append("ANTHROPIC_API_KEY (for Claude models)")
    if not GEMINI_API_KEY: missing_keys.append("GEMINI_API_KEY (for Gemini models)")
    # Add checks for Groq, Deepseek if considered essential
    if missing_keys:
        QMessageBox.warning(None, "Missing API Keys",
                            "The following potentially essential API keys are not found in your environment (.env file or system variables).\nSome models may not function without them:\n\n- " + "\n- ".join(missing_keys) +
                            "\n\nPlease set them and restart the application for full functionality.")

    # Check UV status
    if not UV_INSTALLED_GLOBALLY:
        QMessageBox.information(None, "UV Package Manager Check",
                                "The 'uv' package manager was not found globally.\nThe application will attempt to install it using pip when the Code Executor needs to install dependencies.\nThis may take a moment on the first code execution requiring dependencies.")
    else:
         # Attempt to get the path again just for the startup message
         uv_path_msg = find_or_install_uv() or "Path could not be determined"
         print(f"UV package manager found globally. Path used: {uv_path_msg}")

    # Check Web Agent critical libraries
    if not REQUESTS_INSTALLED_GLOBALLY or not MARKDOWNIFY_INSTALLED_GLOBALLY:
         QMessageBox.critical(None, "Missing Dependencies Error",
                              "The 'requests' and 'markdownify' libraries are essential for the Web Agent to function.\n\n"
                              f"Please install them in your Python environment ('{sys.executable}') using:\n"
                              f"pip install requests markdownify\n\nApplication will now exit.")
         sys.exit("Missing required dependencies for Web Agent.")
    # -------------------------

    # Create and show the main window
    main_window = MainWindow()
    main_window.show()

    # Start the Qt event loop
    sys.exit(app.exec())


# --- Script Entry Point ---
if __name__=="__main__":
    # Print startup banner and diagnostics
    print("--- SmolAgents AI Terminal (UV+Web, No Helium) ---")
    print(f"Python Executable: {sys.executable}")
    print(f"Current Working Directory: {os.getcwd()}")
    print(f"Loading .env file: {'Successful' if load_dotenv() else 'Not found or failed to load'}")

    # Display status of loaded keys
    key_statuses = [
        f"OpenAI: {'SET' if OPENAI_API_KEY else 'MISSING'}",
        f"Anthropic: {'SET' if ANTHROPIC_API_KEY else 'MISSING'}",
        f"Google AI: {'SET' if GEMINI_API_KEY else 'MISSING'}",
        f"Groq: {'SET' if GROQ_API_KEY else 'MISSING'}",
        f"Deepseek: {'SET' if DEEPSEEK_API_KEY else 'MISSING'}",
    ]
    print(f"API Key Status -> {', '.join(key_statuses)}")
    print(f"Agent Definitions File Path: {AGENTS_FILE.resolve()}")

    # Show status for dependency checks
    print(f"Requests Library Found Globally: {REQUESTS_INSTALLED_GLOBALLY}")
    print(f"Markdownify Library Found Globally: {MARKDOWNIFY_INSTALLED_GLOBALLY}")
    print(f"UV Package Manager Found Globally: {UV_INSTALLED_GLOBALLY}")
    print("-" * 60)
    print("Agent Loading Info: Warnings about core agent prompts differing from code")
    print("                  defaults are normal after code updates and indicate successful syncing.")
    print("-" * 60)
    print("WARNING: Less capable models (e.g., mini, 8b, preview) may struggle to")
    print("         reliably follow complex instructions or use tools, especially")
    print("         in the Orchestrator or composite Web Agent roles.")
    print("RECOMMENDATION: Use a powerful model (GPT-4o, Claude 3.5 Sonnet, etc.)")
    print("                for the Orchestrator and Web Agent for best results.")
    print("-" * 60)

    # Run the main application function
    main()