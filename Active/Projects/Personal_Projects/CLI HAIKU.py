import sys
import os
import time
import json
import logging
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QTextEdit, QLineEdit, QPushButton
from PyQt5.QtGui import QColor
import anthropic
import keyboard

# Setup basic logging
logging.basicConfig(level=logging.DEBUG, filename='app.log', filemode='w',
                    format='%(name)s - %(levelname)s - %(message)s')

# Initialize the Anthropi client with an API key
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

class ChatInterface(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()
        self.text_display = QTextEdit()
        self.text_display.setReadOnly(True)
        layout.addWidget(self.text_display)
        self.input_field = QLineEdit()
        self.input_field.returnPressed.connect(self.send_message)
        layout.addWidget(self.input_field)
        self.send_button = QPushButton('Send')
        self.send_button.clicked.connect(self.send_message)
        layout.addWidget(self.send_button)
        self.setLayout(layout)
        self.setWindowTitle('Hotkey Command Interface')

    def send_message(self):
        user_text = self.input_field.text().strip()
        if not user_text:
            self.display_message("Please enter a command.", "error")
            return
        self.input_field.clear()
        self.process_command(user_text)

    def display_message(self, message, sender):
        color_map = {"user": "blue", "bot": "green", "error": "red"}
        self.text_display.setTextColor(QColor(color_map.get(sender, "black")))
        self.text_display.append(f"{sender.title()}: {message}")

    def process_command(self, command):
        """Process the command through the Anthropic API and convert response to JSON hotkeys."""
        try:
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=4096,
                temperature=0.5,
                system="Execute tasks using keyboard hotkeys only using hte keyboard python module. No other text output.",
                messages=[{"role": "user", "content": command}]
            )
            if hasattr(response, 'content') and isinstance(response.content, list):
                hotkey_sequence = [cmd.strip() for cmd in response.content[0].text.split(';') if cmd.strip()]
                json_output = json.dumps({'hotkeys': hotkey_sequence}, indent=4)
                self.display_message("JSON output generated successfully.", "bot")
                self.display_message(json_output, "bot")
            else:
                self.display_message("No executable commands were received.", "bot")
        except Exception as e:
            self.display_message(f"API call failed with error: {str(e)}", "error")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    chat_interface = ChatInterface()
    chat_interface.show()
    sys.exit(app.exec_())
