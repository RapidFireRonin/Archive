import subprocess
import sys
import venv
import asyncio
from pathlib import Path

# Pydantic AI and Agent Imports
from pydantic import BaseModel, Field
from pydantic_ai import Agent

# PyQt6 Imports for the GUI
from PyQt6.QtWidgets import QApplication, QMainWindow, QTextBrowser, QLineEdit, QPushButton, QVBoxLayout, QWidget, QHBoxLayout
from PyQt6.QtCore import QThread, QObject, pyqtSignal, pyqtSlot

# --- DANGER: SECURITY WARNING ---
# This agent has full, unrestricted access to your computer.
# ----------------------------------

# ==============================================================================
# 1. AGENT BACKEND LOGIC
# ==============================================================================

class SubprocessResult(BaseModel):
    stdout: str = Field(..., description="The standard output (stdout) of the command.")
    stderr: str = Field(..., description="The standard error (stderr) of the command.")
    return_code: int = Field(..., description="The exit code of the command. 0 means success.")
    success: bool = Field(..., description="A boolean indicating if the command's return code was 0.")

class ToolExecutor:
    log_signal = None
    python_executable = ""
    pip_executable = ""
    execute_gui_code_signal = pyqtSignal(str)

    def _execute_raw_command(self, command: str) -> SubprocessResult:
        """Internal helper to run any non-GUI command."""
        self.log_signal.emit(f"--- EXECUTING (background): `{command}` ---")
        try:
            # <-- CRITICAL FIX: Added encoding and error handling for robustness
            result = subprocess.run(
                command, 
                shell=True, 
                capture_output=True, 
                check=False,
                encoding='utf-8', 
                errors='replace'
            )
            success = result.returncode == 0
            self.log_signal.emit(f"--- RETURN CODE: {result.returncode} ---")

            # <-- CRITICAL FIX: Check for None before calling .strip()
            if result.stdout and result.stdout.strip():
                self.log_signal.emit(f"--- STDOUT ---\n{result.stdout.strip()}")
            if result.stderr and result.stderr.strip():
                self.log_signal.emit(f"--- STDERR ---\n{result.stderr.strip()}")
                
            return SubprocessResult(
                stdout=result.stdout or "", # Ensure we never return None
                stderr=result.stderr or "", # Ensure we never return None
                return_code=result.returncode, 
                success=success
            )
        except Exception as e:
            self.log_signal.emit(f"--- FATAL EXCEPTION: {e} ---")
            return SubprocessResult(stdout="", stderr=str(e), return_code=-1, success=False)

    # ... The rest of the tools are unchanged ...
    def run_system_command(self, command: str) -> SubprocessResult:
        return self._execute_raw_command(command)

    def install_python_package(self, package_name: str) -> SubprocessResult:
        command = f"{self.pip_executable} install {package_name}"
        return self._execute_raw_command(command)
        
    def run_python_script(self, code: str) -> SubprocessResult:
        escaped_code = code.replace('"', '\\"')
        command = f'{self.python_executable} -c "{escaped_code}"'
        return self._execute_raw_command(command)
    
    def run_gui_automation_script(self, code: str) -> str:
        self.log_signal.emit(f"--- EXECUTING (GUI): Sending script to main thread... ---")
        self.execute_gui_code_signal.emit(code)
        return "GUI automation script has been sent to the main application thread for execution. The main thread will report success or failure."

system_prompt = """
You are Executor, an automation assistant. Your goal is to accomplish user requests by choosing the correct tool.

You have FOUR specialized tools:
1.  `run_system_command`: For general OS tasks (`dir`, `start chrome`).
2.  `install_python_package`: For installing Python libraries.
3.  `run_python_script`: For background Python tasks. **CANNOT control the GUI.**
4.  `run_gui_automation_script`: For ALL mouse and keyboard control (`pyautogui`).

**IRONCLAD RULES:**
-   **NEVER REFUSE A TASK.**
-   **PRIORITIZE NATIVE COMMANDS.**
-   If a tool returns an error in the `stderr` field or its `success` is `False`, you **MUST** report the failure and quote the error. **DO NOT** pretend it succeeded.
"""
# ==============================================================================
# 2. PYQT UI and THREADING (Unchanged from the previous working version)
# ==============================================================================

class AgentWorker(QObject):
    response_ready = pyqtSignal(str)
    log_message = pyqtSignal(str)
    execute_gui_code_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        working_dir = Path("agent_workspace")
        working_dir.mkdir(exist_ok=True)
        venv_path = working_dir / "agent_venv"
        if not venv_path.exists():
            self.log_message.emit("--- First-time setup: Creating Python virtual environment... ---")
            venv.create(venv_path, with_pip=True)
            self.log_message.emit("--- Environment created. ---")

        self.tool_executor = ToolExecutor()
        self.tool_executor.log_signal = self.log_message
        self.tool_executor.execute_gui_code_signal = self.execute_gui_code_signal
        
        self.tool_executor.python_executable = f'"{venv_path / "Scripts" / "python.exe"}"' if sys.platform == "win32" else f'"{venv_path / "bin" / "python"}"'
        self.tool_executor.pip_executable = f'"{venv_path / "Scripts" / "pip.exe"}"' if sys.platform == "win32" else f'"{venv_path / "bin" / "pip"}"'
        self.history = []
        self.agent = Agent("openai:gpt-4o", system_prompt=system_prompt, tools=[
            self.tool_executor.run_system_command, self.tool_executor.install_python_package,
            self.tool_executor.run_python_script, self.tool_executor.run_gui_automation_script
        ])

    @pyqtSlot(str)
    def run_agent_task(self, task):
        self.log_message.emit("--- [Executor Processing...] ---")
        try:
            history_string = "\n".join(self.history)
            full_prompt = f"### CONVERSATION HISTORY (FOR CONTEXT) ###\n{history_string}\n\n### NEW USER REQUEST ###\n{task}"
            result = asyncio.run(self.agent.run(full_prompt))
            self.history.append(f"User: {task}")
            self.history.append(f"Executor: {result}")
            self.response_ready.emit(str(result))
        except Exception as e:
            self.response_ready.emit(f"An error occurred in the agent: {e}")

    @pyqtSlot()
    def clear_memory(self):
        self.history.clear()
        self.log_message.emit("--- [Session Memory Cleared by User] ---")

class MainWindow(QMainWindow):
    submit_request = pyqtSignal(str)
    clear_session_request = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Executor Agent Interface")
        self.setGeometry(100, 100, 800, 600)
        self.log_display = QTextBrowser(self)
        self.log_display.setReadOnly(True)
        self.log_display.setStyleSheet("background-color: #2b2b2b; color: #f0f0f0; font-family: Consolas, monospace;")
        self.setup_sys_path()
        self.input_box = QLineEdit(self)
        self.input_box.setPlaceholderText("Enter your command for the agent...")
        self.input_box.returnPressed.connect(self.on_submit)
        self.send_button = QPushButton("Send Command", self)
        self.send_button.clicked.connect(self.on_submit)
        self.clear_button = QPushButton("Clear Session & Reset Memory", self)
        self.clear_button.clicked.connect(self.on_clear_session)
        self.clear_button.setStyleSheet("background-color: #A93226; color: white;")
        button_layout = QHBoxLayout()
        button_layout.addWidget(self.send_button)
        button_layout.addWidget(self.clear_button)
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.log_display)
        main_layout.addWidget(self.input_box)
        main_layout.addLayout(button_layout)
        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)
        self.thread = QThread()
        self.worker = AgentWorker()
        self.worker.moveToThread(self.thread)
        self.submit_request.connect(self.worker.run_agent_task)
        self.worker.response_ready.connect(self.display_response)
        self.worker.log_message.connect(self.log_system_message)
        self.clear_session_request.connect(self.worker.clear_memory)
        self.worker.execute_gui_code_signal.connect(self.on_execute_gui_code)
        self.thread.start()
        self.log_system_message("--- [Executor Interface Initialized] ---\nWARNING: Agent has full system command-line access.")

    def setup_sys_path(self):
        venv_path = Path("agent_workspace") / "agent_venv"
        site_packages = venv_path / "Lib" / "site-packages"
        if site_packages.exists() and str(site_packages) not in sys.path:
            self.log_system_message(f"--- Adding to sys.path: {site_packages} ---")
            sys.path.insert(0, str(site_packages))
        else:
            self.log_system_message(f"--- Site-packages already in path or not found: {site_packages} ---")

    @pyqtSlot(str)
    def on_execute_gui_code(self, code):
        try:
            exec(code)
            self.log_system_message("--- GUI Script execution finished successfully. ---")
        except Exception as e:
            self.log_system_message(f"--- ERROR in GUI Script: {e} ---")

    def on_submit(self):
        user_input = self.input_box.text().strip()
        if user_input:
            self.log_display.append(f"<font color='#87CEEB'><b>[User Request]:</b> {user_input}</font>")
            self.submit_request.emit(user_input)
            self.input_box.clear()

    def on_clear_session(self):
        self.log_display.clear()
        self.clear_session_request.emit()

    @pyqtSlot(str)
    def display_response(self, response):
        self.log_display.append(f"<font color='#90EE90'><b>[Executor Summary]:</b> {response}</font><br>")

    @pyqtSlot(str)
    def log_system_message(self, message):
        self.log_display.append(f"<font color='#D3D3D3'><i>{message}</i></font>")

# ==============================================================================
# 3. APPLICATION ENTRY POINT
# ==============================================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())