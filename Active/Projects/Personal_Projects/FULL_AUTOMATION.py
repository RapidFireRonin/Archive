import sys
import os
import shutil
import logging
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QVBoxLayout, QWidget, QMessageBox,
    QLineEdit, QLabel, QHBoxLayout, QListWidget, QDialog, QDialogButtonBox, QComboBox, QFileDialog
)
from PyQt5.QtCore import Qt

# Setup logging
logging.basicConfig(filename='automation_app.log', level=logging.INFO, format='%(asctime)s:%(levelname)s:%(message)s')

# Default parent folder
DEFAULT_PARENT_FOLDER = r'C:\Users\Garrett\Desktop\path'

class ActionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Create/Edit Action')
        self.layout = QVBoxLayout()

        self.label_name = QLabel('Action Name:')
        self.input_name = QLineEdit(self)
        self.layout.addWidget(self.label_name)
        self.layout.addWidget(self.input_name)

        self.label_command = QLabel('Command:')
        self.input_command = QComboBox(self)
        self.input_command.addItems(['create_file', 'create_folder', 'rename', 'move', 'delete'])
        self.input_command.currentIndexChanged.connect(self.update_fields)
        self.layout.addWidget(self.label_command)
        self.layout.addWidget(self.input_command)

        self.label_target = QLabel('Target Path:')
        self.input_target = QLineEdit(self)
        self.layout.addWidget(self.label_target)
        self.layout.addWidget(self.input_target)

        self.browse_button = QPushButton('Browse')
        self.browse_button.clicked.connect(self.browse_target)
        self.layout.addWidget(self.browse_button)

        self.label_content = QLabel('Content (for create_file):')
        self.input_content = QLineEdit(self)
        self.layout.addWidget(self.label_content)
        self.layout.addWidget(self.input_content)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.layout.addWidget(self.buttons)

        self.setLayout(self.layout)
        self.update_fields()

    def get_action(self):
        return (
            self.input_name.text(),
            self.input_command.currentText(),
            self.input_target.text(),
            self.input_content.text()
        )

    def update_fields(self):
        command = self.input_command.currentText()
        if command == 'create_file':
            self.label_content.show()
            self.input_content.show()
        else:
            self.label_content.hide()
            self.input_content.hide()

    def browse_target(self):
        if self.input_command.currentText() in ['move', 'rename', 'delete']:
            file_dialog = QFileDialog(self)
            file_dialog.setFileMode(QFileDialog.AnyFile)
            if file_dialog.exec_():
                file_paths = file_dialog.selectedFiles()
                if file_paths:
                    self.input_target.setText(file_paths[0])
        else:
            directory = QFileDialog.getExistingDirectory(self, "Select Directory")
            if directory:
                self.input_target.setText(directory)

class AutomationApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle('File Management Automation Software')
        self.setGeometry(100, 100, 800, 600)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

        self.layout = QVBoxLayout()
        self.action_list = QListWidget()
        self.layout.addWidget(self.action_list)

        self.button_layout = QHBoxLayout()

        self.add_action_button = QPushButton('Add Action')
        self.add_action_button.clicked.connect(self.add_action)
        self.button_layout.addWidget(self.add_action_button)

        self.edit_action_button = QPushButton('Edit Selected Action')
        self.edit_action_button.clicked.connect(self.edit_selected_action)
        self.button_layout.addWidget(self.edit_action_button)

        self.delete_action_button = QPushButton('Delete Selected Action')
        self.delete_action_button.clicked.connect(self.delete_selected_action)
        self.button_layout.addWidget(self.delete_action_button)

        self.move_up_button = QPushButton('Move Up')
        self.move_up_button.clicked.connect(self.move_action_up)
        self.button_layout.addWidget(self.move_up_button)

        self.move_down_button = QPushButton('Move Down')
        self.move_down_button.clicked.connect(self.move_action_down)
        self.button_layout.addWidget(self.move_down_button)

        self.layout.addLayout(self.button_layout)

        self.execution_layout = QHBoxLayout()

        self.execute_sequence_button = QPushButton('Execute Sequence')
        self.execute_sequence_button.clicked.connect(self.execute_sequence)
        self.execution_layout.addWidget(self.execute_sequence_button)

        self.layout.addLayout(self.execution_layout)

        self.central_widget.setLayout(self.layout)
        self.actions = {}

    def add_action(self):
        dialog = ActionDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            name, command, target, content = dialog.get_action()
            if name and command:
                self.actions[name] = (command, target, content)
                self.action_list.addItem(name)
                logging.info(f'Added action: {name} - Command: {command} - Target: {target} - Content: {content}')
            else:
                self.show_error_message('Action name and command are required.')

    def edit_selected_action(self):
        selected_items = self.action_list.selectedItems()
        if not selected_items:
            return
        item = selected_items[0]
        action_name = item.text()
        if action_name in self.actions:
            command, target, content = self.actions[action_name]
            dialog = ActionDialog(self)
            dialog.input_name.setText(action_name)
            dialog.input_command.setCurrentText(command)
            dialog.input_target.setText(target)
            dialog.input_content.setText(content)
            if dialog.exec_() == QDialog.Accepted:
                new_name, new_command, new_target, new_content = dialog.get_action()
                if new_name and new_command:
                    self.actions.pop(action_name)
                    self.actions[new_name] = (new_command, new_target, new_content)
                    item.setText(new_name)
                    logging.info(f'Edited action: {new_name} - Command: {new_command} - Target: {new_target} - Content: {new_content}')
                else:
                    self.show_error_message('Action name and command are required.')

    def delete_selected_action(self):
        selected_items = self.action_list.selectedItems()
        if not selected_items:
            return
        for item in selected_items:
            action_name = item.text()
            self.action_list.takeItem(self.action_list.row(item))
            if action_name in self.actions:
                del self.actions[action_name]
                logging.info(f'Deleted action: {action_name}')

    def move_action_up(self):
        current_row = self.action_list.currentRow()
        if current_row > 0:
            item = self.action_list.takeItem(current_row)
            self.action_list.insertItem(current_row - 1, item)
            self.action_list.setCurrentRow(current_row - 1)

    def move_action_down(self):
        current_row = self.action_list.currentRow()
        if current_row < self.action_list.count() - 1:
            item = self.action_list.takeItem(current_row)
            self.action_list.insertItem(current_row + 1, item)
            self.action_list.setCurrentRow(current_row + 1)

    def execute_sequence(self):
        for index in range(self.action_list.count()):
            action_name = self.action_list.item(index).text()
            if action_name in self.actions:
                command, target, content = self.actions[action_name]
                try:
                    getattr(self, command)(target, content)
                except Exception as e:
                    self.show_error_message(f"Error executing action '{action_name}': {str(e)}")
                    logging.error(f"Error executing action '{action_name}': {str(e)}")
            else:
                self.show_error_message(f"Unknown action: {action_name}")
                logging.error(f"Unknown action: {action_name}")

    def create_file(self, path, content):
        try:
            if not path.endswith('.txt'):
                path += '.txt'
            with open(path, 'w') as f:
                f.write(content)
            logging.info(f'Created file: {path} with content: {content}')
        except Exception as e:
            self.handle_error(e)

    def create_folder(self, path, _):
        try:
            os.makedirs(path, exist_ok=True)
            logging.info(f'Created folder: {path}')
        except Exception as e:
            self.handle_error(e)

    def rename(self, old_path, new_path):
        try:
            os.rename(old_path, new_path)
            logging.info(f'Renamed {old_path} to {new_path}')
        except Exception as e:
            self.handle_error(e)

    def move(self, src_path, dst_path):
        try:
            shutil.move(src_path, dst_path)
            logging.info(f'Moved {src_path} to {dst_path}')
        except Exception as e:
            self.handle_error(e)

    def delete(self, path, _):
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            logging.info(f'Deleted {path}')
        except Exception as e:
            self.handle_error(e)

    def handle_error(self, error):
        self.show_error_message(str(error))
        logging.error(str(error))

    def show_error_message(self, message):
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Critical)
        msg_box.setText(message)
        msg_box.setWindowTitle("Error")
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.exec_()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    main_win = AutomationApp()
    main_win.show()
    sys.exit(app.exec_())
