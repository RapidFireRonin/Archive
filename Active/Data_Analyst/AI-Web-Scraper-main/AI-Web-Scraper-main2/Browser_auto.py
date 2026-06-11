import sys
import os
import asyncio
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton,
    QTextEdit, QLabel, QLineEdit, QHBoxLayout, QComboBox
)
from PyQt5.QtCore import QThread, pyqtSignal
from langchain_openai import ChatOpenAI
from browser_use import Agent
from pydantic import SecretStr
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Retrieve API keys from environment variables
deepseek_api_key = os.getenv("DEEPSEEK_API_KEY")
openai_api_key = os.getenv("OPENAI_API_KEY")

if not deepseek_api_key:
    raise ValueError("Missing DEEPSEEK_API_KEY environment variable!")
if not openai_api_key:
    raise ValueError("Missing OPENAI_API_KEY environment variable!")

class AgentWorker(QThread):
    # Signals to communicate results and errors back to the UI
    result_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, prompt: str, model: str):
        super().__init__()
        self.prompt = prompt
        self.model = model

    def run(self):
        # Run the async function in this thread
        asyncio.run(self.async_run())

    async def async_run(self):
        try:
            # Determine which API to use based on the selected model.
            if self.model == "deepseek-chat":
                # Use DeepSeek API endpoint with its API key
                llm = ChatOpenAI(
                    base_url="https://api.deepseek.com/v1",
                    model=self.model,
                    api_key=SecretStr(deepseek_api_key),
                    max_tokens=2000
                )
            else:
                # Use OpenAI's API endpoint with the OpenAI API key.
                # The ChatOpenAI class defaults to OpenAI's endpoint if base_url isn't provided.
                llm = ChatOpenAI(
                    model=self.model,
                    api_key=SecretStr(openai_api_key),
                    max_tokens=2000
                )

            # Create the agent using the provided prompt as the task.
            agent = Agent(
                task=self.prompt,
                llm=llm,
                use_vision=False
            )

            # Run the agent asynchronously and capture the result.
            result = await agent.run()
            self.result_signal.emit(str(result))
        except Exception as e:
            self.error_signal.emit(str(e))

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Model Switch Agent UI")
        self.resize(600, 500)
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        # Instruction label
        self.instruction_label = QLabel("Enter your prompt, select a model, and click 'Run Agent':")
        self.layout.addWidget(self.instruction_label)

        # Horizontal layout for the prompt input
        prompt_layout = QHBoxLayout()
        prompt_label = QLabel("Prompt:")
        prompt_layout.addWidget(prompt_label)
        self.prompt_input = QLineEdit()
        self.prompt_input.setText("Go to Reddit, search for 'browser-use', click on the first post and return the first comment.")
        prompt_layout.addWidget(self.prompt_input)
        self.layout.addLayout(prompt_layout)

        # Horizontal layout for model selection
        model_layout = QHBoxLayout()
        model_label = QLabel("Select Model:")
        model_layout.addWidget(model_label)
        self.model_dropdown = QComboBox()
        # Add a few options: deepseek-chat (DeepSeek) and some OpenAI models.
        self.model_dropdown.addItem("gpt-4o-mini-2024-07-18")
        self.model_dropdown.addItem("gpt-3.5-turbo")
        self.model_dropdown.addItem("deepseek-chat")
        model_layout.addWidget(self.model_dropdown)
        self.layout.addLayout(model_layout)

        # Button to run the agent
        self.run_button = QPushButton("Run Agent")
        self.layout.addWidget(self.run_button)

        # Text area for output
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.layout.addWidget(self.text_edit)

        # Connect the button
        self.run_button.clicked.connect(self.run_agent)
        self.worker = None

    def run_agent(self):
        prompt = self.prompt_input.text().strip()
        if not prompt:
            self.text_edit.append("Error: Prompt cannot be empty.")
            return
        model = self.model_dropdown.currentText().strip()
        self.text_edit.append(f"Starting agent using model: {model}")
        self.run_button.setEnabled(False)
        # Create and start the background worker thread with prompt and model
        self.worker = AgentWorker(prompt, model)
        self.worker.result_signal.connect(self.handle_result)
        self.worker.error_signal.connect(self.handle_error)
        self.worker.finished.connect(self.on_worker_finished)
        self.worker.start()

    def handle_result(self, result):
        self.text_edit.append("Agent finished successfully:")
        self.text_edit.append(result)

    def handle_error(self, error):
        self.text_edit.append("Agent encountered an error:")
        self.text_edit.append(error)

    def on_worker_finished(self):
        self.run_button.setEnabled(True)
        self.text_edit.append("Agent run finished.")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
