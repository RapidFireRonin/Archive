# ui/tool_editor_dialog.py
import sys
from typing import Optional
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTextEdit,
    QPushButton, QMessageBox, QScrollArea, QWidget
)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt

from core.models import ToolDefinition
from core.tool_manager import ToolManager

class ToolEditorDialog(QDialog):
    def __init__(self, tool_manager: ToolManager, tool_name: str = None, parent=None):
        super().__init__(parent)
        self.tool_manager = tool_manager
        self.existing_tool_name = tool_name # Store the original name if editing
        self.tool_definition: ToolDefinition = None

        if tool_name:
            self.tool_definition = self.tool_manager.get_tool_definition(tool_name)

        self.setWindowTitle(f"{'Edit' if tool_name else 'Add'} Tool")
        self.setMinimumSize(600, 500)

        # Layouts
        main_layout = QVBoxLayout(self)
        form_layout = QVBoxLayout()
        button_layout = QHBoxLayout()

        # Font for code editor
        code_font = QFont("Courier New", 10)

        # --- Tool Name --- -
        name_layout = QHBoxLayout()
        name_label = QLabel("Tool Name (Python Identifier):")
        self.name_input = QLineEdit()
        if self.tool_definition:
            self.name_input.setText(self.tool_definition.name)
        name_layout.addWidget(name_label)
        name_layout.addWidget(self.name_input)
        form_layout.addLayout(name_layout)

        # --- Description --- -
        desc_label = QLabel("Description (for LLM):")
        self.desc_input = QTextEdit()
        self.desc_input.setPlaceholderText("Describe what this tool does and its arguments clearly.")
        if self.tool_definition:
            self.desc_input.setPlainText(self.tool_definition.description)
        self.desc_input.setFixedHeight(60) # Limit height initially
        form_layout.addWidget(desc_label)
        form_layout.addWidget(self.desc_input)

        # --- Function Code --- -
        code_label = QLabel("Function Code (Python):")
        self.code_input = QTextEdit()
        self.code_input.setFont(code_font)
        self.code_input.setAcceptRichText(False)
        self.code_input.setPlaceholderText(
            "# Ensure to import necessary modules (e.g., from agents import function_tool)\n"
            "# Decorate your function with @function_tool\n"
            "# Use type hints for parameters\n"
            "# Add docstrings for description and args\n\n"
            "from agents import function_tool\n\n"
            "@function_tool\n"
            "def my_tool_function(param1: str) -> str:\n"
            "    \"\"\"Description of the tool.\n\n"
            "    Args:\n"
            "        param1: Description of param1.\n"
            "    \"\"\"\n"
            "    # Your tool logic here\n"
            "    result = f'Processed: {param1}'\n"
            "    return result\n"
        )

        tool_code = ""
        if self.tool_definition:
            tool_code = self.tool_manager.get_tool_code(self.tool_definition.name) or ""
        self.code_input.setPlainText(tool_code)

        # Add code editor to a scroll area for potentially long code
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.code_input)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        form_layout.addWidget(code_label)
        form_layout.addWidget(scroll_area) # Add scroll area instead of direct editor

        # --- Buttons --- -
        self.save_button = QPushButton("Save")
        self.cancel_button = QPushButton("Cancel")
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.save_button)

        # Connect signals
        self.save_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

        # Assemble main layout
        main_layout.addLayout(form_layout)
        main_layout.addLayout(button_layout)

    def accept(self):
        name = self.name_input.text().strip()
        description = self.desc_input.toPlainText().strip()
        code = self.code_input.toPlainText()

        if not name:
            QMessageBox.warning(self, "Input Error", "Tool Name cannot be empty.")
            return

        if not name.isidentifier():
            QMessageBox.warning(self, "Input Error", f"Tool Name '{name}' is not a valid Python identifier.")
            return

        if f"def {name}(" not in code:
             reply = QMessageBox.question(self, "Potential Issue",
                                        f"The function definition 'def {name}(...' was not found in the code. "
                                        f"The tool might not load correctly.\n\nProceed saving?",
                                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                        QMessageBox.StandardButton.No)
             if reply == QMessageBox.StandardButton.No:
                  return

        # Check if renaming and if new name conflicts with an existing DIFFERENT tool
        existing_names = [t.name for t in self.tool_manager.get_all_tool_definitions()]
        if self.existing_tool_name and name != self.existing_tool_name and name in existing_names:
             QMessageBox.warning(self, "Conflict", f"A different tool with the name '{name}' already exists.")
             return
        elif not self.existing_tool_name and name in existing_names:
             QMessageBox.warning(self, "Conflict", f"A tool with the name '{name}' already exists.")
             return

        # If editing and name changed, we need to delete the old file/definition first
        # This is complex as agents might reference the old name. Simplest is to prevent renaming?
        # For now, let's handle the simple case where add_or_update handles overwriting the code file
        # and updating the definition. Renaming needs more careful handling (or disallowing it here). 
        # Let's disallow renaming for simplicity in this example.
        if self.existing_tool_name and name != self.existing_tool_name:
             QMessageBox.warning(self, "Rename Not Supported", "Renaming tools via this dialog is not currently supported. Please delete and recreate if needed.")
             # Or implement delete old + add new logic carefully
             return

        saved_tool = self.tool_manager.add_or_update_tool(name, description, code)

        if saved_tool:
            self.tool_definition = saved_tool # Update internal definition on success
            QMessageBox.information(self, "Success", f"Tool '{name}' saved successfully.")
            super().accept() # Close the dialog
        else:
            QMessageBox.critical(self, "Error", f"Failed to save tool '{name}'. Check console for details.")
            # Keep the dialog open

    def get_tool_definition(self) -> Optional[ToolDefinition]:
        # Returns the saved/updated definition if dialog was accepted
        return self.tool_definition
