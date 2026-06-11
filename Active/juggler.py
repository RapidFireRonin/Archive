import sys
import os
import shutil
import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QPushButton, QLabel, QFileDialog, QTableWidget, 
                             QTableWidgetItem, QLineEdit, QDialog, QComboBox, QHBoxLayout, QMessageBox, QWidget)
from PyQt5.QtCore import QThread, pyqtSignal
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class FileHandler(FileSystemEventHandler):
    def __init__(self, rules, signal):
        super().__init__()
        self.rules = rules
        self.signal = signal

    def on_created(self, event):
        if not event.is_directory:
            for rule in self.rules:
                if self.matches_rule(event.src_path, rule):
                    self.apply_action(event.src_path, rule)

    def matches_rule(self, file_path, rule):
        if rule['file_type'] == "All Files":
            return True
        elif rule['file_type'] == "Text Files" and file_path.endswith(".txt"):
            return True
        elif rule['file_type'] == "PDF Files" and file_path.endswith(".pdf"):
            return True
        elif rule['file_type'] == "Image Files" and file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')):
            return True
        return False

    def apply_action(self, file_path, rule):
        if rule['action'] == 'Move':
            shutil.move(file_path, rule['target'])
        elif rule['action'] == 'Copy':
            shutil.copy(file_path, rule['target'])
        elif rule['action'] == 'Delete':
            os.remove(file_path)
        elif rule['action'] == 'Rename':
            filename, ext = os.path.splitext(os.path.basename(file_path))
            new_name = rule['rename_pattern']
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            counter = rule.get('counter', 0)
            rule['counter'] = counter + 1
            new_name = new_name.replace("{filename}", filename)
            new_name = new_name.replace("{ext}", ext)
            new_name = new_name.replace("{date}", datetime.date.today().strftime("%Y-%m-%d"))
            new_name = new_name.replace("{time}", timestamp.split("_")[1])
            new_name = new_name.replace("{counter}", str(counter).zfill(4))
            new_path = os.path.join(rule['target'], new_name)
            os.rename(file_path, new_path)
        elif rule['action'] == 'Compress':
            compressed_path = os.path.join(rule['target'], os.path.basename(file_path) + ".zip")
            shutil.make_archive(compressed_path.replace(".zip", ""), 'zip', os.path.dirname(file_path), os.path.basename(file_path))
            os.remove(file_path)
        self.signal.emit(f"Rule applied: {rule['action']} to {file_path}")

class MonitorThread(QThread):
    log_signal = pyqtSignal(str)

    def __init__(self, folder, rules):
        super().__init__()
        self.folder = folder
        self.rules = rules
        self.observer = Observer()

    def run(self):
        event_handler = FileHandler(self.rules, self.log_signal)
        self.observer.schedule(event_handler, self.folder, recursive=True)
        self.observer.start()
        self.exec_()

    def stop(self):
        self.observer.stop()
        self.observer.join()

class RuleDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add Rule")
        self.setLayout(QVBoxLayout())

        self.file_type_label = QLabel("File Type:")
        self.file_type_label.setToolTip("Select the type of files this rule should apply to.")
        self.file_type_combo = QComboBox()
        self.file_type_combo.addItems(["All Files", "Text Files", "PDF Files", "Image Files"])

        self.action_label = QLabel("Action:")
        self.action_label.setToolTip("Select the action to perform on matching files.")
        self.action_combo = QComboBox()
        self.action_combo.addItems(["Move", "Copy", "Delete", "Rename", "Compress"])
        self.action_combo.currentIndexChanged.connect(self.update_inputs_visibility)

        self.target_label = QLabel("Target Folder:")
        self.target_label.setToolTip("Specify the folder where files should be moved, copied, or renamed.")
        self.target_input = QLineEdit()
        self.target_button = QPushButton("Browse")
        self.target_button.setToolTip("Browse to select the target folder.")
        self.target_button.clicked.connect(self.select_folder)

        self.rename_label = QLabel("Rename Pattern:")
        self.rename_label.setToolTip("Choose a rename pattern. Use placeholders like {filename}, {ext}, {date}, {time}, {counter}.")
        self.rename_combo = QComboBox()
        self.rename_combo.addItems([
            "{filename}_backup{ext}",
            "{filename}_renamed{ext}",
            "{filename}_{date}_{time}{ext}",
            "document_{date}{ext}",
            "image_{time}{ext}",
            "file_{counter}{ext}",
            "report_{date}_{counter}{ext}"
        ])
        self.rename_label.hide()
        self.rename_combo.hide()

        form_layout = QVBoxLayout()
        form_layout.addWidget(self.file_type_label)
        form_layout.addWidget(self.file_type_combo)
        form_layout.addWidget(self.action_label)
        form_layout.addWidget(self.action_combo)
        form_layout.addWidget(self.target_label)

        target_layout = QHBoxLayout()
        target_layout.addWidget(self.target_input)
        target_layout.addWidget(self.target_button)
        form_layout.addLayout(target_layout)

        form_layout.addWidget(self.rename_label)
        form_layout.addWidget(self.rename_combo)

        self.layout().addLayout(form_layout)

        self.buttons = QHBoxLayout()
        self.ok_button = QPushButton("OK")
        self.ok_button.setToolTip("Save this rule.")
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setToolTip("Cancel and close this dialog.")

        self.ok_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

        self.buttons.addWidget(self.ok_button)
        self.buttons.addWidget(self.cancel_button)
        self.layout().addLayout(self.buttons)

    def update_inputs_visibility(self):
        if self.action_combo.currentText() == "Rename":
            self.rename_label.show()
            self.rename_combo.show()
        else:
            self.rename_label.hide()
            self.rename_combo.hide()

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Target Folder")
        if folder:
            self.target_input.setText(folder)

    def get_rule(self):
        return {
            'file_type': self.file_type_combo.currentText(),
            'action': self.action_combo.currentText(),
            'target': self.target_input.text(),
            'rename_pattern': self.rename_combo.currentText() if self.action_combo.currentText() == "Rename" else "",
            'counter': 0
        }

class FileJugglerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("File Juggler")
        self.rules = []

        self.main_widget = QWidget()
        self.setCentralWidget(self.main_widget)
        self.layout = QVBoxLayout()
        self.main_widget.setLayout(self.layout)

        self.folder_label = QLabel("Monitored Folder: None")
        self.folder_label.setToolTip("Displays the folder currently being monitored.")
        self.select_folder_button = QPushButton("Select Folder")
        self.select_folder_button.setToolTip("Select the folder to monitor for file changes.")
        self.select_folder_button.clicked.connect(self.select_folder)

        self.rules_table = QTableWidget(0, 5)
        self.rules_table.setHorizontalHeaderLabels(["File Type", "Action", "Target", "Rename Pattern", "Extra Info"])
        self.rules_table.setToolTip("Lists all the defined rules.")

        self.add_rule_button = QPushButton("Add Rule")
        self.add_rule_button.setToolTip("Add a new rule to manage files.")
        self.add_rule_button.clicked.connect(self.add_rule)

        self.start_button = QPushButton("Start Monitoring")
        self.start_button.setToolTip("Start monitoring the selected folder with the defined rules.")
        self.start_button.clicked.connect(self.start_monitoring)

        self.log_label = QLabel("Log:")
        self.log_output = QLabel("")
        self.log_output.setWordWrap(True)
        self.log_output.setToolTip("Displays the log of actions performed.")

        self.layout.addWidget(self.folder_label)
        self.layout.addWidget(self.select_folder_button)
        self.layout.addWidget(self.rules_table)
        self.layout.addWidget(self.add_rule_button)
        self.layout.addWidget(self.start_button)
        self.layout.addWidget(self.log_label)
        self.layout.addWidget(self.log_output)

        self.monitor_thread = None

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder to Monitor")
        if folder:
            self.folder_label.setText(f"Monitored Folder: {folder}")
            self.folder = folder

    def add_rule(self):
        dialog = RuleDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            rule = dialog.get_rule()
            self.rules.append(rule)
            self.update_rules_table()

    def update_rules_table(self):
        self.rules_table.setRowCount(len(self.rules))
        for i, rule in enumerate(self.rules):
            self.rules_table.setItem(i, 0, QTableWidgetItem(rule['file_type']))
            self.rules_table.setItem(i, 1, QTableWidgetItem(rule['action']))
            self.rules_table.setItem(i, 2, QTableWidgetItem(rule['target']))
            self.rules_table.setItem(i, 3, QTableWidgetItem(rule['rename_pattern']))
            self.rules_table.setItem(i, 4, QTableWidgetItem(""))

    def start_monitoring(self):
        if not hasattr(self, 'folder') or not self.folder:
            QMessageBox.warning(self, "Error", "Please select a folder to monitor.")
            return

        if not self.rules:
            QMessageBox.warning(self, "Error", "Please add at least one rule.")
            return

        self.monitor_thread = MonitorThread(self.folder, self.rules)
        self.monitor_thread.log_signal.connect(self.update_log)
        self.monitor_thread.start()

        self.start_button.setEnabled(False)
        self.add_rule_button.setEnabled(False)
        self.select_folder_button.setEnabled(False)

    def update_log(self, message):
        self.log_output.setText(self.log_output.text() + message + "\n")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FileJugglerApp()
    window.show()
    sys.exit(app.exec_())
