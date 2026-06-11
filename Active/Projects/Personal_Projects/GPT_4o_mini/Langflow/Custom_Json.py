import sys
import os
import json
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QLabel, QTextEdit, QPushButton, QCheckBox
from pydantic import BaseModel
from typing import List
from openai import OpenAI

# Retrieve API key from environment variables
api_key = os.getenv('OPENAI_API_KEY')
client = OpenAI(api_key=api_key)

# Define the SimpleTest Pydantic model
class Step(BaseModel):
    step_number: int
    action: str

class SimpleTest(BaseModel):
    task: str
    steps: List[Step]
    summary: str

class CustomJSONOutputTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        # Add a checkbox to toggle the visibility of the JSON Schema editor
        self.toggle_schema_checkbox = QCheckBox("Edit JSON Schema")
        self.toggle_schema_checkbox.stateChanged.connect(self.toggle_schema_visibility)

        self.schema_label = QLabel("Define JSON Schema:")
        self.schema_text = QTextEdit()
        self.schema_text.setPlainText(json.dumps({
            "title": "SimpleTest",
            "type": "object",
            "properties": {
                "task": {"type": "string"},
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "step_number": {"type": "integer"},
                            "action": {"type": "string"}
                        },
                        "required": ["step_number", "action"]
                    }
                },
                "summary": {"type": "string"}
            },
            "required": ["task", "steps", "summary"]
        }, indent=4))

        self.input_label = QLabel("Input Text:")
        self.input_text = QTextEdit()
        self.generate_button = QPushButton("Generate Output")

        # Create separate QTextEdit widgets for the output sections
        self.output_task = QTextEdit()
        self.output_task.setReadOnly(True)
        self.output_steps = QTextEdit()
        self.output_steps.setReadOnly(True)
        self.output_summary = QTextEdit()
        self.output_summary.setReadOnly(True)

        # Apply the specific styles
        self.setStyleSheet("""
            QWidget {
                font-size: 14px;
                background-color: #ffffff;
            }
            QLineEdit, QTextEdit {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 8px;
                font-size: 14px;
                background-color: #f0f0f0;
                color: #333333;
            }
            QPushButton {
                background-color: #007bff;
                color: white;
                padding: 10px;
                border-radius: 4px;
                border: none;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QLabel {
                color: #333333;
            }
        """)

        self.generate_button.clicked.connect(self.generate_output)

        layout.addWidget(self.toggle_schema_checkbox)
        layout.addWidget(self.schema_label)
        layout.addWidget(self.schema_text)
        layout.addWidget(self.input_label)
        layout.addWidget(self.input_text)
        layout.addWidget(self.generate_button)
        layout.addWidget(self.output_task)
        layout.addWidget(self.output_steps)
        layout.addWidget(self.output_summary)

        self.setLayout(layout)

        # Initially hide the schema editor
        self.schema_label.hide()
        self.schema_text.hide()

    def toggle_schema_visibility(self):
        if self.toggle_schema_checkbox.isChecked():
            self.schema_label.show()
            self.schema_text.show()
        else:
            self.schema_label.hide()
            self.schema_text.hide()

    def generate_output(self):
        input_text = self.input_text.toPlainText()

        try:
            # Define a prompt that instructs the model to generate the structured output
            system_prompt = (
                "You are an AI assistant that helps automate tasks on a PC. "
                "When a user provides a task description, you should break it down into structured steps. "
                "Please format the output according to this structure:\n\n"
                "Task: [A short summary of the task]\n"
                "Steps: [A list of step-by-step actions to complete the task]\n"
                "Summary: [A brief summary of the actions taken]"
            )

            # Use the model to interpret the input and generate the structured response
            completion = client.beta.chat.completions.parse(
                model="gpt-4o-2024-08-06",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": input_text}
                ],
                response_format=SimpleTest,  # Use the defined model
            )

            result = completion.choices[0].message.parsed

            # Clear previous output
            self.output_task.clear()
            self.output_steps.clear()
            self.output_summary.clear()

            if result:
                self.output_task.setText(f"<b>Task:</b> {result.task}")
                steps_text = ""
                for step in result.steps:
                    steps_text += f"<b>Step {step.step_number}:</b> {step.action}<br>"
                self.output_steps.setHtml(steps_text)
                self.output_summary.setText(f"<b>Summary:</b> {result.summary}")
            else:
                self.output_task.setText("The response was not in the expected format.")

        except Exception as e:
            self.output_task.setText(f"Error: {str(e)}")
            print(f"Error: {str(e)}")

def main():
    app = QApplication(sys.argv)
    main_window = QMainWindow()
    main_window.setWindowTitle("GPT Structured Output Demonstrator")
    main_window.setGeometry(100, 100, 800, 600)

    tab = CustomJSONOutputTab()
    main_window.setCentralWidget(tab)

    # Apply the specified style to the main window
    main_window.setStyleSheet("""
        QWidget {
            font-size: 14px;
            background-color: #ffffff;
        }
        QTabWidget::pane {
            border: 1px solid #cccccc;
            background: white;
        }
        QTabWidget::tab-bar {
            left: 5px;
        }
        QTabBar::tab {
            background: #f0f0f0;
            border: 1px solid #cccccc;
            padding: 5px;
            min-width: 50px;
            margin-right: 2px;
        }
        QTabBar::tab:selected {
            background: #ffffff;
            border-bottom-color: #ffffff;
        }
        QComboBox {
            background-color: #f0f0f0;
            color: #333333;
            border: 1px solid #ccc;
            border-radius: 4px;
            padding: 5px;
        }
        QComboBox QAbstractItemView {
            background-color: #ffffff;
            color: #333333;
            selection-background-color: #007bff;
            selection-color: white;
            border: 1px solid #ccc;
        }
        QLineEdit, QTextEdit {
            border: 1px solid #ccc;
            border-radius: 4px;
            padding: 8px;
            font-size: 14px;
            background-color: #f0f0f0;
            color: #333333;
        }
        QPushButton {
            background-color: #007bff;
            color: white;
            padding: 10px;
            border-radius: 4px;
            border: none;
            font-size: 14px;
        }
        QPushButton:hover {
            background-color: #0056b3;
        }
        QLabel {
            color: #333333;
        }
    """)

    main_window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
