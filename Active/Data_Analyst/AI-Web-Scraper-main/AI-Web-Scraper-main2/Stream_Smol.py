#!/usr/bin/env python
# coding=utf-8

import sys
import os
import time
import traceback
from PyQt5 import QtWidgets, QtCore
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QTextEdit, QPushButton, QTabWidget, QListWidget, QMessageBox
)

# -----------------------------------------------------------
# Import smolagents classes
# -----------------------------------------------------------
from smolagents import CodeAgent, LiteLLMModel, Tool

# -----------------------------------------------------------
# Agent Initialization using LiteLLMModel
# -----------------------------------------------------------
# Retrieve the API key from environment variables.
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("WARNING: OPENAI_API_KEY not found in environment!")

# Initialize the LLM model using LiteLLMModel.
# Here we set the model_id to "o3-mini"; adjust as needed.
model = LiteLLMModel(model_id="o3-mini", token=OPENAI_API_KEY)

# Initialize the CodeAgent with an empty tool list and add base tools.
agent = CodeAgent(tools=[], model=model, add_base_tools=True)

# -----------------------------------------------------------
# Utility: Dynamically Load a Tool from a Script String
# -----------------------------------------------------------
def load_tool_from_script(script_text: str):
    """
    Executes the provided tool script in a fresh namespace,
    locates a subclass of Tool (ignoring the base class), instantiates it, 
    and returns the instance along with any error message.
    """
    namespace = {}
    try:
        exec(script_text, namespace)
    except Exception:
        return None, f"Error executing script:\n{traceback.format_exc()}"
    
    for obj in namespace.values():
        if isinstance(obj, type) and issubclass(obj, Tool) and obj is not Tool:
            try:
                tool_instance = obj()  # Instantiate without extra arguments.
                return tool_instance, None
            except Exception:
                return None, f"Error instantiating tool:\n{traceback.format_exc()}"
    return None, "No Tool subclass found in the script."

# -----------------------------------------------------------
# Main PyQt Framework UI
# -----------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smolagents Framework UI")
        self.resize(900, 700)
        self.agent = agent  # Use the agent instance we initialized earlier

        # Main widget and layout
        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        self.main_layout = QVBoxLayout(self.main_widget)

        # Tab widget: Command Center, Tool Manager, Toolbox, Logs, Settings
        self.tabs = QTabWidget()
        self.main_layout.addWidget(self.tabs)

        self.setup_command_tab()
        self.setup_tool_manager_tab()
        self.setup_agent_toolbox_tab()
        self.setup_logs_tab()
        self.setup_settings_tab()

        # Timer to periodically update logs/status
        self.status_timer = QtCore.QTimer()
        self.status_timer.setInterval(3000)  # Update every 3 seconds
        self.status_timer.timeout.connect(self.refresh_logs)
        self.status_timer.start()

    # ----- Command Center Tab -----
    def setup_command_tab(self):
        self.command_tab = QWidget()
        self.tabs.addTab(self.command_tab, "Command Center")
        layout = QVBoxLayout(self.command_tab)

        instruction = QLabel("Enter a command for your agent (e.g., 'What is the 118th Fibonacci number?'):")
        layout.addWidget(instruction)

        cmd_layout = QHBoxLayout()
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("Enter command here...")
        cmd_layout.addWidget(self.command_input)

        self.run_cmd_button = QPushButton("Run Command")
        self.run_cmd_button.clicked.connect(self.run_command)
        cmd_layout.addWidget(self.run_cmd_button)
        layout.addLayout(cmd_layout)

        self.command_output = QTextEdit()
        self.command_output.setReadOnly(True)
        layout.addWidget(self.command_output)

    def run_command(self):
        command = self.command_input.text().strip()
        if command:
            self.command_output.append(f"> {command}")
            try:
                # In a full implementation, agent.run() executes the agent’s process.
                response = self.agent.run(command)
            except Exception as e:
                response = f"Error: {str(e)}"
            self.command_output.append(response + "\n")
            self.append_log(f"Ran command: {command}")
            self.command_input.clear()

    # ----- Tool Manager Tab -----
    def setup_tool_manager_tab(self):
        self.tool_manager_tab = QWidget()
        self.tabs.addTab(self.tool_manager_tab, "Tool Manager")
        layout = QVBoxLayout(self.tool_manager_tab)

        info_label = QLabel("Paste a new Tool script (subclassing Tool) below and click 'Load Tool':")
        layout.addWidget(info_label)

        self.tool_script_editor = QTextEdit()
        self.tool_script_editor.setPlaceholderText("# Paste your tool script here...\n"
                                                     "# Example:\n"
                                                     "from smolagents import Tool\n"
                                                     "class MyTool(Tool):\n"
                                                     "    name = 'my_tool'\n"
                                                     "    description = 'Does something useful'\n"
                                                     "    inputs = {'input': {'type': 'string', 'description': 'an input string'}}\n"
                                                     "    output_type = 'string'\n"
                                                     "    def forward(self, input: str):\n"
                                                     "        return input[::-1]\n")
        layout.addWidget(self.tool_script_editor)

        load_button = QPushButton("Load Tool")
        load_button.clicked.connect(self.load_tool)
        layout.addWidget(load_button)

    def load_tool(self):
        script_text = self.tool_script_editor.toPlainText().strip()
        if not script_text:
            QMessageBox.warning(self, "No Script", "Please paste a tool script before loading.")
            return
        tool_instance, error = load_tool_from_script(script_text)
        if error:
            QMessageBox.critical(self, "Load Error", error)
            self.append_log(f"Failed to load tool: {error}")
        else:
            self.agent.tools[tool_instance.name] = tool_instance
            self.update_toolbox_list()
            QMessageBox.information(self, "Tool Loaded", f"Tool '{tool_instance.name}' loaded successfully!")
            self.append_log(f"Loaded tool: {tool_instance.name}")

    # ----- Agent Toolbox Tab -----
    def setup_agent_toolbox_tab(self):
        self.toolbox_tab = QWidget()
        self.tabs.addTab(self.toolbox_tab, "Agent Toolbox")
        layout = QVBoxLayout(self.toolbox_tab)

        label = QLabel("Currently loaded tools:")
        layout.addWidget(label)

        self.toolbox_list = QListWidget()
        layout.addWidget(self.toolbox_list)

        remove_button = QPushButton("Remove Selected Tool")
        remove_button.clicked.connect(self.remove_selected_tool)
        layout.addWidget(remove_button)

        self.update_toolbox_list()

    def update_toolbox_list(self):
        self.toolbox_list.clear()
        for tool_name, tool_obj in self.agent.tools.items():
            item_text = f"{tool_obj.name}: {tool_obj.description}"
            self.toolbox_list.addItem(item_text)

    def remove_selected_tool(self):
        selected_items = self.toolbox_list.selectedItems()
        if not selected_items:
            return
        for item in selected_items:
            text = item.text()
            tool_name = text.split(":")[0]
            if tool_name in self.agent.tools:
                del self.agent.tools[tool_name]
                self.append_log(f"Removed tool: {tool_name}")
        self.update_toolbox_list()

    # ----- Logs Tab -----
    def setup_logs_tab(self):
        self.logs_tab = QWidget()
        self.tabs.addTab(self.logs_tab, "Logs")
        layout = QVBoxLayout(self.logs_tab)

        self.logs_view = QTextEdit()
        self.logs_view.setReadOnly(True)
        layout.addWidget(self.logs_view)

    def append_log(self, entry: str):
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        self.logs_view.append(f"{timestamp}: {entry}")

    def refresh_logs(self):
        # If the agent maintains a logs attribute (a list of log entries), display the latest log.
        try:
            if hasattr(self.agent, "logs"):
                # Show the last few log entries.
                logs = "\n".join(self.agent.logs[-5:])
                self.logs_view.setPlainText(logs)
        except Exception as e:
            self.append_log(f"Error refreshing logs: {str(e)}")

    # ----- Settings Tab -----
    def setup_settings_tab(self):
        self.settings_tab = QWidget()
        self.tabs.addTab(self.settings_tab, "Settings")
        layout = QVBoxLayout(self.settings_tab)

        settings_info = QLabel("Manage global settings, API keys, and collaboration configurations.")
        layout.addWidget(settings_info)

        # Partner PC configuration example.
        partner_layout = QHBoxLayout()
        partner_label = QLabel("Partner PC IP:")
        partner_layout.addWidget(partner_label)
        self.partner_ip_input = QLineEdit()
        self.partner_ip_input.setPlaceholderText("e.g., 192.168.1.200")
        partner_layout.addWidget(self.partner_ip_input)
        layout.addLayout(partner_layout)

        save_button = QPushButton("Save Settings")
        save_button.clicked.connect(self.save_settings)
        layout.addWidget(save_button)

    def save_settings(self):
        partner_ip = self.partner_ip_input.text().strip()
        # Here you might persist settings to a file or update your agent configuration.
        self.append_log(f"Saved settings: Partner PC IP set to {partner_ip}")
        QMessageBox.information(self, "Settings Saved", f"Partner PC IP set to: {partner_ip}")

# -----------------------------------------------------------
# Main Application Entry Point
# -----------------------------------------------------------
if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
