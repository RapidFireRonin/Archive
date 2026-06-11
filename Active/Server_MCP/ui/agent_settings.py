from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget, QLineEdit, QLabel, QMessageBox
from agent_manager import load_agents, save_agents

class AgentSettingsDialog(QDialog):
    def __init__(self, agents, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Agent Manager")
        self.resize(400, 350)
        self.agents = agents.copy()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        self.list_widget = QListWidget()
        for agent in self.agents:
            self.list_widget.addItem(agent["name"])
        layout.addWidget(QLabel("Agents:"))
        layout.addWidget(self.list_widget)
        # Add/Edit/Delete buttons
        btn_row = QHBoxLayout()
        add_btn = QPushButton("Add")
        edit_btn = QPushButton("Edit")
        del_btn = QPushButton("Delete")
        add_btn.clicked.connect(self.add_agent)
        edit_btn.clicked.connect(self.edit_agent)
        del_btn.clicked.connect(self.delete_agent)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(edit_btn)
        btn_row.addWidget(del_btn)
        layout.addLayout(btn_row)
        self.setLayout(layout)

    def add_agent(self):
        name, ok = QInputDialog.getText(self, "Add Agent", "Agent Name:")
        if ok and name:
            agent = {"name": name, "description": "", "enabled_tools": []}
            self.agents.append(agent)
            self.list_widget.addItem(name)
            save_agents(self.agents)

    def edit_agent(self):
        idx = self.list_widget.currentRow()
        if idx < 0:
            QMessageBox.warning(self, "No selection", "Select an agent to edit.")
            return
        agent = self.agents[idx]
        name, ok = QInputDialog.getText(self, "Edit Agent", "Agent Name:", text=agent["name"])
        if ok and name:
            agent["name"] = name
            self.agents[idx] = agent
            self.list_widget.item(idx).setText(name)
            save_agents(self.agents)

    def delete_agent(self):
        idx = self.list_widget.currentRow()
        if idx < 0:
            QMessageBox.warning(self, "No selection", "Select an agent to delete.")
            return
        del self.agents[idx]
        self.list_widget.takeItem(idx)
        save_agents(self.agents)
