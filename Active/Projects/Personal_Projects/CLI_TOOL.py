#!/usr/bin/env python3
import os
import subprocess
import sys
import logging
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QTextEdit, QPushButton,
    QLineEdit, QMessageBox, QLabel, QHBoxLayout
)
from PyQt5.QtCore import QObject, pyqtSignal, QThread

# Import the Anthropic SDK
import anthropic

# Configure logging
logging.basicConfig(
    filename='command_automation.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class CommandFetcherWorker(QObject):
    """
    Worker class to fetch and split commands from the Anthropic API.
    """
    command_fetched = pyqtSignal(list)  # Emits a list of commands
    error_occurred = pyqtSignal(str)    # Emits error messages
    finished = pyqtSignal()             # Emits when done

    def __init__(self, user_input, client):
        super().__init__()
        self.user_input = user_input
        self.client = client

    def run(self):
        try:
            # System prompt tailored for Windows CMD
            system_prompt = (
                "You are an assistant that translates natural language instructions into safe and efficient Windows Command Prompt (CMD) commands. "
                "Provide only the shell command and ensure that it is syntactically correct with properly closed quotations. "
                "Do not include any additional text or explanations."
            )

            # Prepare the messages payload for the Anthropic API
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": self.user_input
                        }
                    ]
                }
            ]

            # Call the Messages API
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",  # Using the haiku model as per your request
                max_tokens=1000,
                temperature=0,
                system=system_prompt,
                messages=messages
            )

            # Log the raw response content for debugging
            logging.info(f"Raw response content: {response.content}")

            # Extract the assistant's response
            # Assuming response.content is a list of TextBlock objects with 'text' attributes
            command_str = ''.join([block.text for block in response.content]).strip()

            # Log the extracted command
            logging.info(f"Extracted command: {command_str}")

            # Check if the assistant's response is empty
            if not command_str:
                error_msg = "Assistant's response is empty."
                self.error_occurred.emit(error_msg)
                logging.error(error_msg)
                self.finished.emit()
                return

            # Split the command by '&' to handle multiple commands
            commands = [cmd.strip() for cmd in command_str.split('&') if cmd.strip()]

            if not commands:
                error_msg = "No valid commands found in the assistant's response."
                self.error_occurred.emit(error_msg)
                logging.error(error_msg)
                self.finished.emit()
                return

            # Emit the list of commands to the main thread
            self.command_fetched.emit(commands)

        except Exception as e:
            error_msg = f"API request exception: {e}"
            self.error_occurred.emit(error_msg)
            logging.error(error_msg)
        finally:
            self.finished.emit()

class CommandExecutionWorker(QObject):
    """
    Worker class to execute individual commands.
    """
    output_signal = pyqtSignal(str)     # Emits command output
    error_signal = pyqtSignal(str)      # Emits command errors
    finished_signal = pyqtSignal(int)   # Emits return code

    def __init__(self, command):
        super().__init__()
        self.command = command
        self.process = None
        self._is_running = True

    def run(self):
        try:
            # Start the subprocess
            self.process = subprocess.Popen(
                self.command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Read stdout in real-time
            while self._is_running:
                output = self.process.stdout.readline()
                if output:
                    self.output_signal.emit(output.strip())
                elif self.process.poll() is not None:
                    break

            # Read any remaining output after process completion
            stdout, stderr = self.process.communicate()
            if stdout:
                for line in stdout.strip().split('\n'):
                    self.output_signal.emit(line.strip())
            if stderr:
                for line in stderr.strip().split('\n'):
                    self.output_signal.emit(line.strip())

            returncode = self.process.returncode
            self.finished_signal.emit(returncode)

        except Exception as e:
            error_msg = f"Error executing command: {e}"
            self.error_signal.emit(error_msg)
            logging.error(error_msg)
            self.finished_signal.emit(-1)

    def stop(self):
        self._is_running = False
        if self.process and self.process.poll() is None:
            self.process.terminate()
            logging.info(f"Terminated command: {self.command}")

class CommandAutomationApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.thread_fetcher = None
        self.worker_fetcher = None
        self.thread_executor = None
        self.worker_executor = None
        self.command_queue = []
        self.is_executing = False

        # Initialize the Anthropic client
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            QMessageBox.critical(self, "Error", "Please set the ANTHROPIC_API_KEY environment variable.")
            sys.exit(1)
        self.client = anthropic.Anthropic(api_key=api_key)

    def init_ui(self):
        # Set up the main layout
        self.setWindowTitle('Command Automation Tool')
        self.setGeometry(100, 100, 800, 600)
        self.layout = QVBoxLayout()

        # Input label and text box
        input_layout = QHBoxLayout()
        self.input_label = QLabel('Enter your command request:')
        self.prompt_box = QLineEdit()
        self.prompt_box.setPlaceholderText('e.g., "List all files in the Desktop directory"')
        input_layout.addWidget(self.input_label)
        input_layout.addWidget(self.prompt_box)

        # Console output area
        self.console_output = QTextEdit()
        self.console_output.setReadOnly(True)
        self.console_output.setStyleSheet("background-color: black; color: white; font-family: monospace;")

        # Control buttons
        button_layout = QHBoxLayout()
        self.start_button = QPushButton('Start')
        self.stop_button = QPushButton('Stop')
        self.step_button = QPushButton('Step')
        self.start_button.clicked.connect(self.start_execution)
        self.stop_button.clicked.connect(self.stop_execution)
        self.step_button.clicked.connect(self.step_execution)
        self.stop_button.setEnabled(False)
        self.step_button.setEnabled(False)
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.stop_button)
        button_layout.addWidget(self.step_button)

        # Add widgets to the main layout
        self.layout.addLayout(input_layout)
        self.layout.addWidget(self.console_output)
        self.layout.addLayout(button_layout)
        self.setLayout(self.layout)
        self.show()

    def start_execution(self):
        if self.is_executing:
            QMessageBox.warning(self, "Warning", "A command execution is already in progress.")
            return

        user_input = self.prompt_box.text().strip()
        if not user_input:
            QMessageBox.warning(self, "Input Required", "Please enter a command request.")
            return

        # Initialize the worker and thread to fetch commands
        self.worker_fetcher = CommandFetcherWorker(user_input, self.client)
        self.thread_fetcher = QThread()
        self.worker_fetcher.moveToThread(self.thread_fetcher)

        # Connect signals and slots
        self.thread_fetcher.started.connect(self.worker_fetcher.run)
        self.worker_fetcher.command_fetched.connect(self.on_commands_fetched)
        self.worker_fetcher.error_occurred.connect(self.on_error)
        self.worker_fetcher.finished.connect(self.thread_fetcher.quit)
        self.worker_fetcher.finished.connect(self.worker_fetcher.deleteLater)
        self.thread_fetcher.finished.connect(self.thread_fetcher.deleteLater)

        # Start the thread
        self.thread_fetcher.start()

        # Update UI
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.step_button.setEnabled(False)
        self.console_output.append("Fetching commands from API...")
        logging.info("Started command fetching thread.")

    def on_commands_fetched(self, commands):
        self.command_queue = commands
        self.is_executing = True
        self.console_output.append(f"Total commands fetched: {len(self.command_queue)}")
        logging.info(f"Total commands fetched: {len(self.command_queue)}")
        self.step_button.setEnabled(True)
        # Automatically execute the first command
        self.execute_next_command()

    def on_error(self, error_msg):
        self.console_output.append(f"Error: {error_msg}")
        logging.error(error_msg)
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.step_button.setEnabled(False)
        self.is_executing = False

    def execute_next_command(self):
        if not self.command_queue:
            self.console_output.append("All commands executed.")
            logging.info("All commands executed.")
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.step_button.setEnabled(False)
            self.is_executing = False
            return

        command = self.command_queue.pop(0)
        self.console_output.append(f"Executing command: {command}")
        logging.info(f"Executing command: {command}")

        # Initialize the execution worker and thread
        self.worker_executor = CommandExecutionWorker(command)
        self.thread_executor = QThread()
        self.worker_executor.moveToThread(self.thread_executor)

        # Connect signals and slots
        self.thread_executor.started.connect(self.worker_executor.run)
        self.worker_executor.output_signal.connect(self.append_output)
        self.worker_executor.error_signal.connect(self.on_exec_error)
        self.worker_executor.finished_signal.connect(self.on_exec_finished)
        self.worker_executor.finished_signal.connect(self.thread_executor.quit)
        self.worker_executor.finished_signal.connect(self.worker_executor.deleteLater)
        self.thread_executor.finished.connect(self.thread_executor.deleteLater)

        # Start the thread
        self.thread_executor.start()

    def append_output(self, text):
        self.console_output.append(text)
        logging.info(f"Output: {text}")

    def on_exec_error(self, error_msg):
        self.console_output.append(f"Execution Error: {error_msg}")
        logging.error(error_msg)

    def on_exec_finished(self, returncode):
        if returncode == 0:
            self.console_output.append("Command executed successfully.")
            logging.info("Command executed successfully.")
        else:
            self.console_output.append(f"Command failed with return code {returncode}.")
            logging.error(f"Command failed with return code {returncode}.")

        # Enable the step button if there are more commands
        if self.command_queue:
            self.step_button.setEnabled(True)
        else:
            self.step_button.setEnabled(False)
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.is_executing = False

    def stop_execution(self):
        if self.worker_executor:
            self.worker_executor.stop()
            self.console_output.append("Stopping execution...")
            logging.info("Stopping execution by user.")
            self.is_executing = False
            self.command_queue.clear()
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.step_button.setEnabled(False)
        else:
            QMessageBox.information(self, "Info", "No command is currently executing.")

    def step_execution(self):
        if self.is_executing and self.command_queue:
            self.execute_next_command()
        else:
            QMessageBox.information(self, "Info", "No more commands to execute or execution not in progress.")

    def closeEvent(self, event):
        # Ensure that threads are properly terminated on closing the application
        if self.thread_fetcher and self.thread_fetcher.isRunning():
            self.worker_fetcher.finished.disconnect()
            self.worker_fetcher = None
            self.thread_fetcher.quit()
            self.thread_fetcher.wait()
        if self.thread_executor and self.thread_executor.isRunning():
            self.worker_executor.stop()
            self.worker_executor = None
            self.thread_executor.quit()
            self.thread_executor.wait()
        event.accept()

def main():
    app = QApplication(sys.argv)
    window = CommandAutomationApp()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
