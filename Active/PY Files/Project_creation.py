import os
import subprocess
import sys
import logging
from PyQt6 import QtWidgets, QtGui
import streamlit as st
import venv

class ProjectStarterApp(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("New Project Starter")
        self.setGeometry(300, 300, 400, 300)
        self.init_ui()

    def init_ui(self):
        layout = QtWidgets.QVBoxLayout()

        # Label for project type
        self.label_project = QtWidgets.QLabel("Select a project type:")
        layout.addWidget(self.label_project)

        # Dropdown for project type
        self.dropdown_project = QtWidgets.QComboBox()
        self.dropdown_project.addItems(["Chatbot", "Game", "Automation"])
        layout.addWidget(self.dropdown_project)

        # Label for UI type
        self.label_ui = QtWidgets.QLabel("Select a UI type:")
        layout.addWidget(self.label_ui)

        # Dropdown for UI type
        self.dropdown_ui = QtWidgets.QComboBox()
        self.dropdown_ui.addItems(["PyQt", "Streamlit"])
        layout.addWidget(self.dropdown_ui)

        # Start Button
        self.start_btn = QtWidgets.QPushButton("Create Project")
        self.start_btn.clicked.connect(self.create_project)
        layout.addWidget(self.start_btn)

        self.setLayout(layout)

    def create_project(self):
        project_type = self.dropdown_project.currentText()
        ui_type = self.dropdown_ui.currentText()
        base_path = r"C:\Users\Garrett\Desktop\NEW_PROJECT"
        
        # Set up logging
        log_folder = os.path.join(base_path, "logs")
        if not os.path.exists(log_folder):
            os.makedirs(log_folder)
        logging.basicConfig(filename=os.path.join(log_folder, 'project_creation.log'), level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        
        try:
            # Check if base path exists
            if not os.path.exists(base_path):
                os.makedirs(base_path)
            
            # Create a new numbered project folder
            project_number = self.get_next_project_number(base_path)
            project_folder = os.path.join(base_path, f"Project_{project_number}")
            os.makedirs(project_folder, exist_ok=True)

            # Create virtual environment using venv
            venv_path = os.path.join(project_folder, "venv")
            venv.create(venv_path, with_pip=True)

            # Create default files
            self.create_default_files(project_folder, project_type, ui_type)

            # Open VS Code
            vscode_path = r"C:\Users\Garrett\AppData\Local\Programs\Microsoft VS Code\Code.exe"
            if os.path.exists(vscode_path):
                subprocess.Popen([vscode_path, project_folder])
            else:
                subprocess.Popen(["code", project_folder])

            logging.info(f"Project '{project_folder}' created successfully with type '{project_type}' and UI '{ui_type}'.")

        except Exception as e:
            logging.error(f"Error while creating project: {str(e)}")
            QtWidgets.QMessageBox.critical(self, "Error", f"An error occurred: {str(e)}")

    def get_next_project_number(self, base_path):
        try:
            existing_folders = [f for f in os.listdir(base_path) if os.path.isdir(os.path.join(base_path, f))]
            project_numbers = [int(f.split('_')[-1]) for f in existing_folders if f.startswith("Project_") and f.split('_')[-1].isdigit()]
            return max(project_numbers) + 1 if project_numbers else 1
        except Exception as e:
            logging.error(f"Error while getting next project number: {str(e)}")
            raise

    def create_default_files(self, project_folder, project_type, ui_type):
        try:
            file_templates = {
                "chatbot": """
import openai
import os

def main():
    openai.api_key = os.getenv("OPENAI_API_KEY")
    # Your chatbot logic here

if __name__ == "__main__":
    main()
""",
                "game": """
import pygame

def main():
    pygame.init()
    # Your game logic here

if __name__ == "__main__":
    main()
""",
                "automation": """
import os
import subprocess

def main():
    # Your automation script here

if __name__ == "__main__":
    main()
"""
            }

            if project_type.lower() in file_templates:
                with open(os.path.join(project_folder, "main.py" if project_type == "Chatbot" else "game.py" if project_type == "Game" else "automation.py"), 'w') as f:
                    f.write(file_templates[project_type.lower()])

            self.create_common_files(project_folder, ui_type)

            # Create additional resource directories for games or chatbot assets
            if project_type.lower() == "game":
                os.makedirs(os.path.join(project_folder, "assets", "images"), exist_ok=True)
                os.makedirs(os.path.join(project_folder, "assets", "sounds"), exist_ok=True)
                os.makedirs(os.path.join(project_folder, "assets", "videos"), exist_ok=True)
                logging.info(f"Asset directories for game project created successfully.")
            elif project_type.lower() == "chatbot":
                os.makedirs(os.path.join(project_folder, "resources"), exist_ok=True)
                logging.info(f"Resource directory for chatbot project created successfully.")

            logging.info(f"Default files for project type '{project_type}' created successfully.")

        except Exception as e:
            logging.error(f"Error while creating default files: {str(e)}")
            raise

    def create_common_files(self, project_folder, ui_type):
        try:
            readme_content = """
# New Project

This is a new project. Customize as needed.
"""
            with open(os.path.join(project_folder, "README.md"), 'w') as f:
                f.write(readme_content)

            if ui_type == "Streamlit":
                streamlit_template = """
import streamlit as st

def main():
    st.title("Welcome to Your New Streamlit Project!")
    st.write("This is the starting point for your project.")

if __name__ == "__main__":
    main()
"""
                with open(os.path.join(project_folder, "app.py"), 'w') as f:
                    f.write(streamlit_template)
            else:
                html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="style.css">
    <title>New Project</title>
</head>
<body>
    <h1>Welcome to Your New Project!</h1>
    <script src="script.js"></script>
</body>
</html>
"""
                css_template = """
body {
    background-color: #0a192f;
    color: #ccd6f6;
    font-family: Arial, sans-serif;
}
"""
                js_template = """
console.log('Welcome to your new project!');
"""
                
                with open(os.path.join(project_folder, "index.html"), 'w') as f:
                    f.write(html_template)

                with open(os.path.join(project_folder, "style.css"), 'w') as f:
                    f.write(css_template)

                with open(os.path.join(project_folder, "script.js"), 'w') as f:
                    f.write(js_template)

            logging.info(f"Common files for UI type '{ui_type}' created successfully.")

        except Exception as e:
            logging.error(f"Error while creating common files: {str(e)}")
            raise

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = ProjectStarterApp()
    window.show()
    sys.exit(app.exec())
