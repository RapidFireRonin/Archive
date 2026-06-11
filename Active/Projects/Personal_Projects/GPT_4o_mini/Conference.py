import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QLabel, 
    QLineEdit, QTextEdit, QPushButton, QSpinBox, QMessageBox, QScrollArea
)
from PyQt6.QtGui import QColor
from PyQt6.QtCore import Qt
from openai import OpenAI

# Initialize the OpenAI client with the API key from environment variables
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key)

class BoardroomChatbot(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Boardroom Discussion Chatbot")
        self.setGeometry(100, 100, 800, 600)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Input section
        input_layout = QHBoxLayout()
        main_layout.addLayout(input_layout)
        
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Enter your question here...")
        input_layout.addWidget(self.input_box)
        
        self.submit_button = QPushButton("Submit")
        self.submit_button.clicked.connect(self.handle_submit)
        input_layout.addWidget(self.submit_button)
        
        # Response settings
        settings_layout = QHBoxLayout()
        main_layout.addLayout(settings_layout)
        
        settings_layout.addWidget(QLabel("Max tokens per chatbot:"))
        self.max_tokens = QSpinBox()
        self.max_tokens.setRange(1, 500)
        self.max_tokens.setValue(100)
        settings_layout.addWidget(self.max_tokens)
        
        # Chatbot management
        chatbot_management_layout = QHBoxLayout()
        main_layout.addLayout(chatbot_management_layout)
        
        self.add_chatbot_button = QPushButton("+")
        self.add_chatbot_button.clicked.connect(self.add_chatbot)
        chatbot_management_layout.addWidget(self.add_chatbot_button)
        
        self.remove_chatbot_button = QPushButton("-")
        self.remove_chatbot_button.clicked.connect(self.remove_chatbot)
        chatbot_management_layout.addWidget(self.remove_chatbot_button)
        
        # Scroll area for prompts
        scroll_area = QScrollArea()
        main_layout.addWidget(scroll_area)
        scroll_content = QWidget()
        self.prompt_layout = QVBoxLayout(scroll_content)
        scroll_area.setWidget(scroll_content)
        scroll_area.setWidgetResizable(True)
        
        # Custom system prompts
        self.system_prompts = []
        for i in range(4):
            self.add_prompt_widget(i)
        
        # Combined response area
        self.response_area = QTextEdit()
        self.response_area.setReadOnly(True)
        main_layout.addWidget(self.response_area)
        
        self.show()

    def add_prompt_widget(self, index):
        prompt_widget = QWidget()
        prompt_layout = QHBoxLayout(prompt_widget)
        prompt_label = QLabel(f"Chatbot {index + 1} System Prompt:")
        prompt_edit = QLineEdit()
        prompt_edit.setPlaceholderText(f"Enter system prompt for Chatbot {index + 1}")
        prompt_layout.addWidget(prompt_label)
        prompt_layout.addWidget(prompt_edit)
        self.prompt_layout.addWidget(prompt_widget)
        self.system_prompts.append(prompt_edit)

    def add_chatbot(self):
        self.add_prompt_widget(len(self.system_prompts))

    def remove_chatbot(self):
        if len(self.system_prompts) > 1:
            prompt_widget = self.system_prompts.pop().parent()
            self.prompt_layout.removeWidget(prompt_widget)
            prompt_widget.deleteLater()

    def handle_submit(self):
        prompt = self.input_box.text()
        if not prompt:
            QMessageBox.warning(self, 'Input Warning', 'Please enter a question.')
            return
        
        max_tokens = self.max_tokens.value()
        system_prompts = [sp.text() or f"You are participant {i+1} in a board room discussion." for i, sp in enumerate(self.system_prompts)]
        
        # Clear previous responses
        self.response_area.clear()
        
        # Simulate chatbots discussion
        self.simulate_discussion(prompt, system_prompts, max_tokens)
    
    def simulate_discussion(self, prompt, system_prompts, max_tokens):
        responses = self.query_chatbots(prompt, system_prompts, max_tokens)
        
        # Display responses
        self.display_responses(responses)
    
    def query_chatbots(self, prompt, system_prompts, max_tokens):
        try:
            responses = []
            conversation_history = [{"role": "user", "content": prompt}]
            
            for i, system_prompt in enumerate(system_prompts):
                message = [
                    {"role": "system", "content": system_prompt},
                ] + conversation_history
                
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=message,
                    max_tokens=max_tokens,
                    n=1,
                    stop=None,
                    temperature=0.7  # Standard temperature
                )
                
                if response and response.choices:
                    chatbot_response = response.choices[0].message.content.strip()
                    responses.append((i, chatbot_response))
                    conversation_history.append({"role": "assistant", "content": f"Chatbot {i + 1}: {chatbot_response}"})
                else:
                    error_message = "Error in response from GPT."
                    responses.append((i, error_message))
                    conversation_history.append({"role": "assistant", "content": f"Chatbot {i + 1}: {error_message}"})
            
            return responses
        except Exception as e:
            return [(i, f"An error occurred while querying GPT: {str(e)}") for i in range(len(system_prompts))]

    def display_responses(self, responses):
        colors = [
            QColor(70, 130, 180),   # Steel Blue
            QColor(60, 179, 113),   # Medium Sea Green
            QColor(255, 165, 0),    # Orange
            QColor(186, 85, 211)    # Medium Orchid
        ]
        for i, response in responses:
            color = colors[i % len(colors)]
            self.response_area.setTextColor(color)
            self.response_area.append(f"Chatbot {i + 1}: {response}\n")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = BoardroomChatbot()
    sys.exit(app.exec())