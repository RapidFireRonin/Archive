import sys
import os
import json
import traceback

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QLineEdit, QPushButton, QScrollArea, QFrame, QLabel, QCheckBox, QSpacerItem,
    QSizePolicy, QComboBox, QPlainTextEdit, QDialog, QDialogButtonBox, QFormLayout,
    QMessageBox, QSplitter, QGroupBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

# Local Imports
from openai_agent_sdk import Agent, Runner, function_tool, KPipeline
from openai_agent_sdk.tool_manager import load_custom_tools, save_custom_tools, ensure_default_tools, create_custom_tool, available_tools
from openai_agent_sdk.workers import AgentWorker, PipInstallThread, AIToolGenerator
from constants import KOKORO_VOICES, CUSTOM_TOOLS_FILE

import openai

class MainWindow(QMainWindow):
    tools_updated = pyqtSignal()

    def __init__(self):
        super().__init__()
        print("MainWindow initializing...")
        self.editing_tool_index = None
        self.agent_worker = None
        self.install_thread = None
        self.ai_thread = None
        self.tts_pipeline = None

        # Initialize TTS pipeline
        self.initialize_tts()

        load_custom_tools()
        self._init_ui()
        self.tools_updated.connect(self.rebuild_tools_ui)
        print("MainWindow __init__ finished.")

    def initialize_tts(self):
        """Initializes the TTS pipeline if available."""
        try:
            if KPipeline is not None:
                self.tts_pipeline = KPipeline()
                print("Successfully initialized TTS pipeline.")
            else:
                print("Warning: TTS not available - KPipeline not found")
        except ImportError:
            print("Warning: TTS not available - Failed to import KPipeline")
        except Exception as e:
            print(f"Error initializing TTS: {e}")

    def _init_ui(self):
        """Initializes the user interface components."""
        print("Initializing UI...")
        self.setWindowTitle("AI Agent Interface")
        self.setGeometry(100, 100, 900, 700)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # Chat Interface
        chat_pane = QWidget()
        chat_layout = QVBoxLayout(chat_pane)

        self.conversation_display = QTextEdit()
        self.conversation_display.setReadOnly(True)
        self.conversation_display.setFont(QFont("Consolas", 10))
        chat_layout.addWidget(self.conversation_display)

        input_layout = QHBoxLayout()
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Enter your query here...")
        self.user_input.returnPressed.connect(self.send_query)
        input_layout.addWidget(self.user_input)

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_query)
        input_layout.addWidget(self.send_button)
        chat_layout.addLayout(input_layout)

        # Settings and Tools
        settings_tools_pane = QWidget()
        settings_tools_layout = QVBoxLayout(settings_tools_pane)

        tools_group = QGroupBox("Tools Management")
        tools_group_layout = QVBoxLayout()

        self.tools_scroll_area = QScrollArea()
        self.tools_scroll_area.setWidgetResizable(True)
        self.tools_widget = QWidget()
        self.tools_layout = QVBoxLayout(self.tools_widget)
        self.tools_layout.setAlignment(Qt.AlignTop)
        self.tools_scroll_area.setWidget(self.tools_widget)
        tools_group_layout.addWidget(self.tools_scroll_area)

        tool_button_layout = QHBoxLayout()
        self.add_tool_button = QPushButton("Add New Tool")
        self.add_tool_button.clicked.connect(self.open_tool_editor)
        tool_button_layout.addWidget(self.add_tool_button)

        self.generate_tool_button = QPushButton("Generate Tool with AI")
        self.generate_tool_button.clicked.connect(self.open_ai_tool_generator)
        tool_button_layout.addWidget(self.generate_tool_button)

        tools_group_layout.addLayout(tool_button_layout)
        tools_group.setLayout(tools_group_layout)
        settings_tools_layout.addWidget(tools_group)

        # Advanced Settings
        self.advanced_options_group = QGroupBox("Advanced Settings")
        self.advanced_options_group.setCheckable(True)
        self.advanced_options_group.setChecked(False)
        advanced_options_layout = QVBoxLayout()

        kokoro_layout = QHBoxLayout()
        kokoro_layout.addWidget(QLabel("Kokoro Voice:"))
        self.voice_selector = QComboBox()
        self.voice_selector.addItems(KOKORO_VOICES)
        kokoro_layout.addWidget(self.voice_selector)
        advanced_options_layout.addLayout(kokoro_layout)

        pip_layout = QHBoxLayout()
        self.pip_input = QLineEdit()
        self.pip_input.setPlaceholderText("Enter package name to install (e.g., requests)")
        pip_layout.addWidget(self.pip_input)
        self.pip_install_button = QPushButton("Install Package")
        self.pip_install_button.clicked.connect(self.install_package)
        pip_layout.addWidget(self.pip_install_button)
        advanced_options_layout.addLayout(pip_layout)
        self.pip_status_label = QLabel("")
        advanced_options_layout.addWidget(self.pip_status_label)

        self.advanced_options_group.setLayout(advanced_options_layout)
        settings_tools_layout.addWidget(self.advanced_options_group)

        settings_tools_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(chat_pane)
        splitter.addWidget(settings_tools_pane)
        splitter.setSizes([600, 300])

        main_layout.addWidget(splitter)
        self.rebuild_tools_ui()
        print("UI Initialization complete.")

    def send_query(self):
        """Sends the user's query to the agent worker thread."""
        query = self.user_input.text().strip()
        if not query:
            return

        self.log_output(f"You: {query}")
        self.user_input.clear()
        self.send_button.setEnabled(False)  # Disable send button during processing

        # Terminate existing worker if it's running
        if self.agent_worker and self.agent_worker.isRunning():
            self.log_output("Agent: Processing previous request...")
            return

        # Start the agent worker
        self.agent_worker = AgentWorker(query)
        self.agent_worker.agent_response.connect(self.handle_agent_response)
        self.agent_worker.error_occurred.connect(self.handle_agent_error)
        self.agent_worker.finished.connect(self.on_agent_finished)  # Re-enable button
        self.agent_worker.start()

    def handle_agent_response(self, response):
        """Handles the agent's response to the user's query."""
        self.log_output(f"Agent: {response}")
        
        # Try to convert response to speech if TTS is available
        if self.tts_pipeline:
            try:
                wav = self.tts_pipeline(response)
                # TODO: Play the audio (you'll need to implement audio playback)
            except Exception as e:
                print(f"TTS error: {e}")

    def handle_agent_error(self, error):
        """Handles any errors that occur during agent processing."""
        self.log_output(f"Agent Error: {error}")
        QMessageBox.critical(self, "Agent Error", f"An error occurred: {error}")

    def on_agent_finished(self):
        """Re-enables the send button after the agent worker finishes."""
        self.send_button.setEnabled(True)
        self.agent_worker = None

    def rebuild_tools_ui(self):
        """Rebuilds the tools UI based on the current list of available tools."""
        # Clear the existing tools layout
        while self.tools_layout.count():
            child = self.tools_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        # Add the available tools to the layout
        for tool in available_tools:
            tool_frame = QFrame()
            tool_frame.setFrameShape(QFrame.StyledPanel)
            tool_layout = QHBoxLayout(tool_frame)

            # Create checkbox for tool enable/disable
            checkbox = QCheckBox(tool.get("name", "Unnamed Tool"))
            checkbox.setChecked(tool.get("enabled", True))
            checkbox.stateChanged.connect(lambda state, tool=tool: self.toggle_tool_enabled(tool, state == Qt.Checked))
            tool_layout.addWidget(checkbox)

            # Add description label
            description = tool.get("description", "No description")
            tool_layout.addWidget(QLabel(f"- {description[:50]}{'...' if len(description) > 50 else ''}"))

            # Add edit button
            edit_button = QPushButton("Edit")
            edit_button.clicked.connect(lambda _, tool=tool: self.open_tool_editor(tool))
            tool_layout.addWidget(edit_button)

            # Add delete button
            delete_button = QPushButton("Delete")
            delete_button.clicked.connect(lambda _, tool=tool: self.delete_tool(tool))
            tool_layout.addWidget(delete_button)

            self.tools_layout.addWidget(tool_frame)

    def toggle_tool_enabled(self, tool, enabled):
        """Toggles the enabled state of a tool."""
        tool["enabled"] = enabled
        save_custom_tools()
        self.rebuild_tools_ui()

    def delete_tool(self, tool):
        """Deletes a tool from the list."""
        if tool.get("is_default", False):
            QMessageBox.warning(self, "Cannot Delete", "Default tools cannot be deleted.")
            return

        reply = QMessageBox.question(self, "Confirm Deletion",
                                     f"Are you sure you want to delete the tool '{tool.get('name', 'N/A')}'?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

        if reply == QMessageBox.Yes:
            available_tools.remove(tool)
            save_custom_tools()
            self.rebuild_tools_ui()

    def open_tool_editor(self, tool=None):
        """Opens the tool editor dialog for the given tool."""
        # Create the dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("Tool Editor")

        # Create the form layout
        form_layout = QFormLayout()
        dialog.setLayout(form_layout)

        # Add the tool name field
        name_field = QLineEdit()
        if tool:
            name_field.setText(tool.get("name", "Unnamed Tool"))
        form_layout.addRow("Tool Name:", name_field)

        # Add the tool description field
        description_field = QPlainTextEdit()
        if tool:
            description_field.setPlainText(tool.get("description", ""))
        form_layout.addRow("Tool Description:", description_field)

        # Add the tool code field
        code_field = QPlainTextEdit()
        if tool:
            code_field.setPlainText(tool.get("code", ""))
        form_layout.addRow("Tool Code:", code_field)

        # Add the buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        form_layout.addRow("", button_box)

        # Show the dialog
        if dialog.exec_() == QDialog.Accepted:
            # Get the tool name, description, and code
            tool_name = name_field.text().strip()
            tool_description = description_field.toPlainText().strip()
            tool_code = code_field.toPlainText().strip()

            if not tool_name or not tool_description or not tool_code:
                QMessageBox.warning(self, "Missing Information",
                                  "Please provide a name, description, and code for the tool.")
                return

            # Create or update the tool
            if tool:
                tool["name"] = tool_name
                tool["description"] = tool_description
                tool["code"] = tool_code
            else:
                create_custom_tool(tool_code, tool_name, tool_description)

            # Save the custom tools
            save_custom_tools()

            # Rebuild the tools UI
            self.rebuild_tools_ui()

    def open_ai_tool_generator(self):
        """Opens the AI tool generator dialog."""
        # Create the dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("AI Tool Generator")

        # Create the form layout
        form_layout = QFormLayout()
        dialog.setLayout(form_layout)

        # Add the tool description field
        description_field = QPlainTextEdit()
        description_field.setPlaceholderText("Enter a description of the tool you want to generate...")
        form_layout.addRow("Tool Description:", description_field)

        # Add the buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        form_layout.addRow("", button_box)

        # Show the dialog
        if dialog.exec_() == QDialog.Accepted:
            # Get the tool description
            tool_description = description_field.toPlainText().strip()
            if not tool_description:
                QMessageBox.warning(self, "Empty Description", "Please enter a description for the tool.")
                return

            # Start the AI tool generator
            self.ai_thread = AIToolGenerator(tool_description)
            self.ai_thread.tool_generated.connect(self.handle_generated_tool)
            self.ai_thread.error_occurred.connect(self.handle_ai_error)
            self.ai_thread.finished.connect(self.on_ai_finished)
            self.ai_thread.start()

    def handle_generated_tool(self, name, description, code):
        """Handles the generated tool code."""
        # Create the custom tool
        create_custom_tool(code, name, description)
        save_custom_tools()
        self.rebuild_tools_ui()
        QMessageBox.information(self, "Tool Generated", f"Successfully generated tool: {name}")

    def handle_ai_error(self, error):
        """Handles errors from the AI tool generator."""
        QMessageBox.critical(self, "AI Error", f"Failed to generate tool: {error}")

    def on_ai_finished(self):
        """Handles the completion of the AI tool generation."""
        self.ai_thread = None

    def install_package(self):
        """Installs the package specified in the pip input field."""
        package_name = self.pip_input.text()
        if not package_name:
            return

        # Start the pip install thread
        self.install_thread = PipInstallThread(package_name)
        self.install_thread.installation_finished.connect(self.on_installation_finished)
        self.install_thread.start()

        # Disable the install button during installation
        self.pip_install_button.setEnabled(False)

    def on_installation_finished(self, success):
        """Handles the result of the package installation."""
        if success:
            self.pip_status_label.setText("Installation successful!")
        else:
            self.pip_status_label.setText("Installation failed!")

        # Re-enable the install button
        self.pip_install_button.setEnabled(True)

    def log_output(self, message):
        """Appends the given message to the conversation display."""
        self.conversation_display.append(message)

    def closeEvent(self, event):
        """Handles the window close event."""
        if self.agent_worker and self.agent_worker.isRunning():
            self.agent_worker.terminate()
        if self.install_thread and self.install_thread.isRunning():
            self.install_thread.terminate()
        if self.ai_thread and self.ai_thread.isRunning():
            self.ai_thread.terminate()
        event.accept()

    def showEvent(self, event):
        """Handles the window show event."""
        self.rebuild_tools_ui()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
