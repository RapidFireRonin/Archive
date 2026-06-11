import sys
import requests
from PyQt5.QtWidgets import QApplication, QVBoxLayout, QHBoxLayout, QWidget, QPushButton, QLineEdit, QTextEdit


class ChatBotWindow(QWidget):
    def __init__(self):
        super().__init__()

        # Set up the window
        self.setWindowTitle("Chatbot")
        self.setMinimumSize(400, 500)

        # Set up the chat history text box
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)

        # Set up the user input text box
        self.user_input = QLineEdit()

        # Set up the send button
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_message)

        # Set up the layout
        chat_layout = QVBoxLayout()
        chat_layout.addWidget(self.chat_history)
        input_layout = QHBoxLayout()
        input_layout.addWidget(self.user_input)
        input_layout.addWidget(self.send_button)
        chat_layout.addLayout(input_layout)
        self.setLayout(chat_layout)

    def send_message(self):
        # Get the user input
        message = self.user_input.text()

        # Clear the user input line edit
        self.user_input.clear()

        # Add the user message to the chat history
        self.chat_history.setText(self.chat_history.text() + "You: " + message + "\n")

        # Send the user message to the Flask app and receive the AI's response message
        response = requests.post('http://localhost:5000/chat', json={'messages': [
            {'role': 'user', 'content': message},
            {'role': 'system', 'content': 'Hello! I\'m here to help you.'}
        ]}).json()

        # Add the AI's response message to the chat history
        self.chat_history.setText(self.chat_history.text() + "Chatbot: " + response['message'] + "\n")


if __name__ == '__main__':
    # Set up the PyQt application
    app = QApplication(sys.argv)

    # Set up the chatbot window
    chatbot_window = ChatBotWindow()
    chatbot_window.show()

    # Run the PyQt application
    sys.exit(app.exec_())
