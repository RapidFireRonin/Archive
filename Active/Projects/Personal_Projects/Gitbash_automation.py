import os
import openai
import subprocess
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QTextEdit, QPushButton, QMessageBox
from PyQt6.QtCore import QThread, pyqtSignal, pyqtSlot
import sys

class CommandExecutor(QThread):
    output_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, commands):
        super().__init__()
        self.commands = commands
        self.stop_execution = False
        self.process = None

    @pyqtSlot()
    def run(self):
        try:
            # Prepare the commands to run in Git Bash
            bash_commands = " && ".join(self.commands)
            full_command = f'"C:/Program Files/Git/bin/bash.exe" -c "{bash_commands}"'

            # Execute the command using subprocess
            self.process = subprocess.Popen(full_command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

            # Read output and errors
            while True:
                output = self.process.stdout.readline()
                if output:
                    self.output_signal.emit(output.decode().strip())
                if self.process.poll() is not None:
                    break

            # Capture any errors
            stderr = self.process.stderr.read().decode().strip()
            if stderr:
                self.error_signal.emit(stderr)

        except Exception as e:
            self.error_signal.emit(str(e))

        self.finished_signal.emit()

    def stop(self):
        if self.process:
            self.process.terminate()
            self.process = None
            self.stop_execution = True

class GitBashAutomator(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.executor_thread = None

    def initUI(self):
        self.layout = QVBoxLayout()

        self.instruction_input = QTextEdit(self)
        self.instruction_input.setPlaceholderText("Enter your command...")

        self.run_button = QPushButton('Run Command', self)
        self.run_button.clicked.connect(self.execute_commands)

        self.stop_button = QPushButton('Emergency Stop', self)
        self.stop_button.clicked.connect(self.stop_execution)

        self.output_display = QTextEdit(self)
        self.output_display.setReadOnly(True)

        self.layout.addWidget(self.instruction_input)
        self.layout.addWidget(self.run_button)
        self.layout.addWidget(self.stop_button)
        self.layout.addWidget(self.output_display)

        self.setLayout(self.layout)
        self.setWindowTitle('Git Bash Automator')
        self.setGeometry(300, 300, 600, 400)

    def execute_commands(self):
        prompt = self.instruction_input.toPlainText()
        if not prompt:
            QMessageBox.warning(self, 'Input Warning', 'Please enter a command.')
            return

        # Query ChatGPT for commands
        try:
            commands = self.query_chatgpt(prompt)
            print(f"Commands received from API: {commands}")  # Print the commands for debugging
            self.executor_thread = CommandExecutor(commands)
            self.executor_thread.output_signal.connect(self.update_output)
            self.executor_thread.error_signal.connect(self.update_output)
            self.executor_thread.finished_signal.connect(self.execution_finished)
            self.executor_thread.start()
        except Exception as e:
            QMessageBox.critical(self, 'Error', f"An error occurred: {str(e)}")

    def query_chatgpt(self, prompt):
        openai.api_key = os.getenv("OPENAI_API_KEY")  # Fetch API key from environment variable

        response = openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant who provides Git Bash commands. Based on the request enter sequential gitbash commands with no other text.  Do not include markdown annotation. This is where my repos are saved: r'C:/Users/Garrett/Desktop/UDEMY/Learning"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=150,
            temperature=0.0
        )

        commands = response.choices[0].message.content.strip()
        return commands.split('\n')

    def update_output(self, text):
        self.output_display.append(text)

    def stop_execution(self):
        if self.executor_thread and self.executor_thread.isRunning():
            self.executor_thread.stop()
            self.output_display.append("Execution stopped by the user.")
    
    def execution_finished(self):
        self.output_display.append("Execution finished.")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = GitBashAutomator()
    ex.show()
    sys.exit(app.exec())