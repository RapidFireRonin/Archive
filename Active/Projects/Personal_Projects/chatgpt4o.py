import sys
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import QApplication, QMainWindow, QTextEdit, QLineEdit, QPushButton, QVBoxLayout, QWidget, QLabel, QMessageBox, QColorDialog, QDialog, QDialogButtonBox, QFormLayout, QPushButton
import openai
from PyQt5.QtGui import QColor
import os

# Thread to handle OpenAI responses
class ChatThread(QThread):
    response_signal = pyqtSignal(str)

    def __init__(self, prompt):
        super().__init__()
        self.prompt = prompt

    def run(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            self.response_signal.emit("OPENAI_API_KEY environment variable is not set.")
            return
        
        openai.api_key = api_key

        try:
            response = openai.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You automate."},
                    {"role": "user", "content": self.prompt}
                ]
            )
            message = response.choices[0].message.content
            self.response_signal.emit(message)
        except Exception as e:
            self.response_signal.emit(f"API Error: {str(e)}")

# Settings dialog for customizing colors
class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.layout = QFormLayout(self)

        self.user_color_button = QPushButton("Select User Color")
        self.user_color_button.clicked.connect(self.select_user_color)
        self.layout.addRow("User Message Color:", self.user_color_button)

        self.assistant_color_button = QPushButton("Select Assistant Color")
        self.assistant_color_button.clicked.connect(self.select_assistant_color)
        self.layout.addRow("Assistant Message Color:", self.assistant_color_button)

        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.layout.addRow(self.button_box)

        self.user_color = "#0000FF"  # Default to blue
        self.assistant_color = "#008000"  # Default to green

    def select_user_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.user_color = color.name()

    def select_assistant_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.assistant_color = color.name()

    def get_colors(self):
        return self.user_color, self.assistant_color

# Main application window
class ChatGPTClone(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("ChatGPT Clone")
        self.setGeometry(100, 100, 800, 600)

        self.layout = QVBoxLayout()

        self.label = QLabel("Enter your message:")
        self.layout.addWidget(self.label)

        self.textbox = QLineEdit(self)
        self.layout.addWidget(self.textbox)

        self.button = QPushButton("Send", self)
        self.button.clicked.connect(self.send_message)
        self.layout.addWidget(self.button)

        self.settings_button = QPushButton("Settings", self)
        self.settings_button.clicked.connect(self.open_settings)
        self.layout.addWidget(self.settings_button)

        self.conversation_display = QTextEdit(self)
        self.conversation_display.setReadOnly(True)
        self.layout.addWidget(self.conversation_display)

        container = QWidget()
        container.setLayout(self.layout)
        self.setCentralWidget(container)

        self.user_color = "#0000FF"  # Default to blue
        self.assistant_color = "#008000"  # Default to green

    def send_message(self):
        user_input = self.textbox.text()
        if not user_input:
            QMessageBox.warning(self, "Input Error", "Please enter a message.")
            return

        self.append_message(f"You: {user_input}", self.user_color)
        self.textbox.clear()

        self.chat_thread = ChatThread(user_input)
        self.chat_thread.response_signal.connect(self.display_response)
        self.chat_thread.start()

    def display_response(self, response):
        self.append_message(f"Assistant: {response}", self.assistant_color)

    def append_message(self, message, color):
        self.conversation_display.append(f'<span style="color:{color};">{message}</span>')

    def open_settings(self):
        dialog = SettingsDialog(self)
        if dialog.exec_():
            self.user_color, self.assistant_color = dialog.get_colors()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ChatGPTClone()
    window.show()
    sys.exit(app.exec_())
