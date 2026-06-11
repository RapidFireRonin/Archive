import sys
import json  # For parsing model config
from typing import Optional
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTextEdit,
    QPushButton, QMessageBox, QListWidget, QListWidgetItem, QSplitter,
    QGroupBox, QScrollArea, QWidget
)
from PyQt6.QtCore import Qt

from core.models import AgentDefinition
from core.agent_manager import AgentManager
from core.tool_manager import ToolManager

AVAILABLE_MODELS = ["o3-mini", "gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"]

class AgentEditorDialog(QDialog):
    def __init__(self, agent_manager: AgentManager, tool_manager: ToolManager,
                 agent_def_to_edit: Optional[AgentDefinition] = None, parent=None):
        super().__init__(parent)
        self.agent_manager = agent_manager
        self.tool_manager = tool_manager
        self.agent_definition: Optional[AgentDefinition] = agent_def_to_edit
        self.existing_agent_name = agent_def_to_edit.name if agent_def_to_edit else None

        self.setWindowTitle(f"{'Edit' if self.agent_definition else 'Add'} Agent")
        self.setMinimumSize(700, 600)

        main_layout = QVBoxLayout(self)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        left_widget = QWidget()
        right_widget = QWidget()
        form_layout = QVBoxLayout(left_widget)
        selection_layout = QVBoxLayout(right_widget)
        button_layout = QHBoxLayout()

        # Agent Name
        name_layout = QHBoxLayout()
        name_label = QLabel("Agent Name (Identifier):")
        self.name_input = QLineEdit()
        if self.agent_definition:
            self.name_input.setText(self.agent_definition.name)
        name_layout.addWidget(name_label)
        name_layout.addWidget(self.name_input)
        form_layout.addLayout(name_layout)

        # Instructions
        instr_label = QLabel("Instructions (System Prompt):")
        self.instr_input = QTextEdit()
        self.instr_input.setPlaceholderText("Define the agent's role, capabilities, and personality.")
        if self.agent_definition:
            self.instr_input.setPlainText(self.agent_definition.instructions)
        form_layout.addWidget(instr_label)
        form_layout.addWidget(self.instr_input)

        # Model Config
        model_config_layout = QHBoxLayout()
        model_label = QLabel("Model Name:")
        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("e.g., o3-mini, gpt-4-turbo")
        default_model = self.agent_definition.model_config.get("model", "o3-mini") if self.agent_definition else "o3-mini"
        self.model_input.setText(default_model)
        model_config_layout.addWidget(model_label)
        model_config_layout.addWidget(self.model_input)
        form_layout.addLayout(model_config_layout)

        # Tools
        tools_group = QGroupBox("Available Tools")
        tools_layout = QVBoxLayout(tools_group)
        self.tools_list = QListWidget()
        self.tools_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        all_tools = self.tool_manager.get_all_tool_definitions()
        selected_tool_names = set(self.agent_definition.tool_names if self.agent_definition else [])
        for tool in all_tools:
            item = QListWidgetItem(f"{tool.name} ({tool.description[:30]}...)")
            item.setData(Qt.ItemDataRole.UserRole, tool.name)
            self.tools_list.addItem(item)
            if tool.name in selected_tool_names:
                item.setSelected(True)
        tools_layout.addWidget(self.tools_list)
        selection_layout.addWidget(tools_group)

        # Handoffs
        handoffs_group = QGroupBox("Available Handoff Agents")
        handoffs_layout = QVBoxLayout(handoffs_group)
        self.handoffs_list = QListWidget()
        self.handoffs_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        all_agents = self.agent_manager.get_all_agent_definitions()
        selected_handoff_names = set(self.agent_definition.handoff_agent_names if self.agent_definition else [])
        for agent in all_agents:
            if self.existing_agent_name and agent.name == self.existing_agent_name:
                continue
            item = QListWidgetItem(agent.name)
            item.setData(Qt.ItemDataRole.UserRole, agent.name)
            self.handoffs_list.addItem(item)
            if agent.name in selected_handoff_names:
                item.setSelected(True)
        handoffs_layout.addWidget(self.handoffs_list)
        selection_layout.addWidget(handoffs_group)

        # Buttons
        self.save_button = QPushButton("Save")
        self.cancel_button = QPushButton("Cancel")
        button_layout.addStretch()
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.save_button)
        self.save_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

        # Layout assembly
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([400, 300])
        main_layout.addWidget(splitter)
        main_layout.addLayout(button_layout)

        # Default tools for new agents
        if not self.agent_definition:
            default_tools = ["open_interpreter_tool", "browser_use_tool"]
            for i in range(self.tools_list.count()):
                item = self.tools_list.item(i)
                if item.text().startswith(tuple(default_tools)):
                    item.setSelected(True)

    def accept(self):
        name = self.name_input.text().strip()
        instructions = self.instr_input.toPlainText().strip()
        model_name = self.model_input.text().strip() or "o3-mini"

        if not name:
            QMessageBox.warning(self, "Input Error", "Agent Name cannot be empty.")
            return

        if not name.isidentifier():
            QMessageBox.warning(self, "Input Error", f"Agent Name '{name}' is not a valid Python identifier.")
            return

        existing_names = [a.name for a in self.agent_manager.get_all_agent_definitions()]
        if self.existing_agent_name and name != self.existing_agent_name and name in existing_names:
            QMessageBox.warning(self, "Conflict", f"A different agent with the name '{name}' already exists.")
            return
        elif not self.existing_agent_name and name in existing_names:
            QMessageBox.warning(self, "Conflict", f"An agent with the name '{name}' already exists.")
            return

        if self.existing_agent_name and name != self.existing_agent_name:
            QMessageBox.warning(self, "Rename Not Supported", "Renaming agents via this dialog is not currently supported.")
            return

        selected_tools = [self.tools_list.item(i).data(Qt.ItemDataRole.UserRole)
                          for i in range(self.tools_list.count()) if self.tools_list.item(i).isSelected()]

        selected_handoffs = [self.handoffs_list.item(i).data(Qt.ItemDataRole.UserRole)
                             for i in range(self.handoffs_list.count()) if self.handoffs_list.item(i).isSelected()]

        agent_data = {
            "name": name,
            "instructions": instructions,
            "model_config": {"model": model_name},
            "tool_names": selected_tools,
            "handoff_agent_names": selected_handoffs
        }

        try:
            agent_def = AgentDefinition(**agent_data)
        except Exception as e:
            QMessageBox.critical(self, "Validation Error", f"Could not create agent definition: {e}")
            return

        if self.agent_manager.add_or_update_agent(agent_def):
            self.agent_definition = agent_def
            QMessageBox.information(self, "Success", f"Agent '{name}' saved successfully.")
            super().accept()
        else:
            QMessageBox.critical(self, "Error", f"Failed to save agent '{name}'. Check console for details.")

    def get_agent_definition(self) -> Optional[AgentDefinition]:
        return self.agent_definition