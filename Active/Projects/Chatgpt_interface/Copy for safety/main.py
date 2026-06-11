import sys
import json
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QLineEdit, QPushButton, QComboBox, QVBoxLayout, QWidget, QTextEdit, QSizePolicy, QDialog
from add_profile import AddProfileWindow
from config import OPENAI_API_KEY
import openai
from PyQt5.QtCore import Qt

class MainWindow(QMainWindow):
    def __init__(self):
        openai.api_key = OPENAI_API_KEY
        super().__init__()
        self.init_ui()
        
        self.button_edit_profile.clicked.connect(self.edit_profile)
        self.button_delete_profile.clicked.connect(self.delete_profile)

    def delete_profile(self):
        profile = self.combo_profiles.currentText()
        self.combo_profiles.removeItem(self.combo_profiles.currentIndex())

        with open('profiles.json', 'r') as file:
            profiles = json.load(file)

        profiles.pop(profile)

        with open('profiles.json', 'w') as file:
            json.dump(profiles, file)

        self.button_edit_profile.clicked.connect(self.edit_profile)
    def edit_profile(self):
        profile = self.combo_profiles.currentText()

        with open('profiles.json', 'r') as file:
            profiles = json.load(file)

        self.edit_profile_window = EditProfileWindow(self, profiles, profile)
        self.edit_profile_window.show()



    def init_ui(self):
        self.setWindowTitle('GPT Expert Profiles')

        # Initialize UI elements
        self.label_profile = QLabel('Select Profile:', self)
        self.combo_profiles = QComboBox(self)
        self.label_prompt = QLabel('Enter Prompt:', self)
        self.edit_prompt = QLineEdit(self)
        self.button_generate = QPushButton('Generate', self)
        self.button_new_profile = QPushButton('New Profile', self)
        self.response_display = QTextEdit(self)
        self.button_delete_profile = QPushButton('Delete Profile', self)
        self.button_edit_profile = QPushButton('Edit Profile', self)

        self.response_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.response_display.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn) # Set vertical scroll bar policy to always on

        

        # Set the layout
        layout = QVBoxLayout()
        layout.addWidget(self.label_profile)
        layout.addWidget(self.combo_profiles)
        layout.addWidget(self.label_prompt)
        layout.addWidget(self.edit_prompt)
        layout.addWidget(self.button_generate)
        layout.addWidget(self.button_new_profile)
        layout.addWidget(self.response_display)
        layout.addWidget(self.button_delete_profile)
        layout.addWidget(self.button_edit_profile)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Connect signals and slots
        self.button_generate.clicked.connect(self.generate_response)
        self.button_new_profile.clicked.connect(self.open_add_profile_window)

        # Load profiles
        self.load_profiles()

    def add_profile_to_combo(self, profile_name):
        self.combo_profiles.addItem(profile_name)

    def generate_response(self):
        profile = self.combo_profiles.currentText()
        prompt = self.edit_prompt.text()

        with open('profiles.json', 'r') as file:
            profiles = json.load(file)

        profile_info = profiles[profile]

        messages = [
            {"role": "system", "content": f"You are now talking to {profile}, a {profile_info['role']}."},
            {"role": "user", "content": profile_info['goal']},
            {"role": "user", "content": prompt}
        ]

        completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=messages
        )

        response = completion['choices'][0]['message']['content']
        self.response_display.setText(response)
        

    def open_add_profile_window(self):
        self.add_profile_window = AddProfileWindow(self, self)
        self.add_profile_window.show()

    def load_profiles(self):
        try:
            with open('profiles.json', 'r') as file:
                try:
                    profiles = json.load(file)
                except json.JSONDecodeError:
                    print("Invalid or empty profiles file. Creating a new one.")
                    profiles = {}
                    with open('profiles.json', 'w') as new_file:
                        json.dump(profiles, new_file)

                for profile_name in profiles:
                    self.combo_profiles.addItem(profile_name)
        except FileNotFoundError:
            print("Profiles file not found. Creating a new one.")
            profiles = {}
            with open('profiles.json', 'w') as file:
                json.dump(profiles, file)

class EditProfileWindow(QDialog):
    def __init__(self, parent, profiles_dict, selected_profile):
        super().__init__(parent)
        self.profiles_dict = profiles_dict
        self.selected_profile = selected_profile
        self.init_ui()

    def init_ui(self):
            self.setWindowTitle('Edit Profile')

            # Initialize UI elements
            self.label_name = QLabel('Profile Name:', self)
            self.edit_name = QLineEdit(self)
            self.edit_name.setText(self.selected_profile)
            self.label_role = QLabel('Role:', self)
            self.edit_role = QLineEdit(self)
            self.edit_role.setText(self.profiles_dict[self.selected_profile]['role'])
            self.label_goal = QLabel('Goal:', self)
            self.edit_goal = QLineEdit(self)
            self.edit_goal.setText(self.profiles_dict[self.selected_profile]['goal'])
            self.button_delete = QPushButton('Delete', self)
            self.button_save = QPushButton('Save', self)

            # Set the layout
            layout = QVBoxLayout()
            layout.addWidget(self.label_name)
            layout.addWidget(self.edit_name)
            layout.addWidget(self.label_role)
            layout.addWidget(self.edit_role)
            layout.addWidget(self.label_goal)
            layout.addWidget(self.edit_goal)
            layout.addWidget(self.button_delete)
            layout.addWidget(self.button_save)

            self.setLayout(layout)

            # Connect signals and slots
            self.button_delete.clicked.connect(self.delete_profile)
            self.button_save.clicked.connect(self.save_profile)

    def delete_profile(self):
            del self.profiles_dict[self.selected_profile]
            self.parent().combo_profiles.removeItem(self.parent().combo_profiles.currentIndex())
            self.close()

    def save_profile(self):
        new_name = self.edit_name.text()
        new_role = self.edit_role.text()
        new_goal = self.edit_goal.text()
        if new_name != self.selected_profile:
            self.profiles_dict[new_name] = self.profiles_dict.pop(self.selected_profile)
            self.parent().combo_profiles.setItemText(self.parent().combo_profiles.currentIndex(), new_name)
        self.profiles_dict[new_name]['role'] = new_role
        self.profiles_dict[new_name]['goal'] = new_goal
        self.close()
        with open('profiles.json', 'w') as file:
            json.dump(self.profiles_dict, file, indent=4)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    main_win = MainWindow()
    main_win.show()
    sys.exit(app.exec_())
