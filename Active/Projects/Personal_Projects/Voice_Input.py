import sys
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox
from PyQt5.QtCore import QTimer
import pyttsx3
from queue import Queue
import os
import anthropic

class TextToSpeechApp(QWidget):
    def __init__(self):
        super().__init__()
        self.text_inputs = []  # Initialize text_inputs before using it
        self.initUI()
        self.queue = Queue()
        self.engine = pyttsx3.init()
        self.timer = QTimer()
        self.timer.timeout.connect(self.process_queue)

        # Initialize the Anthropi client with an API key
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    def initUI(self):
        self.setWindowTitle('Text to Speech App')

        self.layout = QVBoxLayout()

        self.label = QLabel('Enter text:')
        self.layout.addWidget(self.label)

        self.text_input = QLineEdit(self)
        self.layout.addWidget(self.text_input)
        self.text_inputs.append(self.text_input)

        self.add_button = QPushButton('Add Command', self)
        self.add_button.clicked.connect(self.add_input_box)
        self.layout.addWidget(self.add_button)

        self.generate_button = QPushButton('Generate Text', self)
        self.generate_button.clicked.connect(self.generate_text)
        self.layout.addWidget(self.generate_button)

        self.read_button = QPushButton('Read Text', self)
        self.read_button.clicked.connect(self.queue_text)
        self.layout.addWidget(self.read_button)

        self.setLayout(self.layout)

    def add_input_box(self):
        new_input = QLineEdit(self)
        self.layout.addWidget(new_input)
        self.text_inputs.append(new_input)

    def generate_text(self):
        user_input = self.text_input.text().strip()
        preset_text = "Respond to the following user input as if you are directly controlling windows 11 voice access.  Only give known voice access specific commands in a sequence separated by : and no other text.  Do not prefix anything "
        full_input = user_input + preset_text
        try:
            response = self.client.messages.create(
                model="claude-3-haiku-20240307",
                messages=[{"role": "user", "content": full_input}],
                max_tokens=4096,
                temperature=0.5,
            )
            generated_text = response.content[0].text.strip()
            self.text_input.setText(generated_text)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to generate message: {str(e)}")

    def queue_text(self):
        for input_box in self.text_inputs:
            text = input_box.text()
            if text:
                self.queue.put(text)
        if not self.timer.isActive():
            self.timer.start(3000)  # Start the timer with a 3-second interval

    def process_queue(self):
        if not self.queue.empty():
            text = self.queue.get()
            self.read_text(text)
        else:
            self.timer.stop()  # Stop the timer if the queue is empty

    def read_text(self, text):
        # Customize voice properties if needed
        voices = self.engine.getProperty('voices')
        self.engine.setProperty('voice', voices[1].id)  # Change to female voice if available
        self.engine.setProperty('rate', 140)  # Speed of speech
        self.engine.setProperty('volume', 1)  # Volume level (0.0 to 1.0)

        self.engine.say(text)
        self.engine.runAndWait()

def main():
    app = QApplication(sys.argv)
    ex = TextToSpeechApp()
    ex.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
