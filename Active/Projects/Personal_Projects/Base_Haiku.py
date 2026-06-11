import sys
import anthropic
import os
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton, QTextEdit
from PyQt5.QtGui import QColor, QTextCursor

# Initialize the Anthropic client
client = anthropic.Anthropic()

class ChatbotUI(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        # Set up the layout
        layout = QVBoxLayout()

        # Create a text edit to display the conversation
        self.conversation = QTextEdit()
        self.conversation.setReadOnly(True)
        layout.addWidget(self.conversation)

        # Create an input field for the user to type messages
        self.input = QLineEdit()
        layout.addWidget(self.input)

        # Create a send button
        self.send_button = QPushButton('Send')
        self.send_button.clicked.connect(self.send_message)
        layout.addWidget(self.send_button)

        # Set the layout
        self.setLayout(layout)

        # Set the window title and size
        self.setWindowTitle('Chatbot')
        self.setGeometry(300, 300, 400, 300)

    def append_text(self, text, color):
        cursor = self.conversation.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.conversation.setTextCursor(cursor)

        self.conversation.setTextColor(QColor(color))
        self.conversation.insertPlainText(text + '\n')

    def send_message(self):
        # Get the user's message from the input field
        user_message = self.input.text()
        if not user_message:
            return

        # Append the user's message to the conversation
        self.append_text(f'You: {user_message}', 'blue')

        # Clear the input field
        self.input.clear()

        try:
            # Call the Anthropic API
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                temperature=0.0,
                system="Respond only in Yoda-speak.",
                messages=[
                    {"role": "user", "content": user_message}
                ]
            )

            # Extract and append the chatbot's response to the conversation
            if response and response.content:
                bot_response = " ".join(block.text for block in response.content)
                self.append_text(f'Bot: {bot_response}', 'green')
            else:
                self.append_text('Bot: Error in response', 'red')
        except Exception as e:
            self.append_text(f'Error: {e}', 'red')

def main():
    app = QApplication(sys.argv)
    chatbot_ui = ChatbotUI()
    chatbot_ui.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
