import sys
import os
import pyautogui
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QTextEdit, QLineEdit, QPushButton
from PyQt5.QtGui import QColor
import anthropic
import logging
import time

# Setup basic logging
logging.basicConfig(level=logging.DEBUG, filename='app.log', filemode='w',
                    format='%(name)s - %(levelname)s - %(message)s')

# Initialize the Anthropi client
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def execute_pyautogui_commands(commands, delay=0.5):  # Default delay set to 0.5 seconds
    commands = commands.strip().split('\n')
    for command in commands:
        if command.strip().startswith('#') or not command.strip():
            continue  # Ignore comments and empty lines

        try:
            command = command.replace('pyautogui.', '').strip()
            func_name, arg_str = command.split('(', 1) if '(' in command else (command, '')
            func_name = func_name.strip()
            arg_str = arg_str.rstrip(')').strip()

            if arg_str:
                args = []
                kwargs = {}
                for arg in arg_str.split(','):
                    if '=' in arg:
                        key, value = arg.split('=', 1)
                        kwargs[key.strip()] = eval(value.strip())
                    else:
                        args.append(eval(arg.strip()))
            else:
                args, kwargs = [], {}

            func = getattr(pyautogui, func_name, None)
            if func and callable(func):
                func(*args, **kwargs)
            else:
                raise ValueError(f"No such function '{func_name}' found in pyautogui")
            time.sleep(delay)  # Pause execution for the specified delay
        except Exception as e:
            print(f"Failed to execute PyAutoGUI command '{command}': {e}")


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
                model="claude-3-sonnet-20240229",
                max_tokens=1000,
                temperature=0.0,
                system="Output only PyAutoGUI commands, each followed by a newline. Never say anything but the command! Never use explorer.exe for anything. Prioritize command prompt if possible. mkdir isn't for pyautogui.  Always default to using hotkeys to solve things. Always save as instead of just saving.  When writing long text put it all in a single text output. Use programmatic means if possible for everything.  USE WORD AND NOT NOTEPAD TO WRITE.",
                messages=[{"role": "user", "content": user_text}]
            )

            if hasattr(response, 'content') and isinstance(response.content, list) and hasattr(response.content[0], 'text'):
                commands_text = response.content[0].text
                try:
                    execute_pyautogui_commands(commands_text)
                    self.display_message(commands_text, "bot")
                except RuntimeError as e:
                    self.display_message(f"Execution error: {e}", "error")
            else:
                self.display_message("No executable commands were received.", "info")
        except Exception as e:
            self.display_message(f"API call failed with error: {str(e)}", "error")


    def execute_pyautogui_command(command):
        try:
            parts = command.replace('pyautogui.', '').split('(', 1)
            func_name, args_str = parts[0], parts[1].rstrip(')')
            args = eval(f"({args_str})") if args_str else ()
            func = getattr(pyautogui, func_name, None)
            if func:
                func(*args)
            else:
                raise ValueError(f"Function '{func_name}' not found in PyAutoGUI.")
        except Exception as e:
            raise RuntimeError(f"Failed to execute PyAutoGUI command '{command}': {str(e)}")

    def display_message(self, message, sender):
        color = "blue" if sender == "user" else "green" if sender == "bot" else "red"
        self.text_display.setTextColor(QColor(color))
        self.text_display.append(f"{sender.title()}: {message}")

app = QApplication(sys.argv)
chat_interface = ChatInterface()
chat_interface.show()
sys.exit(app.exec_())
