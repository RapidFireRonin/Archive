import os
import sys
import base64
import asyncio
import requests
from io import BytesIO
from PIL import Image
import logging
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QTextEdit, QLineEdit, QPushButton, QLabel, QWidget, QFileDialog, QScrollArea, QToolButton)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt, QObject, pyqtSignal, pyqtSlot

logging.basicConfig(level=logging.DEBUG)

class Backend(QObject):
    updateOutput = pyqtSignal(str)
    updateImage = pyqtSignal(str)
    deleteImage = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.conversation_history = []
        self.screenshots = []

        self.prompt_text = """Initial Response:

Fully address the asker's situation and concerns.
Provide immediate advice or reassurance based on the initial input.
Substance Identification Process:

Describe what you see in the image and how you identify the substances.
Example: "I see white powder and paraphernalia; it is likely cocaine."
Scientific Profile:

Name: [Substance Name]
Common Uses: This substance is commonly found in [common uses] and is often used in [specific applications].
Toxicity Levels: [Substance Name] is known to be toxic at levels of [toxicity levels]. Exposure can cause [symptoms and effects] in the human body.
Summary of Actions:

Summarize the key steps the asker should take based on the information provided.
Highlight any immediate actions, safety measures, or consultations with professionals that are necessary.
Disclaimer:

The information provided is based on image analysis and may be subject to inaccuracies.
There is a possibility of hallucinations or incorrect identifications.
It is crucial to consult a medical professional for confirmation and appropriate treatment.
Always follow professional medical advice and safety guidelines.
        """
        
        self.Framework = [{"type": "text", "text": self.prompt_text}]

    @pyqtSlot(str)
    def handle_query(self, question):
        logging.info(f"Question Entered: {question}")
        asyncio.run(self.send_question(question))

    @pyqtSlot(str)
    def upload_image(self, file_path):
        logging.info(f"Image file selected: {file_path}")
        image = Image.open(file_path)
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        img_str = base64.b64encode(buffered.getvalue()).decode('utf-8')
        self.screenshots.append(img_str)
        self.updateImage.emit(file_path)
        logging.debug("Image successfully encoded to base64")

    @pyqtSlot(str)
    def delete_image(self, file_path):
        logging.info(f"Image file to delete: {file_path}")
        # Decode the file_path to find the corresponding base64 string
        try:
            image = Image.open(file_path)
            buffered = BytesIO()
            image.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode('utf-8')
            self.screenshots.remove(img_str)
            self.deleteImage.emit(file_path)
            logging.debug("Image successfully deleted")
        except ValueError:
            logging.error(f"Image not found in the list: {file_path}")

    async def send_question(self, question):
        if not question:
            logging.warning("No question entered")
            return

        contents = self.Framework + [{"type": "text", "text": question}]
        
        for img_str in self.screenshots:
            contents.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_str}", "detail": "low"}})

        self.conversation_history.append({
            "role": "user",
            "content": contents
        })
        logging.debug("Conversation history updated")
        await self.send_request()

    async def send_request(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logging.error("OPENAI_API_KEY environment variable not set.")
            self.updateOutput.emit("Error: OPENAI_API_KEY environment variable not set.")
            return

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        payload = {
            "model": "gpt-4o",
            "messages": self.conversation_history,
            "max_tokens": 1000
        }
        logging.info("Payload created")

        try:
            response = await asyncio.to_thread(requests.post, "https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
            logging.info("API request sent")
            response_data = response.json()
            logging.info("API response received")
            answer = response_data['choices'][0]['message']['content']
            self.updateOutput.emit(f"Assistant: {answer}")
            logging.debug("Response displayed")
            
            self.conversation_history.append({
                "role": "assistant",
                "content": [
                    {"type": "text", "text": answer}
                ]
            })
        except Exception as e:
            logging.error(f"Error: {e}")
            self.updateOutput.emit(f"Error: {str(e)}")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.backend = Backend()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Modern Poison Control Chatbot")
        self.setGeometry(100, 100, 800, 600)

        # Set dark theme
        self.setStyleSheet("""
            QMainWindow, QTextEdit, QLineEdit {
                background-color: #2c3e50;
                color: #ecf0f1;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 5px 10px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)

        main_layout = QVBoxLayout()

        # Chat output
        self.chat_output = QTextEdit()
        self.chat_output.setReadOnly(True)
        main_layout.addWidget(self.chat_output)

        # Input area
        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Enter details or questions...")
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_message)
        input_layout.addWidget(self.input_field)
        input_layout.addWidget(self.send_button)
        main_layout.addLayout(input_layout)

        # Image upload
        image_layout = QVBoxLayout()
        self.upload_button = QPushButton("Upload Images")
        self.upload_button.clicked.connect(self.upload_images)
        self.image_scroll_area = QScrollArea(self)
        self.image_scroll_area.setWidgetResizable(True)
        self.image_widget = QWidget(self)
        self.image_layout = QHBoxLayout(self.image_widget)
        self.image_scroll_area.setWidget(self.image_widget)
        image_layout.addWidget(self.upload_button)
        image_layout.addWidget(self.image_scroll_area)
        main_layout.addLayout(image_layout)

        # Set main layout
        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

        # Connect backend signals
        self.backend.updateOutput.connect(self.update_chat_output)
        self.backend.updateImage.connect(self.add_image_preview)
        self.backend.deleteImage.connect(self.remove_image_preview)

    def send_message(self):
        message = self.input_field.text()
        if message:
            self.chat_output.append(f"You: {message}")
            self.backend.handle_query(message)
            self.input_field.clear()

    def upload_images(self):
        file_dialog = QFileDialog()
        image_paths, _ = file_dialog.getOpenFileNames(self, "Select Images", "", "Image Files (*.png *.jpg *.bmp)")
        if image_paths:
            for image_path in image_paths:
                self.backend.upload_image(image_path)

    @pyqtSlot(str)
    def update_chat_output(self, message):
        self.chat_output.append(message)

    @pyqtSlot(str)
    def add_image_preview(self, image_path):
        container = QWidget()
        image_layout = QVBoxLayout(container)
        label = QLabel(self)
        pixmap = QPixmap(image_path)
        label.setPixmap(pixmap.scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        label.setToolTip(image_path)

        delete_button = QToolButton(self)
        delete_button.setText("X")
        delete_button.clicked.connect(lambda: self.remove_image(image_path, container))

        image_layout.addWidget(label)
        image_layout.addWidget(delete_button)
        self.image_layout.addWidget(container)
    
    def remove_image(self, image_path, container):
        self.backend.delete_image(image_path)
        container.deleteLater()

    @pyqtSlot(str)
    def remove_image_preview(self, image_path):
        for i in reversed(range(self.image_layout.count())):
            container = self.image_layout.itemAt(i).widget()
            if container:
                label = container.findChild(QLabel)
                if label and label.toolTip() == image_path:
                    self.image_layout.takeAt(i).widget().deleteLater()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_())
