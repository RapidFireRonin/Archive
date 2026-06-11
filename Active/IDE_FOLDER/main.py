import sys
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QTextEdit, QLineEdit, QPushButton, QLabel, QFileDialog, QMessageBox
from PyQt6.QtCore import Qt
from chat_memory import ChatMemory
from openai_agent import OpenAIAgent
from file_tool import FileTool
from brave_search import BraveSearch
import os

MEMORY_FILE = os.path.join(os.path.dirname(__file__), 'chat_history.json')
SANDBOX_DIR = r"C:\Users\Garrett\Desktop\HIERARCHY\Projects\Active\IDE_FOLDER"

# You must set your OpenAI and Brave API keys as environment variables
OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
BRAVE_API_KEY = os.environ.get('BRAVE_API_KEY', '')

class AgenticIDE(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Agentic Coding Flow")
        self.resize(700, 600)
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.layout.addWidget(QLabel("Chat History:"))
        self.layout.addWidget(self.chat_display)

        self.prompt_input = QLineEdit()
        self.prompt_input.setPlaceholderText("Type your prompt and press Enter...")
        self.layout.addWidget(self.prompt_input)

        self.send_button = QPushButton("Send")
        self.layout.addWidget(self.send_button)

        self.file_button = QPushButton("Open File Tool")
        self.layout.addWidget(self.file_button)

        # Initialize tools
        self.memory = ChatMemory(MEMORY_FILE)
        self.agent = OpenAIAgent(OPENAI_API_KEY)
        self.file_tool = FileTool(SANDBOX_DIR)
        self.brave_search = BraveSearch(BRAVE_API_KEY)

        self.load_history()
        self.send_button.clicked.connect(self.send_message)
        self.prompt_input.returnPressed.connect(self.send_message)
        self.file_button.clicked.connect(self.open_file_tool)

    def load_history(self):
        history = self.memory.load_history()
        for msg in history:
            self.append_chat(msg["role"], msg["content"])

    def append_chat(self, role, content):
        self.chat_display.append(f"<b>{role.capitalize()}:</b> {content}")

    def send_message(self):
        prompt = self.prompt_input.text().strip()
        if not prompt:
            return
        self.append_chat("user", prompt)
        self.memory.append_message("user", prompt)
        self.prompt_input.clear()
        QApplication.processEvents()
        try:
            history = self.memory.load_history()
            response = self.agent.chat(history)
            self.append_chat("assistant", response)
            self.memory.append_message("assistant", response)
        except Exception as e:
            self.append_chat("system", f"Error: {e}")

    def open_file_tool(self):
        # Simple file open example (sandboxed)
        file_path, _ = QFileDialog.getOpenFileName(self, "Open File", SANDBOX_DIR)
        if file_path:
            try:
                rel_path = os.path.relpath(file_path, SANDBOX_DIR)
                content = self.file_tool.read_file(rel_path)
                QMessageBox.information(self, "File Contents", content[:1000])
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AgenticIDE()
    window.show()
    sys.exit(app.exec())
