# pydantic_mcp_agent_qt.py
import sys
import asyncio
import pathlib
import os
import json
from typing import Dict, Any, List, Optional, Union
import traceback
import logging

# --- Third-party imports ---
try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QComboBox, QPushButton, QTextEdit, QLineEdit, QLabel, QStatusBar,
        QSizePolicy, QProgressBar, QMessageBox, QPlainTextEdit, QDialog,
        QTextBrowser
    )
    from PyQt6.QtCore import pyqtSignal, pyqtSlot, QObject, Qt, QThread, QMetaObject, Q_ARG, QTimer
    from PyQt6.QtGui import (
        QTextCursor, QColor, QPalette, QFont, QTextCharFormat, QTextDocument,
        QIcon
    )
except ImportError as e:
    print(f"CRITICAL ERROR: PyQt6 not found. Please install it: pip install PyQt6", file=sys.stderr)
    print(f"Details: {e}", file=sys.stderr)
    sys.exit(1)

try:
    import qasync
except ImportError as e:
    print(f"CRITICAL ERROR: qasync not found. Please install it: pip install qasync", file=sys.stderr)
    print(f"Details: {e}", file=sys.stderr)
    sys.exit(1)

try:
    from dotenv import load_dotenv
except ImportError as e:
    print(f"CRITICAL ERROR: python-dotenv not found. Please install it: pip install python-dotenv", file=sys.stderr)
    print(f"Details: {e}", file=sys.stderr)
    sys.exit(1)

# --- Project imports ---
try:
    # Imports known to work
    from pydantic_ai import Agent
    from pydantic_ai.models.openai import OpenAIModel
    # Import the result type if it exists, otherwise handle hasattr/isinstance
    try:
        from pydantic_ai.agent import AgentRunResult
    except ImportError:
        AgentRunResult = None # Define as None if not found, handle below

    import mcp_client # Use the provided mcp_client.py
except ImportError as e:
    print(f"CRITICAL IMPORT ERROR: Failed to import pydantic_ai or mcp_client.", file=sys.stderr)
    print("Please ensure 'pydantic-ai' is installed and mcp_client.py is in the Python path.", file=sys.stderr)
    print(f"Specific Error: {e}", file=sys.stderr)
    print(traceback.format_exc(), file=sys.stderr)
    sys.exit(1)

# --- Configuration ---
BASE_DIR = pathlib.Path(__file__).parent.resolve()
AGENTS_CONFIG_PATH = BASE_DIR / "agents_config.json"
MCP_CONFIG_PATH = BASE_DIR / "mcp_config.json"
LOG_LEVEL = logging.INFO

# --- Setup Logging ---
logging.basicConfig(level=LOG_LEVEL, format='%(asctime)s - %(levelname)s - %(name)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Worker Object for Background Tasks ---
class AgentWorker(QObject):
    """
    Handles potentially blocking setup or simple logic in a worker thread.
    Schedules the actual async tasks (like network calls) back onto the main event loop.
    """
    agent_initialized = pyqtSignal(object, list)
    initialization_failed = pyqtSignal(str)
    mcp_tools_fetched = pyqtSignal(list)
    message_processed = pyqtSignal(dict)
    processing_error = pyqtSignal(str)
    status_update = pyqtSignal(str)

    def __init__(self, agent_config, mcp_client_instance, main_event_loop):
        super().__init__()
        self.agent_config = agent_config
        self.mcp_client = mcp_client_instance
        self._main_loop: asyncio.AbstractEventLoop = main_event_loop
        self._agent: Optional[Agent] = None
        self._tools: List[Any] = []

    @pyqtSlot()
    def run_initialization_task(self):
        """
        Runs in the worker thread. Schedules the async initialization
        task creation back onto the main thread's event loop.
        """
        if not self._main_loop:
            logger.error("Worker: Main event loop not provided during initialization.")
            self.initialization_failed.emit("Internal Error: Main loop missing for worker.")
            return

        logger.info("Worker: Scheduling async initialization task creation on main loop...")
        try:
            self._main_loop.call_soon_threadsafe(
                asyncio.create_task,
                self.initialize_agent_and_mcp()
            )
        except Exception as e:
            logger.exception("Worker: Failed to schedule initialization task via call_soon_threadsafe.")
            self.initialization_failed.emit(f"Internal Error: Failed to schedule init task ({e})")

    async def initialize_agent_and_mcp(self):
        """Initializes MCP servers, fetches tools, and creates the Pydantic AI Agent."""
        logger.info("MainLoop: Starting async initialization...")
        try:
            self.status_update.emit("Initializing MCP client functions...")
            logger.info("MainLoop: Attempting to initialize MCP client functions (servers/tools)...")

            # --- MCP Initialization ---
            mcp_server_ids = self.agent_config.get("mcp_servers", [])
            agent_name = self.agent_config.get("name", "Unknown")
            self._tools = [] # Reset tools for this agent
            if not mcp_server_ids:
                 # **IMPORTANT**: This warning means tools *will not* be loaded. Fix agents_config.json!
                 logger.warning(f"MainLoop: Agent '{agent_name}' has no 'mcp_servers' defined in config. No tools will be loaded.")
            else:
                logger.info(f"MainLoop: Initializing MCP servers for agent '{agent_name}': {mcp_server_ids}")
                self.status_update.emit(f"Starting MCP servers: {', '.join(mcp_server_ids)}...")
                try:
                    # Assuming mcp_client manages its state and can be re-initialized/started
                    self.mcp_client.load_servers(MCP_CONFIG_PATH, enabled_servers=mcp_server_ids)
                    self._tools = await self.mcp_client.start()
                    logger.info(f"MainLoop: MCPClient start completed for agent '{agent_name}'.")

                except Exception as mcp_e:
                    logger.exception(f"MainLoop: Error during MCPClient load/start for agent '{agent_name}'.")
                    self._tools = []
                    raise RuntimeError(f"Failed to setup MCP servers/tools for '{agent_name}': {mcp_e}") from mcp_e

                self.status_update.emit(f"Fetched {len(self._tools)} tool(s) from MCP.")
                tool_names = [getattr(t, '__name__', repr(t)) for t in self._tools]
                logger.info(f"MainLoop: Successfully fetched {len(self._tools)} tools: {tool_names}")

            self.mcp_tools_fetched.emit(self._tools)

            # --- Agent Initialization ---
            logger.info("MainLoop: Initializing Pydantic AI Agent...")
            self.status_update.emit("Initializing Pydantic AI Agent...")
            model_name = self.agent_config.get("model", "gpt-4o-mini")
            system_prompt = self.agent_config.get("system_prompt", None)
            logger.info(f"MainLoop: Using model name '{model_name}' for agent '{agent_name}'.")

            # Pass model name positionally to OpenAIModel
            self._agent = Agent(
                model=OpenAIModel(model_name),
                system_prompt=system_prompt,
                tools=self._tools, # Pass potentially empty list of tools
                # **ADDITIONAL AGENT PARAMS (Potentially needed for history)**
                # Check pydantic-ai Agent docs for memory/history options
                # Example (hypothetical): memory=True, or chat_history_type=...
            )
            logger.info(f"MainLoop: Pydantic AI Agent initialized with model '{model_name}' and {len(self._tools)} tools.")
            self.status_update.emit(f"Agent '{agent_name}' ready.")
            self.agent_initialized.emit(self._agent, self._tools)
            logger.info("MainLoop: agent_initialized signal emitted.")

        except Exception as e:
            failed_agent_name = self.agent_config.get("name", "Unknown")
            error_msg = f"Agent '{failed_agent_name}': Failed during async initialization: {e}"
            logger.exception(f"Async initialization failed for agent '{failed_agent_name}'.")
            self.initialization_failed.emit(error_msg)
            self._agent = None
            self._tools = []
        logger.info("MainLoop: Async initialization finished.")


    @pyqtSlot(str, list)
    def run_process_message_task(self, user_input: str, history: list):
        """
        Runs in the worker thread. Schedules the async message processing
        task creation back onto the main thread's event loop.
        """
        if not self._main_loop:
             logger.error("Worker: Main event loop not provided for message processing.")
             self.processing_error.emit("Internal Error: Main loop missing for worker.")
             return

        logger.info("Worker: Scheduling async message processing task creation on main loop...")
        try:
            # Pass history along when creating the task
            self._main_loop.call_soon_threadsafe(
                asyncio.create_task,
                self.process_message(user_input, history) # Pass history here
            )
        except Exception as e:
            logger.exception("Worker: Failed to schedule message processing task via call_soon_threadsafe.")
            self.processing_error.emit(f"Internal Error: Failed to schedule processing task ({e})")

    async def process_message(self, user_input: str, history: list):
        """Processes a user message using the initialized agent."""
        logger.info("MainLoop: Starting async message processing...")
        if not self._agent:
            logger.warning("MainLoop: process_message called but agent is not initialized.")
            self.processing_error.emit("Agent is not initialized.")
            return

        try:
            self.status_update.emit("Agent processing...")
            # Log history being passed (optional, can be verbose)
            logger.debug(f"MainLoop: Sending to agent: '{user_input}' with history (len {len(history)}): {history}")

            # --- Agent Interaction (Network Call) ---
            response = None
            # **MODIFIED**: Pass history argument to run/arun if available
            # Check Agent documentation for the exact keyword/method signature for history
            agent_kwargs = {"history": history} # Assuming 'history' keyword

            if hasattr(self._agent, 'arun'):
                logger.debug("MainLoop: Using agent.arun()")
                # Check if arun accepts history
                sig_arun = inspect.signature(self._agent.arun)
                if "history" in sig_arun.parameters:
                    response = await self._agent.arun(user_input, **agent_kwargs)
                else:
                    logger.warning("MainLoop: agent.arun() does not accept 'history' argument.")
                    response = await self._agent.arun(user_input) # Call without history
            elif hasattr(self._agent, 'run'):
                 logger.info("MainLoop: Agent does not have .arun(), attempting await agent.run()")
                 # Check if run accepts history
                 # Note: Inspecting sync methods that might be wrapped can be tricky
                 try:
                      sig_run = inspect.signature(self._agent.run)
                      if "history" in sig_run.parameters:
                           response = await self._agent.run(user_input, **agent_kwargs)
                      else:
                           logger.warning("MainLoop: agent.run() does not accept 'history' argument.")
                           response = await self._agent.run(user_input) # Call without history
                 except ValueError: # Handle cases where signature cannot be determined (e.g., C extensions)
                      logger.warning("MainLoop: Could not inspect agent.run() signature, attempting call with history.")
                      try:
                          response = await self._agent.run(user_input, **agent_kwargs)
                      except TypeError:
                           logger.warning("MainLoop: agent.run() call failed with history, retrying without.")
                           response = await self._agent.run(user_input) # Fallback call without history

            else:
                 logger.error("MainLoop: Agent object has neither .arun() nor .run() method.")
                 raise AttributeError("Agent object has no suitable method like .arun() or .run()")

            logger.debug(f"MainLoop: Agent raw response type: {type(response)}")

            # --- CORRECTED: Handle AgentRunResult ---
            assistant_content = "[Agent returned no response]" # Default
            if AgentRunResult and isinstance(response, AgentRunResult):
                logger.info("MainLoop: Processing AgentRunResult.")
                if hasattr(response, 'data') and response.data is not None:
                    assistant_content = str(response.data)
                else:
                    logger.warning("MainLoop: AgentRunResult has no 'data' attribute or data is None.")
            elif isinstance(response, str):
                 assistant_content = response
            elif response is not None:
                 logger.warning(f"MainLoop: Agent returned unexpected type {type(response)}, converting to string.")
                 assistant_content = str(response)
            else: # response is None
                 logger.warning("MainLoop: Agent returned None response.")


            logger.info(f"MainLoop: Agent response content: '{assistant_content[:100]}...'")
            self.message_processed.emit({"role": "assistant", "content": assistant_content})
            self.status_update.emit("Ready.")
            logger.info("MainLoop: message_processed signal emitted.")

        except Exception as e:
            error_msg = f"Error during async processing on main loop: {e}"
            logger.exception("Async processing error.")
            self.processing_error.emit(error_msg)
            self.status_update.emit("Error occurred.")
        logger.info("MainLoop: Async message processing finished.")

# --- Main Application Window ---
class MainWindow(QMainWindow):
    # ... (QMainWindow setup, init_ui, populate_agent_selector, slots remain mostly the same) ...
    request_message_processing = pyqtSignal(str, list)

    def __init__(self, agents_data, mcp_client_instance, main_event_loop):
        super().__init__()
        self.agents_data = agents_data
        self.mcp_client = mcp_client_instance
        self.main_loop = main_event_loop
        self.current_agent_config = None
        self.pydantic_agent: Optional[Agent] = None
        self.agent_tools: List[Any] = []
        self.chat_history: List[Dict[str, str]] = [] # History is stored here

        self.worker_thread: Optional[QThread] = None
        self.worker: Optional[AgentWorker] = None

        self.init_ui()
        self.populate_agent_selector()
        self.update_status("Select an agent to begin.")

    def init_ui(self):
        # ... (UI setup remains the same) ...
        self.setWindowTitle("Pydantic AI MCP Agent Chat")
        self.setGeometry(100, 100, 800, 600)
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        agent_layout = QHBoxLayout()
        agent_layout.addWidget(QLabel("Select Agent:"))
        self.agent_combo = QComboBox()
        self.agent_combo.currentIndexChanged.connect(self.on_agent_selected)
        agent_layout.addWidget(self.agent_combo, 1)
        main_layout.addLayout(agent_layout)
        self.chat_display = QTextBrowser()
        self.chat_display.setReadOnly(True)
        self.chat_display.setFont(QFont("Consolas", 10))
        main_layout.addWidget(self.chat_display, 1)
        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type your message here...")
        self.input_field.returnPressed.connect(self.on_send_clicked)
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.on_send_clicked)
        input_layout.addWidget(self.input_field, 1)
        input_layout.addWidget(self.send_button)
        main_layout.addLayout(input_layout)
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumSize(150, 15)
        self.progress_bar.setRange(0, 0)
        self.progress_bar.hide()
        self.status_bar.addPermanentWidget(self.progress_bar)
        self.input_field.setEnabled(False)
        self.send_button.setEnabled(False)

    def populate_agent_selector(self):
        # ... (remains the same) ...
        self.agent_combo.addItem("--- Select Agent ---", userData=None)
        for name, config in self.agents_data.items():
            self.agent_combo.addItem(config.get("display_name", name), userData=name)

    @pyqtSlot(str, int, bool)
    def update_status(self, message, timeout=0, show_progress=False):
        # ... (remains the same) ...
        logger.debug(f"UI Status Update: {message}")
        self.status_bar.showMessage(message, timeout)
        if show_progress:
            self.progress_bar.show()
        else:
            self.progress_bar.hide()

    def format_message(self, role: str, content: str) -> str:
        # ... (remains the same) ...
        role_color = {"user": "blue", "assistant": "green", "system": "gray", "error": "red"}.get(role, "black")
        escaped_content = content.replace('&', '&').replace('<', '<').replace('>', '>').replace('\n', '<br>')
        return f'<div style="margin-bottom: 5px;"><b><font color="{role_color}">{role.capitalize()}:</font></b><br>{escaped_content}</div>'

    @pyqtSlot(dict)
    def append_message_to_display(self, message: Dict[str, str]):
        # ... (remains the same) ...
        role = message.get("role", "unknown")
        content = message.get("content", "")
        formatted_html = self.format_message(role, content)
        self.chat_display.insertHtml(formatted_html)
        self.chat_display.moveCursor(QTextCursor.MoveOperation.End)

    @pyqtSlot(int)
    def on_agent_selected(self, index):
        # ... (reset UI logic remains the same) ...
        agent_key = self.agent_combo.itemData(index)
        if agent_key is None:
            self.current_agent_config = None
            self.pydantic_agent = None
            self.agent_tools = []
            self.input_field.setEnabled(False)
            self.send_button.setEnabled(False)
            self.chat_display.clear()
            self.chat_history = [] # Clear history when deselected
            self.update_status("Select an agent to begin.")
            self.stop_worker_thread()
            if hasattr(self.mcp_client, 'cleanup_servers'):
                 logger.info("Cleaning up MCP servers from previous agent selection.")
                 if self.main_loop.is_running():
                     self.main_loop.create_task(self.mcp_client.cleanup_servers())
                 else:
                     logger.warning("Cannot cleanup MCP servers: Event loop not running.")
            return

        self.current_agent_config = self.agents_data[agent_key]
        display_name = self.current_agent_config.get("display_name", agent_key)
        logger.info(f"Agent selected: {display_name} (Key: {agent_key})")

        self.chat_display.clear()
        self.chat_history = [] # Clear history for new agent
        self.append_message_to_display({"role": "system", "content": f"Initializing agent: {display_name}..."})
        self.update_status(f"Initializing {display_name}...", show_progress=True)
        self.input_field.setEnabled(False)
        self.send_button.setEnabled(False)
        self.pydantic_agent = None

        # --- Setup and Start New Worker Thread ---
        self.stop_worker_thread()

        self.worker_thread = QThread()
        self.worker = AgentWorker(self.current_agent_config, self.mcp_client, self.main_loop)
        self.worker.moveToThread(self.worker_thread)

        # --- Connect signals/slots ---
        self.worker.agent_initialized.connect(self.on_agent_initialized)
        self.worker.initialization_failed.connect(self.on_initialization_failed)
        self.worker.message_processed.connect(self.on_message_processed)
        self.worker.processing_error.connect(self.on_processing_error)
        self.worker.status_update.connect(lambda msg: self.update_status(msg, 0, True), Qt.ConnectionType.QueuedConnection)
        self.request_message_processing.connect(self.worker.run_process_message_task)
        self.worker_thread.started.connect(self.worker.run_initialization_task)
        self.worker_thread.finished.connect(self.worker.deleteLater)
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)

        logger.info("Starting agent worker thread...")
        self.worker_thread.start()

    @pyqtSlot(object, list)
    def on_agent_initialized(self, agent_instance, tools_list):
        # ... (validity checks remain the same) ...
        if not self.current_agent_config or not self.worker:
            logger.warning("on_agent_initialized called but no current config/worker. Ignoring.")
            return

        self.pydantic_agent = agent_instance
        self.agent_tools = tools_list
        display_name = self.current_agent_config.get("display_name", self.current_agent_config.get("name","Unknown"))
        logger.info(f"UI received agent_initialized signal for '{display_name}'.")
        self.update_status(f"Agent '{display_name}' ready.", timeout=5000)
        self.input_field.setEnabled(True)
        self.send_button.setEnabled(True)
        self.input_field.setFocus()

        system_prompt = self.current_agent_config.get("system_prompt")
        if system_prompt:
             self.append_message_to_display({"role": "system", "content": f"System Prompt: {system_prompt}"})
        tool_names = [getattr(t, '__name__', repr(t)) for t in self.agent_tools]
        self.append_message_to_display({"role": "system", "content": f"Tools available: {', '.join(tool_names) if tool_names else 'None'}"})
        # Add initial system message about chat only if initialization succeeded
        if self.pydantic_agent:
            self.append_message_to_display({"role": "system", "content": "You can now chat."})


    @pyqtSlot(str)
    def on_initialization_failed(self, error_message):
        # ... (validity checks remain the same) ...
        if not self.current_agent_config or not self.worker:
             logger.warning("on_initialization_failed called but no current config/worker. Ignoring.")
             return

        logger.error(f"UI received initialization_failed signal: {error_message}")
        self.update_status(f"Error: {error_message}", show_progress=False)
        self.append_message_to_display({"role": "error", "content": f"Initialization Failed: {error_message}"})
        self.input_field.setEnabled(False)
        self.send_button.setEnabled(False)
        self.pydantic_agent = None

    @pyqtSlot()
    def on_send_clicked(self):
        # ... (validity checks remain the same) ...
        user_input = self.input_field.text().strip()
        if not user_input or not self.pydantic_agent or not self.worker_thread or not self.worker_thread.isRunning():
            logger.warning("Send clicked but agent/worker not ready.")
            if not self.pydantic_agent: self.update_status("Agent not ready or failed initialization.", 3000)
            elif not self.worker_thread or not self.worker_thread.isRunning(): self.update_status("Worker not active.", 3000)
            return

        # --- Add user message to UI and history ---
        self.input_field.clear()
        self.input_field.setEnabled(False)
        self.send_button.setEnabled(False)
        user_message = {"role": "user", "content": user_input}
        self.chat_history.append(user_message) # Add to history BEFORE sending
        self.append_message_to_display(user_message)
        self.update_status("Sending message...", show_progress=True)

        # --- Emit signal with current history ---
        logger.info("UI emitting request_message_processing signal...")
        # Pass a copy of the history LIST
        self.request_message_processing.emit(user_input, list(self.chat_history))


    @pyqtSlot(dict)
    def on_message_processed(self, assistant_message: Dict[str, str]):
        # ... (validity checks remain the same) ...
        if not self.current_agent_config or not self.worker:
             logger.warning("on_message_processed called but no current config/worker. Ignoring.")
             return

        logger.info("UI received message_processed signal.")
        # --- Add assistant message to UI and history ---
        # Ensure it has the correct role before adding
        assistant_message['role'] = 'assistant'
        self.chat_history.append(assistant_message) # Add response to history
        self.append_message_to_display(assistant_message)
        self.update_status("Ready.", show_progress=False)
        self.input_field.setEnabled(True)
        self.send_button.setEnabled(True)
        self.input_field.setFocus()

    @pyqtSlot(str)
    def on_processing_error(self, error_message):
        # ... (validity checks remain the same) ...
        if not self.current_agent_config or not self.worker:
             logger.warning("on_processing_error called but no current config/worker. Ignoring.")
             return

        logger.error(f"UI received processing_error signal: {error_message}")
        error_msg_dict = {"role": "error", "content": f"Processing Error: {error_message}"}
        # Do NOT add processing errors to the chat_history that gets sent back to the LLM
        self.append_message_to_display(error_msg_dict)
        self.update_status(f"Error: {error_message}", show_progress=False)
        self.input_field.setEnabled(True)
        self.send_button.setEnabled(True)
        self.input_field.setFocus()

    def stop_worker_thread(self):
        # ... (remains the same) ...
        if self.worker_thread and self.worker_thread.isRunning():
            logger.info("Requesting worker thread quit...")
            if self.worker:
                try:
                    self.request_message_processing.disconnect(self.worker.run_process_message_task)
                    logger.debug("Disconnected request_message_processing signal.")
                except TypeError:
                    logger.debug("request_message_processing signal already disconnected or never connected.")
                except Exception as e:
                    logger.warning(f"Could not disconnect request_message_processing signal: {e}")
            self.worker_thread.quit()
            if not self.worker_thread.wait(3000):
                 logger.warning("Worker thread did not stop gracefully after quit(). Terminating.")
                 self.worker_thread.terminate()
                 self.worker_thread.wait()
            logger.info("Worker thread stopped.")
        self.worker_thread = None
        self.worker = None

    def closeEvent(self, event):
        # ... (remains the same, using simplified cleanup) ...
        logger.info("Close event triggered. Cleaning up...")
        self.stop_worker_thread()
        if hasattr(self.mcp_client, 'cleanup'):
            logger.info("Attempting to schedule MCP client cleanup...")
            try:
                 if asyncio.iscoroutinefunction(self.mcp_client.cleanup):
                     if self.main_loop.is_running():
                          self.main_loop.create_task(self.mcp_client.cleanup())
                          logger.info("Async MCP client cleanup task created.")
                     else:
                          logger.warning("Asyncio loop not running, cannot schedule async MCP client cleanup.")
                 else:
                      logger.warning("MCPClient cleanup method is not async? Calling directly.")
                      self.mcp_client.cleanup()
            except Exception as e:
                 logger.error(f"Error initiating MCP client cleanup during closeEvent: {e}", exc_info=True)
        logger.info("Cleanup finished (async tasks may still be running). Accepting close event.")
        event.accept()

# --- Main Execution ---
# --- Add import for inspect ---
import inspect

def load_agents_config(path: pathlib.Path) -> Dict[str, Dict]:
    # ... (remains the same) ...
    if not path.is_file():
        logger.error(f"Agents config path is not a file or does not exist: {path}")
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("Invalid format: Expected a dictionary at the top level.")
            valid_agents = {k:v for k,v in data.items() if isinstance(v,dict)}
            if len(valid_agents) != len(data):
                 logger.warning(f"Filtered out non-dictionary entries from {path}.")
            logger.info(f"Loaded {len(valid_agents)} valid agent definitions from {path}.")
            return valid_agents
    except (json.JSONDecodeError, ValueError, Exception) as e:
        logger.error(f"Failed to load or parse agents config '{path}': {e}", exc_info=True)
        return {}

def main():
    # ... (env vars, app/loop setup, agent config load remain the same) ...
    load_dotenv(dotenv_path=BASE_DIR / '.env')
    if not os.getenv("OPENAI_API_KEY"):
         logger.warning("OPENAI_API_KEY environment variable not found. OpenAI calls may fail.")

    try:
        app = QApplication(sys.argv)
        main_event_loop = qasync.QEventLoop(app)
        asyncio.set_event_loop(main_event_loop)
        logger.info("QApplication and asyncio event loop initialized.")
    except Exception as e:
        print(f"CRITICAL ERROR: Failed to initialize QApplication or asyncio loop: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)

    agents_data = load_agents_config(AGENTS_CONFIG_PATH)
    if not agents_data:
        QMessageBox.critical(None, "Config Error", f"Could not load any valid agent configurations from:\n{AGENTS_CONFIG_PATH}\nExiting.")
        sys.exit(1)

    # ... (MCPClient init remains the same) ...
    mcp_cli = None
    try:
        logger.info(f"Attempting to initialize MCPClient...")
        mcp_cli = mcp_client.MCPClient() # Assumes __init__(self)
        logger.info("MCPClient initialized successfully.")
    except Exception as e:
         logger.exception("Failed to initialize MCPClient.")
         QMessageBox.critical(None, "MCP Error", f"Failed to initialize MCP Client:\n{e}\nExiting.")
         sys.exit(1)

    # ... (MainWindow creation, loop start remain the same) ...
    main_window = MainWindow(agents_data, mcp_cli, main_event_loop)
    main_window.show()

    exit_code = 0
    try:
        logger.info("Starting application event loop...")
        with main_event_loop:
            main_event_loop.run_forever()
        logger.info("Application event loop normally stopped.")
    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received, shutting down.")
        if main_window: main_window.close()
    except Exception as e:
         logger.exception("Unhandled exception in main event loop.")
         exit_code = 1
    finally:
         if main_event_loop.is_running():
             main_event_loop.stop()
         logger.info("Asyncio event loop finished.")

    logger.info("Application finished.")
    sys.exit(exit_code)


if __name__ == "__main__":
    main()