# ui/main_window.py
import sys
import asyncio # Import asyncio
from typing import Optional
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QSplitter,
    QGroupBox, QVBoxLayout, QTextEdit, QLabel, QLineEdit, QPushButton,
    QComboBox, QListWidget, QMessageBox, QFileDialog, QDialog,
    QListWidgetItem, QHBoxLayout
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QTextCursor
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QStatusBar


from colorama import init, Fore

# Initialize colorama
init()

from core.agent_manager import AgentManager
from core.tool_manager import ToolManager
from core.sdk_runner import SDKRunner
from .agent_editor_dialog import AgentEditorDialog
from .tool_editor_dialog import ToolEditorDialog

# --- Worker Thread for Running Agent --- #
class AgentRunner(QThread):
    # Signals: output chunk, error message, finished(output, error)
    output_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(object, object) # Using object to allow None

    def __init__(self, sdk_runner: SDKRunner, agent_name: str, user_input: str, parent=None):
        super().__init__(parent)
        self.sdk_runner = sdk_runner
        self.agent_name = agent_name
        self.user_input = user_input
        self._is_running = True # Flag to signal interruption

    def run(self):
        output = None
        error = None
        loop = None
        created_loop = False

        try:
            try:
                loop = asyncio.get_running_loop()
                print(f"{Fore.WHITE}AgentRunner: Reusing existing event loop in thread.")
            except RuntimeError:
                print(f"{Fore.WHITE}AgentRunner: Creating new event loop for thread.")
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                created_loop = True

            def output_callback(chunk):
                if self._is_running:
                    self.output_signal.emit(str(chunk))
                else:
                    print(f"{Fore.WHITE}AgentRunner: Stop requested during streaming.")
                    raise InterruptedError("Agent run stopped by user request.")

            coro = self.sdk_runner.run_agent(
                agent_name=self.agent_name,
                user_input=self.user_input,
                output_callback=output_callback
            )

            print(f"{Fore.WHITE}AgentRunner: Starting coroutine for agent '{self.agent_name}'...")
            result = loop.run_until_complete(coro)
            print(f"{Fore.WHITE}AgentRunner: Coroutine finished for agent '{self.agent_name}'.")

            # Unpack tuple
            output = result[0] if isinstance(result, tuple) else str(result)
            error = result[1] if isinstance(result, tuple) and len(result) > 1 else None

        except InterruptedError as ie:
            error = str(ie)
            print(f"{Fore.WHITE}AgentRunner: Agent run interrupted: {error}")

        except Exception as e:
            error = f"Error during agent execution: {e}"
            print(f"{Fore.WHITE}AgentRunner: {error}")
            # traceback.print_exc()

        finally:
            if created_loop and loop:
                print(f"{Fore.WHITE}AgentRunner: Closing event loop for thread.")
                loop.close()

            print(f"{Fore.WHITE}AgentRunner: Emitting finished signal. Output present: {output is not None}, Error: {error}")
            if self._is_running and not error:
                self.finished_signal.emit(output, None)
            elif error:
                self.error_signal.emit(error)



# --- Main Window --- #
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # --- Managers and Runner ---
        self.agent_manager = AgentManager()
        self.tool_manager = ToolManager()
        self.sdk_runner = SDKRunner() # Initialize SDK runner

        # --- UI Setup ---
        self.setWindowTitle("Multi-Agent Controller & Panel")
        self.setGeometry(100, 100, 1200, 800)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)

        # Splitter for top (controls) and bottom (input/output)
        main_splitter = QSplitter(Qt.Orientation.Vertical)
        self.main_layout.addWidget(main_splitter)

        # --- Top Section (Controls) ---
        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        main_splitter.addWidget(top_widget)

        # Agents List
        agent_group = QGroupBox("Agents")
        agent_layout = QVBoxLayout(agent_group)
        self.agent_list = QListWidget()
        self.agent_list.itemSelectionChanged.connect(self.on_agent_selection_change)
        agent_button_layout = QHBoxLayout()
        self.add_agent_button = QPushButton("Add Agent")
        self.add_agent_button.clicked.connect(self.on_add_agent)
        self.edit_agent_button = QPushButton("Edit Agent")
        self.edit_agent_button.clicked.connect(self.on_edit_agent)
        self.edit_agent_button.setEnabled(False)
        self.delete_agent_button = QPushButton("Delete Agent")
        self.delete_agent_button.clicked.connect(self.on_delete_agent)
        self.delete_agent_button.setEnabled(False)
        agent_button_layout.addWidget(self.add_agent_button)
        agent_button_layout.addWidget(self.edit_agent_button)
        agent_button_layout.addWidget(self.delete_agent_button)
        agent_layout.addWidget(self.agent_list)
        agent_layout.addLayout(agent_button_layout)
        top_layout.addWidget(agent_group)

        # Tools List
        tool_group = QGroupBox("Tools")
        tool_layout = QVBoxLayout(tool_group)
        self.tool_list = QListWidget()
        self.tool_list.itemSelectionChanged.connect(self.on_tool_selection_change)
        tool_button_layout = QHBoxLayout()
        self.add_tool_button = QPushButton("Add Tool")
        self.add_tool_button.clicked.connect(self.on_add_tool)
        self.edit_tool_button = QPushButton("Edit Tool")
        self.edit_tool_button.clicked.connect(self.on_edit_tool)
        self.edit_tool_button.setEnabled(False)
        self.delete_tool_button = QPushButton("Delete Tool")
        self.delete_tool_button.clicked.connect(self.on_delete_tool)
        self.delete_tool_button.setEnabled(False)
        tool_button_layout.addWidget(self.add_tool_button)
        tool_button_layout.addWidget(self.edit_tool_button)
        tool_button_layout.addWidget(self.delete_tool_button)
        tool_layout.addWidget(self.tool_list)
        tool_layout.addLayout(tool_button_layout)
        top_layout.addWidget(tool_group)

        # --- Bottom Section (Input/Output) ---
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        main_splitter.addWidget(bottom_widget)

        # Agent Selector and Run Controls
        run_control_layout = QHBoxLayout()
        run_control_layout.addWidget(QLabel("Select Agent to Run:"))
        self.agent_selector = QComboBox()
        self.agent_selector.setMinimumWidth(200)
        run_control_layout.addWidget(self.agent_selector)
        self.run_button = QPushButton("Run Agent")
        self.run_button.clicked.connect(self.on_run_agent)
        run_control_layout.addWidget(self.run_button)
        self.stop_button = QPushButton("Stop Agent")
        self.stop_button.clicked.connect(self.on_stop_agent)
        self.stop_button.setEnabled(False) # Initially disabled
        run_control_layout.addWidget(self.stop_button)
        run_control_layout.addStretch()
        bottom_layout.addLayout(run_control_layout)

        # Input and Output Areas (Splitter)
        io_splitter = QSplitter(Qt.Orientation.Horizontal)
        bottom_layout.addWidget(io_splitter)

        # Input Area
        input_group = QGroupBox("User Input / Prompt")
        input_layout = QVBoxLayout(input_group)
        self.input_area = QTextEdit()
        self.input_area.setPlaceholderText("Enter your prompt for the selected agent here...")
        input_layout.addWidget(self.input_area)
        io_splitter.addWidget(input_group)

        # Output Area
        output_group = QGroupBox("Agent Output / Log")
        output_layout = QVBoxLayout(output_group)
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        # Ensure text selection is enabled
        self.output_area.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse | 
            Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        output_layout.addWidget(self.output_area)
        output_group.setLayout(output_layout)
        io_splitter.addWidget(output_group)

        io_splitter.setSizes([self.width() // 2, self.width() // 2]) # Initial split

        # --- Status Bar ---
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("Ready.")

        # --- Load Initial Data ---
        self.load_agents()
        self.load_tools()

        # --- Agent Runner Thread ---
        self.agent_runner_thread = None # Placeholder for the thread

        # --- Set Splitter Sizes ---
        main_splitter.setSizes([self.height() // 3, 2 * self.height() // 3])

    # --- Load/Refresh UI Lists ---
    def load_agents(self):
        self.agent_list.clear()
        self.agent_selector.clear()
        # Correct method name
        agents = self.agent_manager.get_all_agent_definitions() # Returns dict {name: AgentDefinition}
        if not agents:
             self.agent_list.addItem(QListWidgetItem("No agents defined."))
             self.agent_list.setEnabled(False)
             self.agent_selector.setEnabled(False)
        else:
             self.agent_list.setEnabled(True)
             self.agent_selector.setEnabled(True)
             # Iterate through the list of AgentDefinition objects
             agent_definitions = agents # Rename for clarity, it's a list
             for agent_def in sorted(agent_definitions, key=lambda ad: ad.name):
                 self.agent_list.addItem(QListWidgetItem(agent_def.name))
                 self.agent_selector.addItem(agent_def.name)
        self.on_agent_selection_change() # Update button states

    def load_tools(self):
        self.tool_list.clear()
        tools = self.tool_manager.get_all_tools() # Get dict
        if not tools:
             self.tool_list.addItem(QListWidgetItem("No tools defined."))
             self.tool_list.setEnabled(False)
        else:
             self.tool_list.setEnabled(True)
             for name in sorted(tools.keys()):
                 self.tool_list.addItem(QListWidgetItem(name))
        self.on_tool_selection_change() # Update button states

    # --- Selection Change Handlers ---
    def on_agent_selection_change(self):
        selected_items = self.agent_list.selectedItems()
        has_selection = bool(selected_items) and selected_items[0].text() != "No agents defined."
        self.edit_agent_button.setEnabled(has_selection)
        self.delete_agent_button.setEnabled(has_selection)

    def on_tool_selection_change(self):
        selected_items = self.tool_list.selectedItems()
        has_selection = bool(selected_items) and selected_items[0].text() != "No tools defined."
        self.edit_tool_button.setEnabled(has_selection)
        self.delete_tool_button.setEnabled(has_selection)

    # --- Agent CRUD ---
    def on_add_agent(self):
        dialog = AgentEditorDialog(self.agent_manager, self.tool_manager, parent=self)
        if dialog.exec():
            self.load_agents() # Refresh list
            self.statusBar.showMessage("Agent added successfully.", 3000)

    def on_edit_agent(self):
        selected_items = self.agent_list.selectedItems()
        if not selected_items:
            return
        agent_name = selected_items[0].text()
        # Correct method name to get the definition
        agent_def = self.agent_manager.get_agent_definition(agent_name)
        if not agent_def:
             QMessageBox.critical(self, "Error", f"Could not load definition for agent '{agent_name}'.")
             self.load_agents() # Refresh in case it was deleted externally
             return

        dialog = AgentEditorDialog(self.agent_manager, self.tool_manager, agent_def_to_edit=agent_def, parent=self)
        if dialog.exec():
            self.load_agents() # Refresh list
            self.statusBar.showMessage(f"Agent '{agent_name}' updated successfully.", 3000)

    def on_delete_agent(self):
        selected_items = self.agent_list.selectedItems()
        if not selected_items:
            return
        agent_name = selected_items[0].text()
        reply = QMessageBox.question(self, "Confirm Delete",
                                     f"Are you sure you want to delete agent '{agent_name}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            if self.agent_manager.delete_agent(agent_name):
                self.load_agents() # Refresh list
                self.statusBar.showMessage(f"Agent '{agent_name}' deleted.", 3000)
            else:
                 QMessageBox.critical(self, "Error", f"Failed to delete agent '{agent_name}'.")

    # --- Tool CRUD ---
    def on_add_tool(self):
        dialog = ToolEditorDialog(self.tool_manager, parent=self)
        if dialog.exec():
            self.load_tools() # Refresh list
            self.statusBar.showMessage("Tool added successfully.", 3000)

    def on_edit_tool(self):
        selected_items = self.tool_list.selectedItems()
        if not selected_items:
            return
        tool_name = selected_items[0].text()
        tool_def = self.tool_manager.get_tool(tool_name) # Use get_tool
        if not tool_def:
             QMessageBox.critical(self, "Error", f"Could not load definition for tool '{tool_name}'.")
             self.load_tools() # Refresh
             return

        dialog = ToolEditorDialog(self.tool_manager, tool_name=tool_def.name, parent=self)
        if dialog.exec():
            self.load_tools() # Refresh list
            # Invalidate SDK runner's tool cache if necessary (SDKRunner might need a method for this)
            self.sdk_runner.invalidate_tool_cache(tool_name)
            self.statusBar.showMessage(f"Tool '{tool_name}' updated successfully.", 3000)


    def on_delete_tool(self):
        selected_items = self.tool_list.selectedItems()
        if not selected_items:
            return
        tool_name = selected_items[0].text()
        reply = QMessageBox.question(self, "Confirm Delete",
                                     f"Are you sure you want to delete tool '{tool_name}'? This cannot be undone.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            # Check if any agent uses this tool
            used_by_agents = []
            # Correct method name
            for agent in self.agent_manager.get_all_agent_definitions().values():
                if tool_name in (agent.tools or []):
                    used_by_agents.append(agent.name)

            if used_by_agents:
                 QMessageBox.warning(self, "Cannot Delete Tool",
                                    f"Tool '{tool_name}' is currently used by agent(s): {', '.join(used_by_agents)}.\n"
                                    f"Please remove it from these agents before deleting.")
                 return

            # Proceed with deletion
            self.tool_manager.delete_tool(tool_name) # ToolManager handles saving
            # Invalidate SDK runner's tool cache
            self.sdk_runner.invalidate_tool_cache(tool_name)
            self.load_tools() # Refresh list
            self.statusBar.showMessage(f"Tool '{tool_name}' deleted.", 3000)


    # --- Agent Running ---
    def on_run_agent(self):
        if self.agent_runner_thread and self.agent_runner_thread.isRunning():
            QMessageBox.warning(self, "Busy", "An agent is already running.")
            return

        agent_name = self.agent_selector.currentText()
        user_input = self.input_area.toPlainText().strip()

        if not agent_name:
            QMessageBox.warning(self, "Warning", "Please select an agent.")
            return
        if not user_input:
            QMessageBox.warning(self, "Warning", "Please enter a prompt.")
            return

        self.output_area.clear()
        self.output_area.setTextColor(QColor("black")) # Reset color
        self.append_to_output(f"Running agent '{agent_name}' with input:\n'''\n{user_input}\n'''\n---\n", QColor("white"))
        self.run_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.statusBar.showMessage(f"Starting agent: {agent_name}...")

        # Create and start the runner thread
        self.agent_runner_thread = AgentRunner(self.sdk_runner, agent_name, user_input, self)
        self.agent_runner_thread.output_signal.connect(self.handle_agent_output)
        self.agent_runner_thread.error_signal.connect(self.handle_agent_error) # Connect error signal
        self.agent_runner_thread.finished_signal.connect(self.on_run_complete) # Connect finished signal
        self.agent_runner_thread.start()

    def on_stop_agent(self):
        if self.agent_runner_thread and self.agent_runner_thread.isRunning():
            self.agent_runner_thread.stop() # Request the thread to stop
            # UI updates (disabling stop button etc.) will happen in on_run_complete
            self.statusBar.showMessage("Stop requested for agent run...")
        else:
            # Should not happen if UI state is correct, but handle anyway
            self.stop_button.setEnabled(False)


    # Slot to handle streamed output from the AgentRunner thread
    def handle_agent_output(self, chunk: str):
        self.append_to_output(chunk, QColor("white"))  # Display agent output in white

    # Slot to handle error messages (like stop requests) from AgentRunner
    def handle_agent_error(self, error_message: str):
         # Display intermediate errors or status updates (like "Stop requested")
        self.append_to_output(f"{error_message}\n", QColor("orange"))
        self.statusBar.showMessage(error_message, 3000)

    # Slot to handle the final result when the AgentRunner thread finishes
    def on_run_complete(self, output: Optional[str], error: Optional[str]):
        """Handles the agent's run completion signal by updating the output area and UI state."""
        print(f"MainWindow: Received run complete signal. Output present: {output is not None}, Error: {error}")

        output_text = self.output_area.toPlainText().strip().split('\n')[-1]

        if error:
            # Avoid duplicating the same error in output
            if error not in output_text:
                self.append_to_output(f"\n---\n❌ Run finished with error:\n{error}\n", QColor("red"))
            self.statusBar.showMessage(f"Agent run failed: {error}", 10000)

        elif output:
            # Clearly separate final output from earlier logs
            self.append_to_output(f"\n---\n✅ Final Output:\n{output}\n", QColor("white"))
            self.append_to_output("---\nRun finished successfully.\n", QColor("white"))
            self.statusBar.showMessage("Agent run completed successfully.", 5000)

        else:
            # Graceful fallback for unknown/blank cases
            if "Agent run stopped by user request." not in output_text and "Stop requested." not in output_text:
                self.append_to_output("\n---\n⚠️ Run finished without output.", QColor("gray"))
            self.statusBar.showMessage("Agent run finished.", 5000)

        # Reset controls
        self.run_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.agent_runner_thread = None

    def append_to_output(self, text: str, color: QColor = QColor("white")):
        """Appends styled text to the output log with optional coloring."""
        if not text:
            return  # Avoid appending empty strings

        cursor = self.output_area.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.output_area.setTextCursor(cursor)
        self.output_area.setTextColor(color)
        self.output_area.insertPlainText(text if text.endswith("\n") else text + "\n")
        self.output_area.ensureCursorVisible()


    # --- Cleanup ---
    def closeEvent(self, event):
        # Ensure thread is stopped if running
        if self.agent_runner_thread and self.agent_runner_thread.isRunning():
            print("Window closing: Stopping running agent thread...")
            self.agent_runner_thread.stop()
            # Wait briefly for the thread to potentially finish?
            # This might block the UI close briefly.
            self.agent_runner_thread.wait(1000) # Wait up to 1 second
        event.accept()
