import sys
import os
import openai
import base64
import requests
import time
import json
import pyautogui
import subprocess
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel, QLineEdit
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt

# Access the OpenAI API key from environment variables
api_key = os.getenv('OPENAI_API_KEY')

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

class ScreenshotInterpreter(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle('Screenshot Interpreter')
        
        self.layout = QVBoxLayout()
        
        self.open_browser_btn = QPushButton('Open Chrome Browser', self)
        self.open_browser_btn.clicked.connect(self.open_browser)
        self.layout.addWidget(self.open_browser_btn)
        
        self.screenshot_btn = QPushButton('Take Screenshot', self)
        self.screenshot_btn.clicked.connect(self.take_screenshot)
        self.screenshot_btn.setEnabled(False)
        self.layout.addWidget(self.screenshot_btn)
        
        self.label = QLabel('Screenshot will be shown here', self)
        self.label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.label)
        
        self.interpret_btn = QPushButton('Interpret Screenshot', self)
        self.interpret_btn.clicked.connect(self.interpret_screenshot)
        self.interpret_btn.setEnabled(False)
        self.layout.addWidget(self.interpret_btn)
        
        self.result_label = QLabel('', self)
        self.result_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.result_label)
        
        self.action_input = QLineEdit(self)
        self.action_input.setPlaceholderText("Enter action (e.g., click Submit button, type 'hello' in Username field)")
        self.layout.addWidget(self.action_input)
        
        self.execute_btn = QPushButton('Execute Action', self)
        self.execute_btn.clicked.connect(self.generate_command)
        self.execute_btn.setEnabled(False)
        self.layout.addWidget(self.execute_btn)
        
        self.setLayout(self.layout)
        
    def open_browser(self):
        try:
            # Open Chrome browser using subprocess
            subprocess.Popen(['start', 'chrome', 'https://www.google.com'], shell=True)
            print("Opened Chrome browser.")
            time.sleep(5)  # Wait for the browser to open
            self.screenshot_btn.setEnabled(True)
        except Exception as e:
            self.label.setText(f"Failed to open Chrome: {e}")
        
    def take_screenshot(self):
        try:
            # Take screenshot of the Chrome browser window
            chrome_window = pyautogui.getWindowsWithTitle("Google - Google Chrome")[0]
            chrome_window.activate()
            screenshot = pyautogui.screenshot(region=(chrome_window.left, chrome_window.top, chrome_window.width, chrome_window.height))
            screenshot.save('screenshot.png')
            print("Screenshot taken and saved as 'screenshot.png'.")
            self.label.setPixmap(QPixmap('screenshot.png').scaled(400, 300, Qt.KeepAspectRatio))
            self.interpret_btn.setEnabled(True)
        except Exception as e:
            self.label.setText(f"Error taking screenshot: {e}")
            print(f"Error taking screenshot: {e}")

    def interpret_screenshot(self):
        image_path = 'screenshot.png'
        base64_image = encode_image(image_path)
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        payload = {
            "model": "gpt-4-vision",
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "Analyze the image and provide the coordinates and types (e.g., buttons, text fields) of the interactable elements. "
                        "For example: The screenshot contains the following elements:\n"
                        "1. A button labeled 'Submit' at (100, 200).\n"
                        "2. A text field labeled 'Username' at (150, 250).\n"
                        "3. A button labeled 'Cancel' at (200, 300).\n"
                        "4. A text field labeled 'Password' at (250, 350).\n"
                        "5. A checkbox labeled 'Remember me' at (300, 400).\n"
                        "6. A link labeled 'Forgot password?' at (350, 450)."
                    )
                },
                {
                    "role": "user",
                    "content": f"data:image/png;base64,{base64_image}"
                }
            ]
        }

        print(f"Interpreting screenshot with payload: {json.dumps(payload, indent=2)}")

        response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            interpretation = result['choices'][0]['message']['content']
            print(f"Received interpretation: {interpretation}")
            self.result_label.setText(interpretation)
            self.execute_btn.setEnabled(True)
        else:
            self.result_label.setText("Error interpreting the image")
            print(f"Error interpreting the image: {response.text}")

    def generate_command(self):
        action = self.action_input.text()
        interpretation = self.result_label.text()
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        payload = {
            "model": "gpt-4",
            "messages": [
                {
                    "role": "user",
                    "content": (
                        f"Based on the following interpretation, generate specific commands to {action}:\n"
                        f"{interpretation}"
                    )
                }
            ]
        }

        print(f"Generating command with payload: {json.dumps(payload, indent=2)}")

        response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)

        if response.status_code == 200:
            result = response.json()
            command = result['choices'][0]['message']['content']
            print(f"Generated command: {command}")
            self.execute_action(command)
        else:
            self.result_label.setText("Error generating command")
            print(f"Error generating command: {response.text}")

    def execute_action(self, command):
        print(f"Executing command: {command}")
        if "click" in command:
            coordinates = command.split("click at ")[1].strip().strip('()').split(',')
            x, y = int(coordinates[0]), int(coordinates[1])
            self.perform_click(x, y)
        elif "type" in command:
            parts = command.split(" type ")[1].split(" at ")
            text = parts[0].strip().strip("'\"")
            coordinates = parts[1].strip().strip('()').split(',')
            x, y = int(coordinates[0]), int(coordinates[1])
            self.perform_type(x, y, text)
        else:
            self.result_label.setText("No recognizable action found in command")

    def perform_click(self, x, y):
        pyautogui.click(x, y)
        print(f"Clicked at ({x}, {y})")
    
    def perform_type(self, x, y, text):
        pyautogui.click(x, y)
        pyautogui.typewrite(text)
        print(f"Typed '{text}' at ({x}, {y})")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = ScreenshotInterpreter()
    ex.show()
    sys.exit(app.exec_())
