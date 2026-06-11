import sys
import os
import requests
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QWidget, QPushButton, 
                             QLineEdit, QTextEdit, QLabel, QHBoxLayout, QMessageBox)
from PyQt5.QtCore import Qt
import re

# Define the directory to manage
BASE_DIR = "C:\\Users\\Garrett\\Desktop\\Automation Folder"

# LLM API endpoint
API_ENDPOINT = "https://api.openai.com/v1/chat/completions"

# Fetch API key from environment variable
API_KEY = os.environ.get("OPENAI_API_KEY")

class FileManagerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('AI File Manager Chatbot')
        self.setGeometry(100, 100, 800, 600)

        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)

        layout = QVBoxLayout()

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display)

        self.command_input = QLineEdit()
        layout.addWidget(self.command_input)

        self.send_btn = QPushButton('Send Command')
        self.send_btn.clicked.connect(self.handle_command)
        layout.addWidget(self.send_btn)

        self.main_widget.setLayout(layout)

    def handle_command(self):
        command = self.command_input.text().strip()
        print(f"User command: {command}")  # Debug
        if not command:
            QMessageBox.warning(self, 'Input Warning', 'Please enter a command.')
            return

        self.chat_display.append(f"User: {command}")
        response = self.query_llm(command)
        self.chat_display.append(f"Bot: {response}")
        self.execute_command(response, command)
        self.command_input.clear()

    def query_llm(self, command):
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }

        data = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": f"You are an AI file management assistant. Your task is to interpret user commands and provide instructions and content for file operations in the folder: {BASE_DIR}. Respond with clear, actionable instructions and file content, including the operation type (create, write, rename, delete, move) and necessary details like filenames or content. Always include the filename in your response, prefixed with 'filename:'. Do not include the full path, only the filename."},
                {"role": "user", "content": command}
            ]
        }

        try:
            response = requests.post(API_ENDPOINT, headers=headers, json=data)
            response.raise_for_status()
            print("LLM API call successful.")  # Debug
            return response.json()["choices"][0]["message"]["content"]
        except requests.RequestException as e:
            print(f"LLM API call failed: {str(e)}")  # Debug
            return f"Error: Unable to process command. {str(e)}"

    def execute_command(self, response, original_command):
        print(f"Executing command based on response: {response}")  # Debug
        if "create" in response.lower() or "write" in response.lower():
            self.create_or_write_file(response, original_command)
        elif "rename" in response.lower():
            self.rename_file(response)
        elif "delete" in response.lower():
            self.delete_file(response)
        elif "move" in response.lower():
            self.move_file(response)
        else:
            self.chat_display.append("Bot: Command not recognized. Please try again.")
            print("Command not recognized.")  # Debug

    def create_or_write_file(self, response, original_command):
        try:
            filenames = self.extract_filenames(response)
            for filename in filenames:
                full_path = os.path.join(BASE_DIR, filename)
                content = self.extract_content(response, filename) or "This is a file created by the AI File Manager."
                
                print(f"Creating/writing file: {filename} with content: {content}")  # Debug
                with open(full_path, 'w') as f:
                    f.write(content)
                
                self.chat_display.append(f"Bot: File '{filename}' created/written successfully in {BASE_DIR}.")
                print(f"File '{filename}' created/written successfully.")  # Debug
        except Exception as e:
            self.chat_display.append(f"Bot: Could not create/write file. {str(e)}")
            print(f"Could not create/write file: {str(e)}")  # Debug

    def rename_file(self, response):
        try:
            old_name, new_name = self.extract_filenames(response)
            print(f"Renaming file from {old_name} to {new_name}")  # Debug
            os.rename(os.path.join(BASE_DIR, old_name), os.path.join(BASE_DIR, new_name))
            self.chat_display.append(f"Bot: File '{old_name}' renamed to '{new_name}' successfully.")
            print(f"File '{old_name}' renamed to '{new_name}' successfully.")  # Debug
        except Exception as e:
            self.chat_display.append(f"Bot: Could not rename file. {str(e)}")
            print(f"Could not rename file: {str(e)}")  # Debug

    def delete_file(self, response):
        try:
            filename = self.extract_filenames(response)[0]
            print(f"Deleting file: {filename}")  # Debug
            os.remove(os.path.join(BASE_DIR, filename))
            self.chat_display.append(f"Bot: File '{filename}' deleted successfully.")
            print(f"File '{filename}' deleted successfully.")  # Debug
        except Exception as e:
            self.chat_display.append(f"Bot: Could not delete file. {str(e)}")
            print(f"Could not delete file: {str(e)}")  # Debug

    def move_file(self, response):
        try:
            filename, new_path = self.extract_filename_and_path(response)
            full_new_path = os.path.join(BASE_DIR, new_path)
            os.makedirs(os.path.dirname(full_new_path), exist_ok=True)
            print(f"Moving file {filename} to {new_path}")  # Debug
            os.rename(os.path.join(BASE_DIR, filename), full_new_path)
            self.chat_display.append(f"Bot: File '{filename}' moved to '{new_path}' successfully.")
            print(f"File '{filename}' moved to '{new_path}' successfully.")  # Debug
        except Exception as e:
            self.chat_display.append(f"Bot: Could not move file. {str(e)}")
            print(f"Could not move file: {str(e)}")  # Debug

    def extract_filenames(self, response):
        print(f"Extracting filenames from response: {response}")  # Debug
        matches = re.findall(r'filename: (\S+)', response, re.IGNORECASE)
        if not matches:
            print("Filenames not found in response.")  # Debug
            raise ValueError("Filenames not found in response.")
        filenames = [match.strip() for match in matches]
        print(f"Extracted filenames: {filenames}")  # Debug
        return filenames

    def extract_filename_and_path(self, response):
        print(f"Extracting filename and path from response: {response}")  # Debug
        match = re.search(r'filename: (\S+), path: (\S+)', response, re.IGNORECASE)
        if match:
            filename, new_path = match.group(1).strip(), match.group(2).strip()
            print(f"Extracted filename: {filename}, new path: {new_path}")  # Debug
            return filename, new_path
        print("Filename or path not found in response.")  # Debug
        raise ValueError("Filename or path not found in response.")

    def extract_content(self, response, filename):
        print(f"Extracting content for {filename} from response: {response}")  # Debug
        content_pattern = rf'filename: {re.escape(filename)}.*?content: (.*?)(?=filename:|$)'
        match = re.search(content_pattern, response, re.DOTALL | re.IGNORECASE)
        if match:
            content = match.group(1).strip()
            print(f"Extracted content for {filename}: {content}")  # Debug
            return content
        print(f"Content not found for {filename} in response.")  # Debug
        return None

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = FileManagerApp()
    ex.show()
    sys.exit(app.exec_())
