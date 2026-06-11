import sys
import json
from PyQt5.QtWidgets import (QApplication, QMainWindow, QLabel, QLineEdit, QPushButton, QComboBox, QVBoxLayout, QWidget,
                             QTextEdit, QSizePolicy, QDialog, QHBoxLayout, QGridLayout)
from config import OPENAI_API_KEY
import openai
from PyQt5.QtCore import Qt


class MainWindow(QMainWindow):
    def __init__(self):
        openai.api_key = OPENAI_API_KEY
        super().__init__()

        self.combo_profiles = QComboBox(self)
        self.subprofile_combos = []  # Add this line to initialize subprofile_combos

        self.init_ui()

        self.button_edit_profile.clicked.connect(self.edit_profile)
        self.button_delete_profile.clicked.connect(self.delete_profile)


    def refresh_subprofile_combos(self):
        with open('profiles.json', 'r') as file:
            profiles = json.load(file)

        for subprofile_combo in self.subprofile_combos:
            current_text = subprofile_combo.currentText()
            subprofile_combo.clear()
            subprofile_combo.addItems(list(profiles.keys()))
            index = subprofile_combo.findText(current_text)
            if index != -1:
                subprofile_combo.setCurrentIndex(index)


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

    def add_subprofile_section(self):
        subprofile_label = QLabel(f"Sub-Profile {len(self.subprofile_combos) + 1}:", self)
        subprofile_combo = QComboBox(self)
        
        # Load profiles from the JSON file
        with open('profiles.json', 'r') as file:
            profiles = json.load(file)
        subprofile_combo.addItems(profiles.keys())

        self.layout_subprofiles.addWidget(subprofile_label)
        self.layout_subprofiles.addWidget(subprofile_combo)

        self.subprofile_combos.append(subprofile_combo)



    def add_subprofile_section(self):
        subprofile_label = QLabel(f"Sub-Profile {len(self.subprofile_combos) + 1}:", self)
        subprofile_combo = QComboBox(self)
        
        # Load profiles from the JSON file
        with open('profiles.json', 'r') as file:
            profiles = json.load(file)
        subprofile_combo.addItems(profiles.keys())

        self.layout_subprofiles.addWidget(subprofile_label)
        self.layout_subprofiles.addWidget(subprofile_combo)

        self.subprofile_combos.append(subprofile_combo)



        # Initialize UI elements
        self.label_profile = QLabel('Select Leader Profile:', self)
        self.label_prompt = QLabel('Enter Prompt:', self)
        self.edit_prompt = QLineEdit(self)
        self.button_generate = QPushButton('Generate', self)
        self.button_new_profile = QPushButton('New Profile', self)
        self.response_display = QTextEdit(self)
        self.button_delete_profile = QPushButton('Delete Profile', self)
        self.button_edit_profile = QPushButton('Edit Profile', self)
        self.button_add_subprofile = QPushButton('Add Sub-Profile', self)
        self.layout_subprofiles = QVBoxLayout()
        self.subprofile_combos = []

        self.response_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.response_display.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOn) # Set vertical scroll bar policy to always on

            # Set the layout
        layout = QGridLayout()
        layout.addWidget(self.label_profile, 0, 0)
        layout.addWidget(self.combo_profiles, 0, 1)
        layout.addWidget(self.label_prompt, 1, 0)
        layout.addWidget(self.edit_prompt, 1, 1)
        layout.addWidget(self.button_generate, 2, 0)
        layout.addWidget(self.button_new_profile, 2, 1)
        layout.addWidget(self.button_edit_profile, 3, 0)
        layout.addWidget(self.button_delete_profile, 3, 1)
        layout.addWidget(self.button_add_subprofile, 4, 0)
        layout.addWidget(self.response_display, 5, 0, 1, 2)

        self.layout_subprofiles = QHBoxLayout()
        layout.addLayout(self.layout_subprofiles, 4, 1)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)


        # Connect signals and slots
        self.button_generate.clicked.connect(self.generate_response)
        self.button_new_profile.clicked.connect(self.open_add_profile_window)
        self.button_add_subprofile.clicked.connect(self.add_subprofile_section)




    def add_profile_to_combo(self, profile_name):
        self.combo_profiles.addItem(profile_name)
       

    def generate_response(self):
        leader_profile = self.combo_profiles.currentText()
        leader_prompt = self.edit_prompt.text()

        with open('profiles.json', 'r') as file:
            profiles = json.load(file)

        leader_profile_info = profiles[leader_profile]

        messages = [
            {"role": "system", "content": f"You are now talking to {leader_profile}, a {leader_profile_info['role']}."},
            {"role": "user", "content": leader_profile_info['goal']},
            {"role": "user", "content": leader_prompt}
        ]

        completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=messages
        )

        leader_response = completion['choices'][0]['message']['content']

        response_text = f"{leader_profile}:\n{leader_response}\n\n"

        for subprofile_combo in self.subprofile_combos:
            subprofile_name = subprofile_combo.currentText()
            subprofile_info = profiles[subprofile_name]

            messages = [
                {"role": "system", "content": f"You are now talking to {subprofile_name}, a {subprofile_info['role']}."},
                {"role": "user", "content": subprofile_info['goal']},
                {"role": "user", "content": leader_prompt}
            ]

            completion = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=messages
            )

            subprofile_response = completion['choices'][0]['message']['content']

            response_text += f"{subprofile_name}:\n{subprofile_response}\n\n"

        self.response_display.setText(response_text)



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


class AddProfileWindow(QDialog):
    def __init__(self, parent, main_window):
        super().__init__(parent)
        self.main_window = main_window
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle('Add Profile')

        # Initialize UI elements
        self.label_name = QLabel('Profile Name:', self)
        self.edit_name = QLineEdit(self)
        self.label_role = QLabel('Role:', self)
        self.edit_role = QLineEdit(self)
        self.label_goal = QLabel('Goal:', self)
        self.edit_goal = QLineEdit(self)
        self.button_add = QPushButton('Add', self)
        self.button_cancel = QPushButton('Cancel', self)

        # Set the layout
        layout = QVBoxLayout()
        layout.addWidget(self.label_name)
        layout.addWidget(self.edit_name)
        layout.addWidget(self.label_role)
        layout.addWidget(self.edit_role)
        layout.addWidget(self.label_goal)
        layout.addWidget(self.edit_goal)
        layout.addWidget(self.button_add)
        layout.addWidget(self.button_cancel)

        self.setLayout(layout)

        # Connect signals and slots
        self.button_add.clicked.connect(self.add_profile)
        self.button_cancel.clicked.connect(self.close)

    def add_profile(self):
        new_name = self.edit_name.text()
        new_role = self.edit_role.text()
        new_goal = self.edit_goal.text()

        with open('profiles.json', 'r') as file:
            profiles = json.load(file)

        profiles[new_name] = {'role': new_role, 'goal': new_goal}

        with open('profiles.json', 'w') as file:
            json.dump(profiles, file)

        self.main_window.combo_profiles.addItem(new_name)
        self.main_window.refresh_subprofile_combos()
        self.close()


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
