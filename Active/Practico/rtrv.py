import sys
import json
import requests
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
    QLineEdit, QPushButton, QTextEdit, QLabel, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

class ApiWorker(QThread):
    """Worker thread to handle the API request without freezing the UI"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, api_key, prompt, device_id=None):
        super().__init__()
        self.api_key = api_key
        self.prompt = prompt
        self.device_id = device_id

    def run(self):
        url = "https://mcp.rtrvr.ai"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # We use the 'planner' tool for natural language prompts
        payload = {
            "tool": "planner",
            "params": {
                "user_input": self.prompt,
                "max_steps": 10
            }
        }

        # Include deviceId if provided
        if self.device_id:
            payload["deviceId"] = self.device_id

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            self.finished.emit(response.json())
        except Exception as e:
            self.error.emit(str(e))

class RtrvrApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('rtrvr.ai Browser Controller')
        self.setGeometry(100, 100, 600, 500)

        layout = QVBoxLayout()

        # --- Configuration Section ---
        config_layout = QVBoxLayout()
        
        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("Enter your rtrvr_ API Key here...")
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        
        self.device_id_input = QLineEdit()
        self.device_id_input.setPlaceholderText("Device ID (Optional - leave blank for default)")

        config_layout.addWidget(QLabel("API Key:"))
        config_layout.addWidget(self.api_key_input)
        config_layout.addWidget(QLabel("Device ID:"))
        config_layout.addWidget(self.device_id_input)
        
        layout.addLayout(config_layout)

        # --- Prompt Section ---
        layout.addWidget(QLabel("AI Command (Prompt):"))
        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText("e.g., Go to ChatGPT, ask about top restaurants in SF, and extract the response")
        self.prompt_input.setFixedHeight(100)
        layout.addWidget(self.prompt_input)

        # --- Execute Button ---
        self.run_btn = QPushButton("Execute Tool (Planner)")
        self.run_btn.setStyleSheet("background-color: #007AFF; color: white; font-weight: bold; padding: 10px;")
        self.run_btn.clicked.connect(self.handle_execution)
        layout.addWidget(self.run_btn)

        # --- Output Section ---
        layout.addWidget(QLabel("API Response:"))
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        self.output_area.setStyleSheet("background-color: #1E1E1E; color: #00FF00; font-family: Courier;")
        layout.addWidget(self.output_area)

        self.setLayout(layout)

    def handle_execution(self):
        api_key = self.api_key_input.text().strip()
        prompt = self.prompt_input.toPlainText().strip()
        device_id = self.device_id_input.text().strip()

        if not api_key:
            self.output_area.setText("Error: Please enter an API Key.")
            return
        if not prompt:
            self.output_area.setText("Error: Please enter a prompt.")
            return

        self.output_area.setText("Sending command to browser...")
        self.run_btn.setEnabled(False)

        # Start Thread
        self.worker = ApiWorker(api_key, prompt, device_id if device_id else None)
        self.worker.finished.connect(self.on_success)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def on_success(self, data):
        self.run_btn.setEnabled(True)
        formatted_json = json.dumps(data, indent=4)
        self.output_area.setText(formatted_json)

    def on_error(self, error_msg):
        self.run_btn.setEnabled(True)
        self.output_area.setText(f"API Error:\n{error_msg}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = RtrvrApp()
    ex.show()
    sys.exit(app.exec())