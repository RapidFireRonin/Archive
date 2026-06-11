import sys
import os
import base64
import threading
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QTextEdit, QPushButton, QLineEdit, QLabel, QFileDialog, QListWidget, 
                             QInputDialog, QSplitter, QStackedWidget)
from PyQt6.QtGui import QPixmap, QColor
from PyQt6.QtCore import Qt, pyqtSlot, QBuffer
from openai import OpenAI
import speech_recognition as sr
import pyttsx3

class MinimalistButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("""
            QPushButton {
                background-color: #4a4a4a;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5a5a5a;
            }
            QPushButton:pressed {
                background-color: #3a3a3a;
            }
        """)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GPT-4O-Mini Chat and Vision App")
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #2b2b2b;
                color: #ffffff;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QTextEdit, QLineEdit, QListWidget {
                background-color: #3a3a3a;
                border: 1px solid #5a5a5a;
                border-radius: 5px;
                padding: 5px;
                font-size: 14px;
            }
            QLabel {
                font-size: 16px;
                font-weight: bold;
            }
        """)
        
        self.client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        self.system_prompts = {
            "default": "You are a helpful assistant.",
            "poetic": "You are a poetic assistant, skilled in explaining complex programming concepts with creative flair."
        }
        self.conversation_history = []
        
        self.tts_engine = pyttsx3.init()
        self.is_voice_enabled = False
        
        self.init_ui()
    
    def init_ui(self):
        central_widget = QWidget()
        main_layout = QHBoxLayout()
        
        # Left Panel (Chat)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        left_layout.addWidget(self.chat_history)
        
        input_layout = QHBoxLayout()
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Type your message here...")
        self.send_button = MinimalistButton("Send")
        self.send_button.clicked.connect(self.on_send)
        self.mic_button = MinimalistButton("🎤")
        self.mic_button.setCheckable(True)
        self.mic_button.toggled.connect(self.toggle_mic_input)
        
        input_layout.addWidget(self.user_input)
        input_layout.addWidget(self.send_button)
        input_layout.addWidget(self.mic_button)
        
        left_layout.addLayout(input_layout)
        
        # Right Panel (Vision and Prompts)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # Stacked Widget for Vision and Prompts
        self.stacked_widget = QStackedWidget()
        
        # Vision Widget
        vision_widget = QWidget()
        vision_layout = QVBoxLayout(vision_widget)
        
        self.image_label = QLabel()
        self.image_label.setFixedSize(300, 300)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("background-color: #3a3a3a; border: 1px solid #5a5a5a; border-radius: 5px;")
        vision_layout.addWidget(self.image_label)
        
        vision_buttons_layout = QHBoxLayout()
        self.upload_button = MinimalistButton("Upload")
        self.upload_button.clicked.connect(self.upload_image)
        self.screenshot_button = MinimalistButton("Screenshot")
        self.screenshot_button.clicked.connect(self.take_screenshot)
        self.interpret_button = MinimalistButton("Interpret")
        self.interpret_button.clicked.connect(self.interpret_image)
        
        vision_buttons_layout.addWidget(self.upload_button)
        vision_buttons_layout.addWidget(self.screenshot_button)
        vision_buttons_layout.addWidget(self.interpret_button)
        
        vision_layout.addLayout(vision_buttons_layout)
        
        # Prompts Widget
        prompts_widget = QWidget()
        prompts_layout = QVBoxLayout(prompts_widget)
        
        self.prompt_list = QListWidget()
        self.prompt_list.addItems(self.system_prompts.keys())
        prompts_layout.addWidget(self.prompt_list)
        
        prompt_buttons_layout = QHBoxLayout()
        self.add_prompt_button = MinimalistButton("Add")
        self.add_prompt_button.clicked.connect(self.add_system_prompt)
        self.edit_prompt_button = MinimalistButton("Edit")
        self.edit_prompt_button.clicked.connect(self.edit_system_prompt)
        self.delete_prompt_button = MinimalistButton("Delete")
        self.delete_prompt_button.clicked.connect(self.delete_system_prompt)
        
        prompt_buttons_layout.addWidget(self.add_prompt_button)
        prompt_buttons_layout.addWidget(self.edit_prompt_button)
        prompt_buttons_layout.addWidget(self.delete_prompt_button)
        
        prompts_layout.addLayout(prompt_buttons_layout)
        
        # Add widgets to stacked widget
        self.stacked_widget.addWidget(vision_widget)
        self.stacked_widget.addWidget(prompts_widget)
        
        # Toggle button for switching between Vision and Prompts
        self.toggle_view_button = MinimalistButton("Switch to Prompts")
        self.toggle_view_button.clicked.connect(self.toggle_right_panel)
        
        # Voice Toggle Button
        self.voice_toggle_button = MinimalistButton("Voice On")
        self.voice_toggle_button.clicked.connect(self.toggle_voice)
        
        right_layout.addWidget(self.stacked_widget)
        right_layout.addWidget(self.toggle_view_button)
        right_layout.addWidget(self.voice_toggle_button)
        
        # Create a splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        
        main_layout.addWidget(splitter)
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        
        # Set window size
        self.resize(1000, 600)
    
    @pyqtSlot()
    def on_send(self):
        if self.mic_button.isChecked():
            self.get_audio_input()
        else:
            user_message = self.user_input.text()
            self.process_user_input(user_message)
    
    def process_user_input(self, user_message):
        self.add_message_to_chat("User", user_message)
        self.conversation_history.append({"role": "user", "content": user_message})
        
        selected_prompt = self.prompt_list.currentItem()
        system_content = self.system_prompts[selected_prompt.text() if selected_prompt else "default"]
        
        try:
            messages = [{"role": "system", "content": system_content}] + self.conversation_history
            completion = self.client.chat.completions.create(
                model="gpt-4",
                messages=messages
            )
            ai_message = completion.choices[0].message.content
            self.add_message_to_chat("AI", ai_message)
            self.conversation_history.append({"role": "assistant", "content": ai_message})
            
            if self.is_voice_enabled:
                self.tts_engine.say(ai_message)
                self.tts_engine.runAndWait()
            
        except Exception as e:
            self.add_message_to_chat("System", f"Error: {str(e)}")
        
        self.user_input.clear()
    
    def add_message_to_chat(self, sender, message):
        color = QColor("#ADD8E6") if sender == "User" else QColor("#90EE90")
        self.chat_history.setTextColor(color)
        self.chat_history.append(f"{sender}: {message}")
    
    @pyqtSlot()
    def upload_image(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Open Image", "", "Image Files (*.png *.jpg *.bmp)")
        if file_name:
            pixmap = QPixmap(file_name)
            self.image_label.setPixmap(pixmap.scaled(self.image_label.size(), Qt.AspectRatioMode.KeepAspectRatio))
    
    @pyqtSlot()
    def take_screenshot(self):
        screen = QApplication.primaryScreen()
        screenshot = screen.grabWindow(0)
        self.image_label.setPixmap(screenshot.scaled(self.image_label.size(), Qt.AspectRatioMode.KeepAspectRatio))
    
    @pyqtSlot()
    def interpret_image(self):
        if self.image_label.pixmap():
            try:
                buffer = QBuffer()
                buffer.open(QBuffer.OpenModeFlag.ReadWrite)
                self.image_label.pixmap().save(buffer, "PNG")
                base64_image = base64.b64encode(buffer.data()).decode('utf-8')

                selected_prompt = self.prompt_list.currentItem()
                system_content = self.system_prompts[selected_prompt.text() if selected_prompt else "default"]

                user_text = self.user_input.text() or "What's in this image?"

                messages = [
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
                    ]}
                ] + self.conversation_history

                response = self.client.chat.completions.create(
                    model="gpt-4o",
                    messages=messages,
                    max_tokens=300,
                )
                interpretation = response.choices[0].message.content
                self.add_message_to_chat("AI", f"Image Interpretation: {interpretation}")
                self.conversation_history.append({"role": "assistant", "content": f"Image Interpretation: {interpretation}"})
            except Exception as e:
                self.add_message_to_chat("System", f"Error interpreting image: {str(e)}")
        else:
            self.add_message_to_chat("System", "Please upload an image or take a screenshot first.")
    
    @pyqtSlot()
    def add_system_prompt(self):
        name, ok = QInputDialog.getText(self, "Add System Prompt", "Enter name for the new prompt:")
        if ok and name:
            content, ok = QInputDialog.getMultiLineText(self, "Add System Prompt", "Enter the prompt content:")
            if ok and content:
                self.system_prompts[name] = content
                self.prompt_list.addItem(name)
    
    @pyqtSlot()
    def edit_system_prompt(self):
        current_item = self.prompt_list.currentItem()
        if current_item:
            name = current_item.text()
            content, ok = QInputDialog.getMultiLineText(self, "Edit System Prompt", 
                                                        f"Edit the prompt content for '{name}':", 
                                                        self.system_prompts[name])
            if ok:
                self.system_prompts[name] = content
    
    @pyqtSlot()
    def delete_system_prompt(self):
        current_item = self.prompt_list.currentItem()
        if current_item:
            name = current_item.text()
            if name != "default":
                del self.system_prompts[name]
                self.prompt_list.takeItem(self.prompt_list.row(current_item))
    
    def toggle_mic_input(self, checked):
        if checked:
            self.user_input.setEnabled(False)
            self.send_button.setText("Recording...")
            threading.Thread(target=self.get_audio_input).start()
        else:
            self.user_input.setEnabled(True)
            self.send_button.setText("Send")
    
    def get_audio_input(self):
        try:
            audio_file = self.record_audio()
            with open(audio_file, "rb") as audio:
                transcript = self.client.audio.transcriptions.create(
                    model="whisper-1", 
                    file=audio
                )
            text = transcript.text
            self.process_user_input(text)
        except Exception as e:
            self.add_message_to_chat("System", f"An error occurred: {str(e)}")
        finally:
            self.mic_button.setChecked(False)
    
    def record_audio(self):
        r = sr.Recognizer()
        with sr.Microphone() as source:
            self.add_message_to_chat("System", "Listening...")
            audio = r.listen(source, timeout=5)
        
        filename = "temp_audio.wav"
        with open(filename, "wb") as f:
            f.write(audio.get_wav_data())
        return filename
    
    @pyqtSlot()
    def toggle_right_panel(self):
        current_index = self.stacked_widget.currentIndex()
        new_index = 1 if current_index == 0 else 0
        self.stacked_widget.setCurrentIndex(new_index)
        self.toggle_view_button.setText("Switch to Vision" if new_index == 1 else "Switch to Prompts")
    
    @pyqtSlot()
    def toggle_voice(self):
        self.is_voice_enabled = not self.is_voice_enabled
        self.voice_toggle_button.setText("Voice On" if not self.is_voice_enabled else "Voice Off")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
