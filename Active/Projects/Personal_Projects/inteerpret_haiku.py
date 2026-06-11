import sys
import os
import subprocess
import pyautogui
import time
import logging
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QTextEdit, QLineEdit, QPushButton
from PyQt5.QtGui import QColor
import anthropic

# Setup logging
logging.basicConfig(level=logging.DEBUG, filename='app.log', filemode='w',
                    format='%(name)s - %(levelname)s - %(message)s')

# Initialize the Anthropi client
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def execute_command(command):
    """Decide whether to use subprocess or pyautogui based on the command type."""
    if command.startswith("gui::"):
        # Remove the identifier and execute GUI actions with pyautogui
        command = command[5:]  # strip the gui:: prefix
        pyautogui_commands(command)
    else:
        # Use subprocess for command line operations
        try:
            result = subprocess.run(command, shell=True, text=True, check=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            return result.stdout
        except subprocess.CalledProcessError as e:
            logging.error(f"Command failed: {e}")
            return e.stderr

def pyautogui_commands(command):
    """Execute GUI actions encoded in the command string."""
    actions = command.split(';')
    for action in actions:
        if action.startswith('type'):
            _, text = action.split(':')
            pyautogui.typewrite(text)
        elif action == 'enter':
            pyautogui.press('enter')
        # Add more GUI commands as needed
    return "GUI actions executed."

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
        self.setWindowTitle('Chatbot Interface')

    def send_message(self):
        user_text = self.input_field.text()
        self.display_message(user_text, "user")
        self.input_field.clear()

        try:
            response = client.messages.create(
                model="claude-3-opus-20240229",
                max_tokens=1000,
                temperature=0.0,
                system="Output only command line operations. Do no include any text or explanation. This is for windows 11 command prompt. When writing longer text keep it all within single command. Don't install libraries just use them.",
                messages=[{"role": "user", "content": user_text}]
            )

            if hasattr(response, 'content') and isinstance(response.content, list):
                commands_text = response.content[0].text
                self.display_message(commands_text, "bot")
                output = execute_command(commands_text)
                self.display_message(output, "system")
            else:
                self.display_message("No executable commands received.", "info")
        except Exception as e:
            self.display_message(f"API call failed with error: {str(e)}", "error")

    def display_message(self, message, sender):
        color = "blue" if sender == "user" else "green" if sender == "bot" else "red" if sender == "error" else "black"
        self.text_display.setTextColor(QColor(color))
        self.text_display.append(f"{sender.title()}: {message}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    chat_interface = ChatInterface()
    chat_interface.show()
    sys.exit(app.exec_())
