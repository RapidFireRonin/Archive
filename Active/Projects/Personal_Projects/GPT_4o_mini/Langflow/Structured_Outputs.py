import sys
import os
import json
from PyQt6.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QLabel, QTextEdit, QPushButton, QLineEdit
from pydantic import BaseModel, create_model
from typing import Any, Dict, List
from openai import OpenAI

class Step(BaseModel):
    step_number: int
    action: str

class SimpleTest(BaseModel):
    task: str
    steps: List[Step]
    summary: str


# Retrieve API key from environment variables
api_key = os.getenv('OPENAI_API_KEY')
client = OpenAI(api_key=api_key)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GPT Structured Output Demonstrator")
        self.setGeometry(100, 100, 800, 600)

        self.setStyleSheet("""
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

        self.tab_widget = QTabWidget(self)
        self.setCentralWidget(self.tab_widget)

        # Add the tabs
        self.tab_widget.addTab(CustomJSONOutputTab(), "Custom JSON")
        self.tab_widget.addTab(StructuredDataExtractionTab(), "Structured Data Extraction")
        self.tab_widget.addTab(MathTutoringTab(), "Math Tutoring")
        self.tab_widget.addTab(EventInfoExtractionTab(), "Event Information")

class CustomJSONOutputTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.schema_label = QLabel("Define JSON Schema:")
        self.schema_text = QTextEdit()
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

        # Make the output sections visually appealing
        self.output_task.setStyleSheet("font-size: 16px; color: #2c3e50; background-color: #ecf0f1; padding: 10px; border-radius: 5px;")
        self.output_steps.setStyleSheet("font-size: 14px; color: #34495e; background-color: #ecf0f1; padding: 10px; border-radius: 5px;")
        self.output_summary.setStyleSheet("font-size: 16px; color: #2c3e50; background-color: #ecf0f1; padding: 10px; border-radius: 5px;")

        self.generate_button.clicked.connect(self.generate_output)

        layout.addWidget(self.schema_label)
        layout.addWidget(self.schema_text)
        layout.addWidget(self.input_label)
        layout.addWidget(self.input_text)
        layout.addWidget(self.generate_button)
        layout.addWidget(self.output_task)
        layout.addWidget(self.output_steps)
        layout.addWidget(self.output_summary)

        self.setLayout(layout)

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
                model="gpt-4o-mini",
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






def create_dynamic_pydantic_model(schema: Dict[str, Any]) -> BaseModel:
    """
    Create a Pydantic model dynamically based on a JSON schema.
    """
    model_name = schema.get("title", "DynamicModel")
    properties = schema.get("properties", {})

    fields = {
        key: (parse_json_type_to_python(value.get("type", "string")), ...)
        for key, value in properties.items()
    }

    return create_model(model_name, **fields)

def parse_json_type_to_python(json_type: str) -> Any:
    """
    Map JSON types to Python types for Pydantic models.
    """
    type_mapping = {
        "string": str,
        "integer": int,
        "number": float,
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    return type_mapping.get(json_type, str)

class StructuredDataExtractionTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.input_label = QLabel("Paste Research Paper Text Below:")
        self.input_text = QTextEdit()
        self.extract_button = QPushButton("Extract Data")
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)  # Make the output text read-only but selectable

        self.extract_button.clicked.connect(self.extract_data)

        layout.addWidget(self.input_label)
        layout.addWidget(self.input_text)
        layout.addWidget(self.extract_button)
        layout.addWidget(self.output_text)

        self.setLayout(layout)

    def extract_data(self):
        text = self.input_text.toPlainText()

        completion = client.beta.chat.completions.parse(
            model="gpt-4o-2024-08-06",
            messages=[
                {"role": "system", "content": "You are an expert at structured data extraction. Extract information from the following research paper text."},
                {"role": "user", "content": text}
            ],
            response_format=ResearchPaperExtraction,
        )

        result = completion.choices[0].message.parsed

        if result:
            output = (
                f"Title: {result.title}\n"
                f"Authors: {', '.join(result.authors)}\n"
                f"Abstract: {result.abstract}\n"
                f"Keywords: {', '.join(result.keywords)}"
            )
        else:
            output = "The response was not in the expected format."

        self.output_text.setText(output)

class MathTutoringTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.input_label = QLabel("Enter Math Problem:")
        self.input_line = QLineEdit()
        self.solve_button = QPushButton("Solve")
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)  # Make the output text read-only but selectable

        self.solve_button.clicked.connect(self.solve_problem)

        layout.addWidget(self.input_label)
        layout.addWidget(self.input_line)
        layout.addWidget(self.solve_button)
        layout.addWidget(self.output_text)

        self.setLayout(layout)

    def solve_problem(self):
        problem = self.input_line.text()
        
        completion = client.beta.chat.completions.parse(
            model="gpt-4o-2024-08-06",
            messages=[
                {"role": "system", "content": "You are a helpful math tutor. Guide the user through the solution step by step."},
                {"role": "user", "content": problem}
            ],
            response_format=MathReasoning,
        )

        math_reasoning = completion.choices[0].message.parsed

        if math_reasoning:
            steps = "\n".join([f"{step.explanation}: {step.output}" for step in math_reasoning.steps])
            output = f"{steps}\nFinal Answer: {math_reasoning.final_answer}"
        else:
            output = "The response was not in the expected format."

        self.output_text.setText(output)

class EventInfoExtractionTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()

        self.input_label = QLabel("Describe an Event:")
        self.input_line = QLineEdit()
        self.extract_button = QPushButton("Extract Info")
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)  # Make the output text read-only but selectable

        self.extract_button.clicked.connect(self.extract_info)

        layout.addWidget(self.input_label)
        layout.addWidget(self.input_line)
        layout.addWidget(self.extract_button)
        layout.addWidget(self.output_text)

        self.setLayout(layout)

    def extract_info(self):
        description = self.input_line.text()

        completion = client.beta.chat.completions.parse(
            model="gpt-4o-2024-08-06",
            messages=[
                {"role": "system", "content": "Extract the event information."},
                {"role": "user", "content": description}
            ],
            response_format=CalendarEvent,
        )

        result = completion.choices[0].message.parsed

        if result:
            output = (
                f"Event: {result.name}\n"
                f"Date: {result.date}\n"
                f"Participants: {', '.join(result.participants)}"
            )
        else:
            output = "The response was not in the expected format."

        self.output_text.setText(output)

# Define Pydantic models for structured outputs
class Step(BaseModel):
    explanation: str
    output: str

class MathReasoning(BaseModel):
    steps: List[Step]
    final_answer: str

class ResearchPaperExtraction(BaseModel):
    title: str
    authors: List[str]
    abstract: str
    keywords: List[str]

class CalendarEvent(BaseModel):
    name: str
    date: str
    participants: List[str]

def main():
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
