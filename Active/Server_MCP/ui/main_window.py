import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QListWidget, QLabel, QAction, QDialog
)
from PyQt5.QtCore import Qt
from .agent_settings import AgentSettingsDialog
from agent_manager import load_agents
import requests

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Desktop Agent (MCP + Open Interpreter)")
        self.resize(700, 600)
        self.current_agent = None
        self.agents = load_agents()
        self.init_ui()

    def init_ui(self):
        central = QWidget()
        layout = QVBoxLayout()
        # Chat display
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display)
        # Input row
        input_row = QHBoxLayout()
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Type your prompt here...")
        send_btn = QPushButton("Send")
        send_btn.clicked.connect(self.send_prompt)
        input_row.addWidget(self.input_box)
        input_row.addWidget(send_btn)
        layout.addLayout(input_row)
        # Settings button
        settings_btn = QPushButton("Agent Settings")
        settings_btn.clicked.connect(self.open_settings)
        layout.addWidget(settings_btn, alignment=Qt.AlignRight)
        central.setLayout(layout)
        self.setCentralWidget(central)
        self.statusBar().showMessage("Ready")
        # Menu
        menubar = self.menuBar()
        file_menu = menubar.addMenu("File")
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        # Load first agent if available
        if self.agents:
            self.current_agent = self.agents[0]
        else:
            self.current_agent = None

    def append_message(self, who, text):
        self.chat_display.append(f"<b>{who}:</b> {text}")

    def send_prompt(self):
        prompt = self.input_box.text().strip()
        if not prompt or not self.current_agent:
            return
        self.append_message("You", prompt)
        self.input_box.clear()
        try:
            # Send to MCP server (assuming HTTP API at localhost:8000)
            response = requests.post(
                "http://localhost:8000/chat", json={"message": prompt, "agent": self.current_agent["name"]}
            )
            if response.ok:
                answer = response.json().get("response", "(No response)")
            else:
                answer = f"Error: {response.status_code} {response.text}"
        except Exception as e:
            answer = f"Error: {e}"
        self.append_message(self.current_agent["name"], answer)

    def open_settings(self):
        dlg = AgentSettingsDialog(self.agents, self)
        if dlg.exec_():
            self.agents = load_agents()
            if self.agents:
                self.current_agent = self.agents[0]
            else:
                self.current_agent = None
