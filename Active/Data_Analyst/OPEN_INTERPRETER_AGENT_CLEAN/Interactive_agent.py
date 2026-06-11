#!/usr/bin/env python3
"""
Interactive Agent CLI and PyQt UI Wrapper for Open Interpreter

This GUI-based wrapper does the following:
  - Launches a chat interface that uses interpreter.chat() to interact with the agent.
  - Provides a Settings tab to edit the system prompt (interpreter.system_message) and
    to view, refresh, and create plugin scripts from a template.
    
Usage (GUI – default):
    $ python Interactive_agent.py
    or
    $ python Interactive_agent.py gui

Usage (CLI):
    $ python Interactive_agent.py cli

Plugin Development:
    Each plugin should be a .py file in the 'plugins' folder and define:
      - A function: run(interpreter, args)
      - (Optional) Metadata variables:
            PLUGIN_NAME (str)
            PLUGIN_DESCRIPTION (str)
            PLUGIN_ARGS (str or list)
            
Example plugin (plugins/hello.py):
    
    PLUGIN_NAME = "hello"
    PLUGIN_DESCRIPTION = "Greets the specified user."
    PLUGIN_ARGS = "username"

    def run(interpreter, args):
        name = args[0] if args else "there"
        greeting = f"Hello, {name}! This is your friendly plugin."
        print(greeting)
        for chunk in interpreter.chat(greeting, display=False, stream=True):
            print(chunk, end='', flush=True)
        print()
        return greeting
"""

import argparse
import os
import sys
import importlib.util

# Import the interactive agent package.
# Make sure you have installed Open Interpreter (e.g., via pip install -e .)
from interpreter import interpreter

# ---------------------------
# Plugin Management Functions
# ---------------------------

def load_plugins(plugin_dir='plugins'):
    """
    Dynamically load all plugin modules from the specified directory.
    Returns a dict mapping plugin names to module objects.
    """
    plugins = {}
    if os.path.exists(plugin_dir) and os.path.isdir(plugin_dir):
        for filename in os.listdir(plugin_dir):
            if filename.endswith('.py'):
                module_name = filename[:-3]
                file_path = os.path.join(plugin_dir, filename)
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                module = importlib.util.module_from_spec(spec)
                try:
                    spec.loader.exec_module(module)
                    plugins[module_name] = module
                except Exception as e:
                    print(f"Failed to load plugin '{module_name}': {e}")
    return plugins

def get_plugin_registry(plugin_dir='plugins'):
    """
    Scans the plugins directory and returns a list of dictionaries with plugin info.
    Each dictionary contains:
      - name: plugin name (from PLUGIN_NAME or filename)
      - description: plugin description (from PLUGIN_DESCRIPTION)
      - location: absolute path to the plugin file
      - args: expected arguments (from PLUGIN_ARGS)
    """
    registry = []
    if os.path.exists(plugin_dir) and os.path.isdir(plugin_dir):
        for filename in os.listdir(plugin_dir):
            if filename.endswith('.py'):
                filepath = os.path.join(plugin_dir, filename)
                module_name = filename[:-3]
                spec = importlib.util.spec_from_file_location(module_name, filepath)
                module = importlib.util.module_from_spec(spec)
                try:
                    spec.loader.exec_module(module)
                    entry = {
                        "name": getattr(module, "PLUGIN_NAME", module_name),
                        "description": getattr(module, "PLUGIN_DESCRIPTION", "No description provided."),
                        "location": os.path.abspath(filepath),
                        "args": getattr(module, "PLUGIN_ARGS", "Not specified"),
                    }
                    registry.append(entry)
                except Exception as e:
                    print(f"Error loading plugin '{filename}': {e}")
    return registry

def update_system_message_with_plugins(plugin_dir='plugins'):
    """
    Appends a Plugin Registry section to interpreter.system_message.
    """
    if not hasattr(interpreter, "system_message"):
        interpreter.system_message = ""
    registry = get_plugin_registry(plugin_dir)
    registry_text = "\n--- Plugin Registry ---\n"
    if registry:
        for entry in registry:
            registry_text += f"Plugin: {entry['name']}\n"
            registry_text += f"  Description: {entry['description']}\n"
            registry_text += f"  Location: {entry['location']}\n"
            registry_text += f"  Expected Arguments: {entry['args']}\n"
    else:
        registry_text += "No plugins found.\n"
    registry_text += "--- End Plugin Registry ---\n"
    interpreter.system_message += "\n" + registry_text

def check_for_plugin_commands(text):
    """
    Scans the given text for lines starting with "PLUGIN_EXEC:".
    Returns a list of such lines.
    """
    commands = []
    for line in text.splitlines():
        if line.strip().startswith("PLUGIN_EXEC:"):
            commands.append(line.strip())
    return commands

def execute_plugin_command(command_line):
    """
    Parses a plugin command (e.g., "PLUGIN_EXEC: plugin_name arg1 arg2")
    and executes the corresponding plugin.
    Returns any output from the plugin.
    """
    prefix = "PLUGIN_EXEC:"
    command = command_line[len(prefix):].strip()
    parts = command.split()
    if not parts:
        return "Invalid plugin command."
    plugin_name = parts[0]
    args = parts[1:]
    plugins = load_plugins()
    if plugin_name not in plugins:
        return f"Plugin '{plugin_name}' not found."
    plugin_module = plugins[plugin_name]
    if hasattr(plugin_module, "run"):
        try:
            result = plugin_module.run(interpreter, args)
            return result if result is not None else ""
        except Exception as e:
            return f"Error executing plugin '{plugin_name}': {e}"
    else:
        return f"Plugin '{plugin_name}' does not define a run() function."

def process_agent_response(response_text):
    """
    Processes the agent's response by checking for plugin commands.
    Returns a composite string including the original response and any plugin outputs.
    """
    output = response_text + "\n"
    commands = check_for_plugin_commands(response_text)
    for cmd in commands:
        plugin_output = execute_plugin_command(cmd)
        output += f"[Plugin Output]: {plugin_output}\n"
    return output

# ---------------------------
# Chat and Worker for GUI
# ---------------------------

try:
    from PyQt5.QtWidgets import (QApplication, QMainWindow, QTextEdit, QLineEdit, QPushButton,
                                 QVBoxLayout, QWidget, QLabel, QTabWidget, QGroupBox, QHBoxLayout,
                                 QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QMessageBox)
    from PyQt5.QtCore import Qt, QThread, pyqtSignal
except ImportError:
    QApplication = None

class ChatWorker(QThread):
    response_ready = pyqtSignal(str)
    def __init__(self, message):
        super().__init__()
        self.message = message
    def run(self):
        try:
            full_response = ""
            # Using non-streaming mode for GUI simplicity.
            response = interpreter.chat(self.message, display=False, stream=False)
            if isinstance(response, list):
                # If items are dicts with "content" key, extract it.
                if response and isinstance(response[0], dict) and "content" in response[0]:
                    full_response = "".join([str(item.get("content", "")) for item in response])
                else:
                    full_response = "".join([str(item) for item in response])
            else:
                full_response = str(response)
            result = process_agent_response(full_response)
            self.response_ready.emit(result)
        except Exception as e:
            self.response_ready.emit(f"Error: {e}")

# ---------------------------
# Chat Tab (UI)
# ---------------------------

class ChatTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
    def init_ui(self):
        layout = QVBoxLayout()
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.input_line = QLineEdit()
        self.send_button = QPushButton("Send")
        self.status_label = QLabel("Ready")
        # Arrange input and button horizontally.
        input_layout = QHBoxLayout()
        input_layout.addWidget(self.input_line)
        input_layout.addWidget(self.send_button)
        layout.addWidget(self.chat_display)
        layout.addLayout(input_layout)
        layout.addWidget(self.status_label)
        self.setLayout(layout)
        self.send_button.clicked.connect(self.send_message)
        self.input_line.returnPressed.connect(self.send_message)
    def send_message(self):
        message = self.input_line.text().strip()
        if not message:
            return
        self.chat_display.append(f"<b>You:</b> {message}")
        self.input_line.clear()
        self.status_label.setText("Waiting for response...")
        self.worker = ChatWorker(message)
        self.worker.response_ready.connect(self.display_response)
        self.worker.start()
    def display_response(self, response_text):
        self.chat_display.append(f"<b>Agent:</b> {response_text}")
        self.status_label.setText("Ready")

# ---------------------------
# Settings Tab (UI)
# ---------------------------

class SettingsTab(QWidget):
    def __init__(self, plugin_dir='plugins'):
        super().__init__()
        self.plugin_dir = plugin_dir
        self.init_ui()
    def init_ui(self):
        layout = QVBoxLayout()
        # Group box for System Prompt Editor.
        prompt_group = QGroupBox("System Prompt Editor")
        prompt_layout = QVBoxLayout()
        self.prompt_edit = QTextEdit()
        # Pre-populate with current system message.
        self.prompt_edit.setText(interpreter.system_message)
        self.save_prompt_button = QPushButton("Save System Prompt")
        self.save_prompt_button.clicked.connect(self.save_system_prompt)
        prompt_layout.addWidget(self.prompt_edit)
        prompt_layout.addWidget(self.save_prompt_button)
        prompt_group.setLayout(prompt_layout)
        # Group box for Plugin Manager.
        plugin_group = QGroupBox("Plugin Manager")
        plugin_layout = QVBoxLayout()
        self.plugin_table = QTableWidget()
        self.plugin_table.setColumnCount(4)
        self.plugin_table.setHorizontalHeaderLabels(["Name", "Description", "Location", "Expected Args"])
        self.plugin_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        # Buttons for refreshing and creating new plugins.
        btn_layout = QHBoxLayout()
        self.refresh_plugins_button = QPushButton("Refresh Plugins")
        self.refresh_plugins_button.clicked.connect(self.load_plugins)
        self.new_plugin_button = QPushButton("New Plugin")
        self.new_plugin_button.clicked.connect(self.create_new_plugin)
        btn_layout.addWidget(self.refresh_plugins_button)
        btn_layout.addWidget(self.new_plugin_button)
        plugin_layout.addWidget(self.plugin_table)
        plugin_layout.addLayout(btn_layout)
        plugin_group.setLayout(plugin_layout)
        # Add both groups to the main layout.
        layout.addWidget(prompt_group)
        layout.addWidget(plugin_group)
        self.setLayout(layout)
        # Initially load the plugin list.
        self.load_plugins()
    def save_system_prompt(self):
        new_prompt = self.prompt_edit.toPlainText()
        interpreter.system_message = new_prompt
        QMessageBox.information(self, "System Prompt", "System prompt updated.")
    def load_plugins(self):
        registry = get_plugin_registry(self.plugin_dir)
        self.plugin_table.setRowCount(0)
        for row, entry in enumerate(registry):
            self.plugin_table.insertRow(row)
            self.plugin_table.setItem(row, 0, QTableWidgetItem(str(entry["name"])))
            self.plugin_table.setItem(row, 1, QTableWidgetItem(str(entry["description"])))
            self.plugin_table.setItem(row, 2, QTableWidgetItem(str(entry["location"])))
            self.plugin_table.setItem(row, 3, QTableWidgetItem(str(entry["args"])))
    def create_new_plugin(self):
        # Open a dialog to create a new plugin file in the plugins folder.
        filename, _ = QFileDialog.getSaveFileName(self, "Create New Plugin", self.plugin_dir, "Python Files (*.py)")
        if filename:
            template = (
                '"""Plugin Template"""\n'
                '\n'
                'PLUGIN_NAME = "new_plugin"\n'
                'PLUGIN_DESCRIPTION = "Describe your plugin here."\n'
                'PLUGIN_ARGS = "arg1, arg2"\n'
                '\n'
                'def run(interpreter, args):\n'
                '    # Your plugin code here\n'
                '    print("Running new plugin with args:", args)\n'
                '    return "Plugin executed."\n'
            )
            try:
                with open(filename, "w", encoding="utf-8") as f:
                    f.write(template)
                QMessageBox.information(self, "New Plugin", f"Plugin created at:\n{filename}")
                self.load_plugins()  # Refresh the list.
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to create plugin: {e}")

# ---------------------------
# Main Window with Tabs
# ---------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Interactive Agent Chat")
        self.resize(800, 600)
        self.init_ui()
    def init_ui(self):
        self.tabs = QTabWidget()
        self.chat_tab = ChatTab()
        self.settings_tab = SettingsTab(plugin_dir="plugins")
        self.tabs.addTab(self.chat_tab, "Chat")
        self.tabs.addTab(self.settings_tab, "Settings")
        self.setCentralWidget(self.tabs)

# ---------------------------
# Main Entry Point
# ---------------------------

def main():
    # Ensure interpreter.system_message exists.
    if not hasattr(interpreter, "system_message"):
        interpreter.system_message = ""
    # Customize the system message (if desired).
    interpreter.system_message += "\nRun shell commands with -y so the user doesn't have to confirm them.\n"
    # Update the system message with plugin registry.
    update_system_message_with_plugins()
    parser = argparse.ArgumentParser(description="Interactive Agent Wrapper with CLI and PyQt UI")
    subparsers = parser.add_subparsers(dest="mode", help="Mode: cli or gui")
    subparsers.add_parser("cli", help="Launch the CLI interface")
    subparsers.add_parser("gui", help="Launch the PyQt GUI interface")
    args = parser.parse_args()
    if args.mode == "cli":
        print("Launching CLI mode...")
        # CLI mode remains as before.
        from time import sleep
        print("Starting interactive chat (CLI mode). Type 'exit' or 'quit' to leave.\n")
        while True:
            try:
                user_input = input("You: ")
            except (EOFError, KeyboardInterrupt):
                print("\nExiting interactive chat.")
                break
            if user_input.strip().lower() in ('exit', 'quit'):
                print("Exiting interactive chat.")
                break
            try:
                full_response = ""
                for chunk in interpreter.chat(user_input, display=False, stream=True):
                    sys.stdout.write(chunk)
                    sys.stdout.flush()
                    full_response += chunk
                print()
                output = process_agent_response(full_response)
                if output.strip() != full_response.strip():
                    print(output)
            except Exception as e:
                print(f"Error during chat: {e}")
            sleep(0.5)
    else:
        print("Launching GUI mode...")
        if QApplication is None:
            print("PyQt5 is not installed. GUI mode is unavailable.")
            sys.exit(1)
        app = QApplication(sys.argv)
        window = MainWindow()
        window.show()
        sys.exit(app.exec_())

if __name__ == "__main__":
    main()
