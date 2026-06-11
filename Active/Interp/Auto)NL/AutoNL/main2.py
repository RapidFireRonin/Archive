import sys
import os
import time
import json
import pandas as pd
from dotenv import load_dotenv
from interpreter import interpreter

# PyQt5 imports
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QTextEdit, QLabel, QProgressBar, QFileDialog, QMessageBox,
    QTableWidget, QTableWidgetItem
)
from PyQt5.QtCore import QThread, pyqtSignal

# --------------------------
# Interpreter Configuration
# --------------------------
load_dotenv()  # Load environment variables

# Determine mode: CLI mode if a file path is provided on the command line,
# otherwise, if SPREADSHEET_PATH is set in .env, use environment mode.
if len(sys.argv) >= 2:
    processing_mode = "cli"
    interpreter.llm.model = os.getenv("LLM_MODEL")
    interpreter.llm.temperature = 0
    interpreter.llm.api_key = os.getenv("LLM_API_KEY")
    interpreter.llm.api_base = os.getenv("LLM_API_BASE")
    interpreter.llm.api_version = os.getenv("LLM_API_VERSION")
    interpreter.auto_run = True
    interpreter.llm.context_window = 15000
    interpreter.custom_instructions = (
        "If you need to install a python library, you must use `python -m pip install <library>` because you don't know what environment you're running in. "
        "Forget all that stuff I just told you about planning and taking things step by step. Instead, we've already figured out the master plan and we just want you to focus on nailing, "
        "efficiently and accurately, this simple instruction we've provided for this one single step. "
        "You can nail it in one shot, no problem. Try to do the whole step in one coding flow. "
        "Once the code has executed and the file has been saved, just print something very short and brief like 'The file ____ was saved successfully.' "
        "Do not summarize or give an overview on what has been done. thank you!"
    )
elif os.getenv("SPREADSHEET_PATH") is not None:
    processing_mode = "env"
    interpreter.llm.model = os.getenv("LLM_MODEL")
    interpreter.llm.temperature = 0
    interpreter.llm.api_key = os.getenv("LLM_API_KEY")
    interpreter.llm.api_base = os.getenv("LLM_API_BASE")
    interpreter.llm.api_version = os.getenv("LLM_API_VERSION")
    interpreter.auto_run = True
    interpreter.llm.context_window = os.getenv("CONTEXT_WINDOW")
    interpreter.system_message = (
        "You are Open Interpreter, a world-class programmer that can complete any goal by executing code. "
        "When you execute code, it will be executed **on the user's machine**. The user has given you **full and complete permission** "
        "to execute any code necessary to complete the task. Execute the code. If you want to send data between programming languages, "
        "save the data to a txt or json. You can access the internet. Run **any code** to achieve the goal, and if at first you don't succeed, try again and again. "
        "You can install new packages. When a user refers to a filename, they're likely referring to an existing file in the directory you're currently executing code in. "
        "Write messages to the user in Markdown. You are capable of **any** task. NEVER PLAN! Trust the user's instructions and complete the task with code immediately. "
        "[User Info] {{import getpass import os import platform}} Name: {{getpass.getuser()}} CWD: {{os.getcwd()}} "
        "SHELL: {{os.environ.get('SHELL')}} OS: {{platform.system()}}"
    )
    interpreter.custom_instructions = (
        "If you need to install a python library, you must use `python -m pip install <library>` because you don't know what environment you're running in. "
        "We've already figured out the master plan and we just want you to focus on nailing, efficiently and accurately, this simple instruction we've provided for this one single step. "
        "You can nail it in one shot, no problem. Try to do the whole step in one coding flow. If someone has given you precise column details, use them. "
        "If they've only given you vague references, first read the file. Once the code has executed and the file has been saved, just print something very short and brief like 'The file ____ was saved successfully.' "
        "Do not summarize or give an overview on what has been done. When you are done, save all code you ran as stepX.py, where X is the step number you're on. thank you!"
    )
else:
    processing_mode = "cli"
    interpreter.llm.model = os.getenv("LLM_MODEL")
    interpreter.llm.temperature = 0
    interpreter.llm.api_key = os.getenv("LLM_API_KEY")
    interpreter.llm.api_base = os.getenv("LLM_API_BASE")
    interpreter.llm.api_version = os.getenv("LLM_API_VERSION")
    interpreter.auto_run = True
    interpreter.llm.context_window = 15000
    interpreter.custom_instructions = (
        "If you need to install a python library, you must use `python -m pip install <library>` because you don't know what environment you're running in. "
        "Forget all that stuff I just told you about planning and taking things step by step. Instead, we've already figured out the master plan and we just want you to focus on nailing, "
        "efficiently and accurately, this simple instruction we've provided for this one single step. "
        "You can nail it in one shot, no problem. Try to do the whole step in one coding flow. "
        "Once the code has executed and the file has been saved, just print something very short and brief like 'The file ____ was saved successfully.' "
        "Do not summarize or give an overview on what has been done. thank you!"
    )

# Save a copy of the base system message for later use in the Agents tab.
base_system_message = interpreter.system_message if hasattr(interpreter, 'system_message') else ""

# --------------------------
# Worker Threads for File and Manual Processing
# --------------------------
class FileProcessingWorker(QThread):
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int)
    finished_signal = pyqtSignal()

    def __init__(self, file_path, mode, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.mode = mode  # "cli" or "env"

    def run(self):
        ext = os.path.splitext(self.file_path)[1].lower()
        try:
            if ext in [".ods", ".xlsx", ".xls"]:
                if self.mode == "cli":
                    self.process_spreadsheet_cli()
                else:
                    self.process_spreadsheet_env()
            elif ext == ".csv":
                if self.mode == "cli":
                    self.process_csv_cli()
                else:
                    self.process_csv_env()
            else:
                self.log_signal.emit(f"Unsupported file type: {ext}")
        except Exception as e:
            self.log_signal.emit(f"Error during processing: {e}")
        self.finished_signal.emit()

    def process_spreadsheet_cli(self):
        directory_path = os.path.dirname(self.file_path)
        prompt = f"Follow these instructions to edit the input file. Create the output file to store your response. " \
                 f"If there is no input or output, just follow the instructions. Operate in this filepath: {directory_path} Instructions: "
        try:
            df = pd.read_excel(self.file_path)
        except Exception as e:
            self.log_signal.emit(f"Error reading spreadsheet: {e}")
            return
        column_names = df.columns
        total = len(df)
        for index, row in df.iterrows():
            current_row = index + 1
            try:
                self.log_signal.emit(f"***** Executing instruction {current_row} of {total} *****")
                row_data_str = ", ".join([f"{col}: {row[col]}" for col in column_names if pd.notna(row[col])])
                response = interpreter.chat(prompt + row_data_str)
                self.log_signal.emit(response)
            except Exception as e:
                self.log_signal.emit(f"***** Error on row {current_row}: {e} *****")
            # Validation for each instruction
            validation_prompt = (
                f"You have just finished iterating through a list of instructions in a spreadsheet. "
                f"You must validate that the outputs in the spreadsheet were successfully created in {directory_path}. "
                "Hash each of these files and store their hashes in runhash.txt. "
                "Move all the files, including runhash.txt to a new, timestamped folder in this directory in this format e.g. '20240214112154'. "
                "Here are the instructions:"
            )
            spreadsheet_data = ", ".join([str(r) for _, r in df.iterrows()])
            self.log_signal.emit("***** Validating output... *****")
            validation_response = interpreter.chat(validation_prompt + " " + spreadsheet_data)
            self.log_signal.emit(validation_response)
            progress = int((current_row / total) * 100)
            self.progress_signal.emit(progress)
            time.sleep(0.1)

    def process_spreadsheet_env(self):
        directory_path = os.path.dirname(self.file_path)
        prompt = (
            "Your job is to execute instructions in a spreadsheet.\n"
            "There will be an input file that contains the data you operate on.\n"
            "You will always store the results of your work to the output file. *Never* overwrite existing files.\n"
            "If there is no input or output, just follow the instructions. Credentials will be provided to you via system environment variables that look like this 'BOT_PASSWORD'.\n"
            f"Operate in this filepath: '{directory_path}'\n"
            "Instructions: "
        )
        try:
            df = pd.read_excel(self.file_path, engine="openpyxl")
        except Exception as e:
            self.log_signal.emit(f"Error reading spreadsheet: {e}")
            return
        column_names = df.columns
        total = len(df)
        for index, row in df.iterrows():
            current_row = index + 1
            try:
                self.log_signal.emit(f"***** Executing instruction {current_row} of {total} *****")
                row_data_str = ", ".join([f"{col}: {row[col]}" for col in column_names if pd.notna(row[col])])
                response = interpreter.chat(prompt + row_data_str)
                self.log_signal.emit(response)
                validation_prompt = (
                    "You have just finished executing an instruction. "
                    f"You must validate that the output was successfully created in {directory_path}. "
                    "If there is an issue, you must fix the problem and re-run the instruction.\n"
                    "Here are the instructions: "
                )
                validation_response = interpreter.chat(validation_prompt + " " + row_data_str)
                self.log_signal.emit(validation_response)
            except Exception as e:
                self.log_signal.emit(f"***** Error on instruction {current_row}: {e} *****")
            progress = int((current_row / total) * 100)
            self.progress_signal.emit(progress)
            time.sleep(0.1)
        # Final validation after processing all rows
        validation_prompt = (
            f"You have just finished iterating through a list of instructions in a spreadsheet. "
            f"You must validate that the outputs in the spreadsheet were successfully created in {directory_path}. "
            "Hash each of these files and store their hashes in runhash.txt. "
            "Move all the files, including runhash.txt to a new, timestamped folder in this directory in this format e.g. '20240214112154' and rename runhash.txt to the folder name. "
            "Here are the instructions: "
        )
        spreadsheet_data = ", ".join([str(r) for _, r in df.iterrows()])
        self.log_signal.emit("***** Validating output... *****")
        validation_response = interpreter.chat(validation_prompt + " " + spreadsheet_data)
        self.log_signal.emit(validation_response)

    def process_csv_cli(self):
        directory_path = os.path.dirname(self.file_path)
        prompt = f"Follow these instructions to edit the input file. Create the output file to store your response. " \
                 f"If there is no input or output, just follow the instructions. Operate in this filepath: {directory_path} Instructions: "
        try:
            df = pd.read_csv(self.file_path)
        except Exception as e:
            self.log_signal.emit(f"Error reading CSV: {e}")
            return
        column_names = df.columns
        total = len(df)
        for index, row in df.iterrows():
            current_row = index + 1
            row_data_str = ", ".join([f"{col}: {row[col]}" for col in column_names if pd.notna(row[col])])
            response = interpreter.chat(prompt + row_data_str)
            self.log_signal.emit(response)
            validation_prompt = (
                f"You have just finished iterating through a list of instructions in a CSV file. "
                f"You must validate that the outputs in the CSV were successfully created in {directory_path}. "
                "Here are the instructions: "
            )
            validation_response = interpreter.chat(validation_prompt + " " + row_data_str)
            self.log_signal.emit(validation_response)
            progress = int((current_row / total) * 100)
            self.progress_signal.emit(progress)
            time.sleep(0.1)
        # Final validation for CSV
        validation_prompt = (
            f"You have just finished iterating through a list of instructions in a CSV file. "
            f"You must validate that the outputs in the CSV were successfully created in {directory_path}. "
            "Here are the instructions: "
        )
        csv_data = ", ".join([str(r) for _, r in df.iterrows()])
        self.log_signal.emit("***** Validating output... *****")
        validation_response = interpreter.chat(validation_prompt + " " + csv_data)
        self.log_signal.emit(validation_response)

    def process_csv_env(self):
        self.process_csv_cli()


class ManualInstructionWorker(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, instruction_text, parent=None):
        super().__init__(parent)
        self.instruction_text = instruction_text

    def run(self):
        try:
            self.log_signal.emit("Processing manual instruction...")
            response = interpreter.chat(self.instruction_text)
            self.log_signal.emit("Response:\n" + response)
        except Exception as e:
            self.log_signal.emit(f"Error processing manual instruction: {e}")
        self.finished_signal.emit()


# --------------------------
# Agents Tab for Managing Agents
# --------------------------
class AgentsTab(QWidget):
    AGENTS_FILE = "agents.json"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.agents = []
        self.init_ui()
        self.load_agents()

    def init_ui(self):
        layout = QVBoxLayout()

        # Table to display agents
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Name", "Prompt"])
        self.table.cellClicked.connect(self.load_agent_into_fields)
        layout.addWidget(QLabel("Saved Agents:"))
        layout.addWidget(self.table)

        # Input fields for agent name and prompt
        form_layout = QHBoxLayout()
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Agent Name")
        self.prompt_edit = QTextEdit()
        self.prompt_edit.setPlaceholderText("Agent Prompt")
        form_layout.addWidget(QLabel("Name:"))
        form_layout.addWidget(self.name_edit)
        form_layout.addWidget(QLabel("Prompt:"))
        form_layout.addWidget(self.prompt_edit)
        layout.addLayout(form_layout)

        # Buttons for Add, Update, Delete, Activate
        btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("Add Agent")
        self.add_btn.clicked.connect(self.add_agent)
        self.update_btn = QPushButton("Update Agent")
        self.update_btn.clicked.connect(self.update_agent)
        self.delete_btn = QPushButton("Delete Agent")
        self.delete_btn.clicked.connect(self.delete_agent)
        self.activate_btn = QPushButton("Activate Agent")
        self.activate_btn.clicked.connect(self.activate_agent)
        btn_layout.addWidget(self.add_btn)
        btn_layout.addWidget(self.update_btn)
        btn_layout.addWidget(self.delete_btn)
        btn_layout.addWidget(self.activate_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def load_agents(self):
        if os.path.exists(self.AGENTS_FILE):
            try:
                with open(self.AGENTS_FILE, "r", encoding="utf-8") as f:
                    self.agents = json.load(f)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Could not load agents: {e}")
                self.agents = []
        else:
            self.agents = []
        self.refresh_table()

    def save_agents(self):
        try:
            with open(self.AGENTS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.agents, f, indent=4)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not save agents: {e}")

    def refresh_table(self):
        self.table.setRowCount(0)
        for agent in self.agents:
            row_pos = self.table.rowCount()
            self.table.insertRow(row_pos)
            self.table.setItem(row_pos, 0, QTableWidgetItem(agent.get("name", "")))
            self.table.setItem(row_pos, 1, QTableWidgetItem(agent.get("prompt", "")))

    def load_agent_into_fields(self, row, column):
        agent = self.agents[row]
        self.name_edit.setText(agent.get("name", ""))
        self.prompt_edit.setPlainText(agent.get("prompt", ""))

    def add_agent(self):
        name = self.name_edit.text().strip()
        prompt = self.prompt_edit.toPlainText().strip()
        if not name or not prompt:
            QMessageBox.warning(self, "Input Error", "Please provide both name and prompt.")
            return
        new_agent = {"name": name, "prompt": prompt}
        self.agents.append(new_agent)
        self.save_agents()
        self.refresh_table()
        self.clear_fields()

    def update_agent(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Selection Error", "Please select an agent to update.")
            return
        name = self.name_edit.text().strip()
        prompt = self.prompt_edit.toPlainText().strip()
        if not name or not prompt:
            QMessageBox.warning(self, "Input Error", "Please provide both name and prompt.")
            return
        self.agents[current_row] = {"name": name, "prompt": prompt}
        self.save_agents()
        self.refresh_table()
        self.clear_fields()

    def delete_agent(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Selection Error", "Please select an agent to delete.")
            return
        del self.agents[current_row]
        self.save_agents()
        self.refresh_table()
        self.clear_fields()

    def activate_agent(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Selection Error", "Please select an agent to activate.")
            return
        agent = self.agents[current_row]
        # Append agent details to the base system message.
        new_system_message = base_system_message + f"\nAgent Name: {agent.get('name')}\nAgent Prompt: {agent.get('prompt')}"
        interpreter.system_message = new_system_message
        QMessageBox.information(self, "Agent Activated", "Agent activated and system message updated.")

    def clear_fields(self):
        self.name_edit.clear()
        self.prompt_edit.clear()


# --------------------------
# Main Application Window with PyQt UI
# --------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Interpreter UI")
        self.resize(900, 700)
        self.file_worker = None
        self.manual_worker = None
        self.init_ui()

    def init_ui(self):
        self.tabs = QTabWidget()
        self.file_tab = QWidget()
        self.manual_tab = QWidget()
        self.agents_tab = AgentsTab()
        self.tabs.addTab(self.file_tab, "File Processing")
        self.tabs.addTab(self.manual_tab, "Manual Instructions")
        self.tabs.addTab(self.agents_tab, "Agents")

        # --- File Processing Tab ---
        file_layout = QVBoxLayout()
        file_select_layout = QHBoxLayout()
        self.file_path_edit = QLineEdit()
        self.browse_button = QPushButton("Browse")
        self.browse_button.clicked.connect(self.browse_file)
        file_select_layout.addWidget(QLabel("Spreadsheet/CSV File:"))
        file_select_layout.addWidget(self.file_path_edit)
        file_select_layout.addWidget(self.browse_button)
        file_layout.addLayout(file_select_layout)

        self.start_file_button = QPushButton("Start Processing")
        self.start_file_button.clicked.connect(self.start_file_processing)
        file_layout.addWidget(self.start_file_button)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        file_layout.addWidget(self.progress_bar)

        self.file_log = QTextEdit()
        self.file_log.setReadOnly(True)
        file_layout.addWidget(QLabel("Processing Log:"))
        file_layout.addWidget(self.file_log)
        self.file_tab.setLayout(file_layout)

        # --- Manual Instructions Tab ---
        manual_layout = QVBoxLayout()
        self.manual_edit = QTextEdit()
        self.manual_edit.setPlaceholderText("Enter your instruction(s) here...")
        self.process_manual_button = QPushButton("Process Instruction")
        self.process_manual_button.clicked.connect(self.start_manual_processing)
        self.manual_log = QTextEdit()
        self.manual_log.setReadOnly(True)
        manual_layout.addWidget(QLabel("Instruction Input:"))
        manual_layout.addWidget(self.manual_edit)
        manual_layout.addWidget(self.process_manual_button)
        manual_layout.addWidget(QLabel("Response Log:"))
        manual_layout.addWidget(self.manual_log)
        self.manual_tab.setLayout(manual_layout)

        self.setCentralWidget(self.tabs)

        # Pre-fill file path if provided via CLI or environment variable
        if len(sys.argv) >= 2:
            self.file_path_edit.setText(sys.argv[1])
        elif os.getenv("SPREADSHEET_PATH"):
            self.file_path_edit.setText(os.getenv("SPREADSHEET_PATH"))

    def browse_file(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Spreadsheet/CSV File", "",
                                                   "Spreadsheets (*.xls *.xlsx *.ods);;CSV Files (*.csv)", options=options)
        if file_path:
            self.file_path_edit.setText(file_path)

    def start_file_processing(self):
        file_path = self.file_path_edit.text().strip()
        if not file_path or not os.path.exists(file_path):
            QMessageBox.warning(self, "Invalid File", "Please select a valid file.")
            return
        self.start_file_button.setEnabled(False)
        self.file_log.append("Starting file processing...\n")
        self.progress_bar.setValue(0)
        self.file_worker = FileProcessingWorker(file_path, processing_mode)
        self.file_worker.log_signal.connect(self.update_file_log)
        self.file_worker.progress_signal.connect(self.update_progress)
        self.file_worker.finished_signal.connect(self.file_processing_finished)
        self.file_worker.start()

    def update_file_log(self, message):
        self.file_log.append(message)

    def update_progress(self, value):
        self.progress_bar.setValue(value)

    def file_processing_finished(self):
        self.file_log.append("\nFile processing finished.")
        self.start_file_button.setEnabled(True)

    def start_manual_processing(self):
        instruction = self.manual_edit.toPlainText().strip()
        if not instruction:
            QMessageBox.warning(self, "Empty Instruction", "Please enter an instruction.")
            return
        self.process_manual_button.setEnabled(False)
        self.manual_log.append("Starting manual instruction processing...\n")
        self.manual_worker = ManualInstructionWorker(instruction)
        self.manual_worker.log_signal.connect(self.update_manual_log)
        self.manual_worker.finished_signal.connect(self.manual_processing_finished)
        self.manual_worker.start()

    def update_manual_log(self, message):
        self.manual_log.append(message)

    def manual_processing_finished(self):
        self.manual_log.append("\nManual instruction processing finished.")
        self.process_manual_button.setEnabled(True)


# --------------------------
# Application Entry Point
# --------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
