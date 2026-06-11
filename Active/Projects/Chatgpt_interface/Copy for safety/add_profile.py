import json
from PyQt5.QtWidgets import QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

class AddProfileWindow(QDialog):
    def __init__(self, parent, main_window):
        super().__init__(parent)
        self.main_window = main_window
        self.init_ui()


    def init_ui(self):
        self.setWindowTitle('Add New Profile')

        # Initialize UI elements
        self.label_title = QLabel('Title:', self)
        self.edit_title = QLineEdit(self)
        self.label_role = QLabel('Role:', self)
        self.edit_role = QLineEdit(self)
        self.label_goal = QLabel('Goal:', self)
        self.edit_goal = QLineEdit(self)
        self.button_save = QPushButton('Save', self)

        # Set the layout
        layout = QVBoxLayout()
        layout.addWidget(self.label_title)
        layout.addWidget(self.edit_title)
        layout.addWidget(self.label_role)
        layout.addWidget(self.edit_role)
        layout.addWidget(self.label_goal)
        layout.addWidget(self.edit_goal)
        layout.addWidget(self.button_save)

        self.setLayout(layout)

        # Connect signals and slots
        self.button_save.clicked.connect(self.save_new_profile)

    def save_new_profile(self):
        title = self.edit_title.text()
        role = self.edit_role.text()
        goal = self.edit_goal.text()

        new_profile = {
            "role": role,
            "goal": goal
    }

        try:
            with open('profiles.json', 'r') as file:
                profiles = json.load(file)
        except FileNotFoundError:
            profiles = {}

        profiles[title] = new_profile

        with open('profiles.json', 'w') as file:
            json.dump(profiles, file)

        self.main_window.add_profile_to_combo(title)
        self.close()

