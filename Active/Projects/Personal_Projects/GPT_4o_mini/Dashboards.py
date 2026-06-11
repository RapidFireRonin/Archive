import os
import sys
import sqlite3
import openai
import pyttsx3
import sounddevice as sd
import numpy as np
from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QWidget, QLineEdit,
                             QTextEdit, QPushButton, QLabel, QComboBox, QDialog,
                             QHBoxLayout, QTableWidget, QCompleter, QTableWidgetItem, QInputDialog, QHeaderView)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from io import BytesIO
from pydub import AudioSegment
from pydub.playback import play
from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs
from typing import IO

from openai import OpenAI

# Load the API keys from environment variables
api_key = os.getenv("OPENAI_API_KEY")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")

# Initialize ElevenLabs client
print("Initializing ElevenLabs client...")
elevenlabs_client = ElevenLabs(api_key=ELEVENLABS_API_KEY)
print("ElevenLabs client initialized.")

# Initialize OpenAI client
print("Initializing OpenAI client...")
openai_client = OpenAI(api_key=api_key)
print("OpenAI client initialized.")

# Initialize pyttsx3 engine for the free voice option
print("Initializing pyttsx3 engine...")
engine = pyttsx3.init()
print("pyttsx3 engine initialized.")

# SQLite database setup
db_file = "chatbot_personas.db"

def init_db():
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS personas (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        system_prompt TEXT NOT NULL
                    )''')
    conn.commit()
    conn.close()

def get_personas():
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, system_prompt FROM personas")
    personas = cursor.fetchall()
    conn.close()
    return personas

def save_persona(name, system_prompt):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO personas (name, system_prompt) VALUES (?, ?)", (name, system_prompt))
    conn.commit()
    conn.close()

def update_persona(persona_id, name, system_prompt):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("UPDATE personas SET name = ?, system_prompt = ? WHERE id = ?", (name, system_prompt, persona_id))
    conn.commit()
    conn.close()

def delete_persona(persona_id):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM personas WHERE id = ?", (persona_id,))
    conn.commit()
    conn.close()

# Initialize database
init_db()

# Updated database interaction functions using `personas` table
def get_chatbot_names():
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM personas ORDER BY name ASC")
    names = [row[0] for row in cursor.fetchall()]
    conn.close()
    return names

def get_chatbot_by_name(name):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, system_prompt FROM personas WHERE name = ?", (name,))
    chatbot = cursor.fetchone()
    conn.close()
    return chatbot

def text_to_speech_stream(text: str, voice_id: str = None) -> IO[bytes]:
    print(f"text_to_speech_stream called with text: {text}, voice_id: {voice_id}")
    try:
        if voice_id == "OpenAI":
            print("Using OpenAI for text-to-speech.")
            response = openai_client.audio.speech.create(
                model="tts-1",
                voice="nova",
                input=text,
            )
            audio_stream = BytesIO()
            audio_stream.write(response.content)
            audio_stream.seek(0)
            print("Returning audio stream from OpenAI.")
            return audio_stream
        elif voice_id == "pNInz6obpgDQGcFmaJgB":
            print(f"Using ElevenLabs with voice_id: {voice_id}")
            response = elevenlabs_client.text_to_speech.convert(
                voice_id=voice_id,
                output_format="mp3_22050_32",
                text=text,
                model_id="eleven_multilingual_v2",
                voice_settings=VoiceSettings(
                    stability=0.0,
                    similarity_boost=1.0,
                    style=0.0,
                    use_speaker_boost=True,
                ),
            )
            audio_stream = BytesIO()
            for chunk in response:
                if chunk:
                    audio_stream.write(chunk)
            audio_stream.seek(0)
            print("Returning audio stream from ElevenLabs.")
            return audio_stream
        else:
            print("Using pyttsx3 for text-to-speech.")
            engine.say(text)
            engine.runAndWait()
            return None
    except Exception as e:
        print(f"Error in text_to_speech_stream: {str(e)}")
        return None

def play_audio_stream(audio_stream: IO[bytes]):
    print("play_audio_stream called.")
    try:
        # Save the audio stream to a temporary file for debugging
        with open("temp_audio.mp3", "wb") as f:
            f.write(audio_stream.read())
        
        # Play using pydub for more reliable playback
        audio = AudioSegment.from_file("temp_audio.mp3", format="mp3")
        play(audio)

        print("Audio playback completed.")
    except Exception as e:
        print(f"Error in play_audio_stream: {str(e)}")

class GPTStreamThread(QThread):
    update_output = pyqtSignal(str)
    final_response_signal = pyqtSignal(str)

    def __init__(self, prompt, conversation_history):
        super().__init__()
        self.prompt = prompt
        self.conversation_history = conversation_history

    def run(self):
        print(f"GPTStreamThread started with prompt: {self.prompt}")
        full_response = ""
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": self.prompt},
                *self.conversation_history  # Send entire conversation history
            ],
            stream=True
        )
        for chunk in response:
            if chunk.choices[0].delta.content is not None:
                full_response += chunk.choices[0].delta.content
                self.update_output.emit(full_response)  # Stream updates to the UI
        self.final_response_signal.emit(full_response)  # Signal full response for text-to-speech
        print(f"GPT response stream completed with full_response: {full_response}")

class PersonaManagerDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Manage Chatbot Personas")
        self.setGeometry(350, 350, 600, 400)
        
        layout = QVBoxLayout()
        
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "System Prompt"])
        # Use the appropriate method to resize columns
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        
        self.populate_table()
        
        button_layout = QHBoxLayout()
        
        self.add_button = QPushButton("Add Persona")
        self.add_button.clicked.connect(self.add_persona)
        button_layout.addWidget(self.add_button)
        
        self.edit_button = QPushButton("Edit Persona")
        self.edit_button.clicked.connect(self.edit_persona)
        button_layout.addWidget(self.edit_button)
        
        self.delete_button = QPushButton("Delete Persona")
        self.delete_button.clicked.connect(self.delete_persona)
        button_layout.addWidget(self.delete_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def populate_table(self):
        personas = get_personas()
        self.table.setRowCount(len(personas))
        for i, (persona_id, name, system_prompt) in enumerate(personas):
            self.table.setItem(i, 0, QTableWidgetItem(str(persona_id)))
            self.table.setItem(i, 1, QTableWidgetItem(name))
            self.table.setItem(i, 2, QTableWidgetItem(system_prompt))
    
    def add_persona(self):
        name, ok_name = QInputDialog.getText(self, "Add Persona", "Enter persona name:")
        if ok_name:
            system_prompt, ok_prompt = QInputDialog.getText(self, "Add Persona", "Enter system prompt:")
            if ok_prompt:
                save_persona(name, system_prompt)
                self.populate_table()
    
    def edit_persona(self):
        row = self.table.currentRow()
        if row >= 0:
            persona_id = int(self.table.item(row, 0).text())
            name, ok_name = QInputDialog.getText(self, "Edit Persona", "Edit persona name:", text=self.table.item(row, 1).text())
            if ok_name:
                system_prompt, ok_prompt = QInputDialog.getText(self, "Edit Persona", "Edit system prompt:", text=self.table.item(row, 2).text())
                if ok_prompt:
                    update_persona(persona_id, name, system_prompt)
                    self.populate_table()
    
    def delete_persona(self):
        row = self.table.currentRow()
        if row >= 0:
            persona_id = int(self.table.item(row, 0).text())
            delete_persona(persona_id)
            self.populate_table()

class ChatbotApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("GPT-4 Chatbot")
        self.setGeometry(300, 300, 500, 450)

        layout = QVBoxLayout()

        # Persona Manager Button
        self.persona_manager_button = QPushButton("Manage Personas")
        self.persona_manager_button.clicked.connect(self.open_persona_manager)
        layout.addWidget(self.persona_manager_button)

        self.prompt_label = QLabel("System Prompt:")
        layout.addWidget(self.prompt_label)

        self.prompt_input = QLineEdit()
        self.prompt_input.setPlaceholderText("Enter the system prompt here...")
        layout.addWidget(self.prompt_input)

        self.chat_output = QTextEdit()
        self.chat_output.setReadOnly(True)
        layout.addWidget(self.chat_output)

        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Type your message here...")
        layout.addWidget(self.user_input)

        self.voice_label = QLabel("Select Voice:")
        layout.addWidget(self.voice_label)

        self.voice_combo = QComboBox()
        self.voice_combo.addItem("None")
        self.voice_combo.addItem("Free Voice (Pyttsx3)")
        self.voice_combo.addItem("ElevenLabs: Adam")
        self.voice_combo.addItem("OpenAI")
        self.voice_combo.setCurrentIndex(0)
        layout.addWidget(self.voice_combo)

        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send_message)
        layout.addWidget(self.send_button)

        # Search bar for chatbots
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search for a chatbot...")
        layout.addWidget(self.search_bar)

        self.completer = QCompleter(get_chatbot_names(), self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.search_bar.setCompleter(self.completer)
        self.search_bar.editingFinished.connect(self.load_selected_chatbot)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Initialize conversation history
        self.conversation_history = []

        # Apply updated CSS for better visibility and contrast
        self.setStyleSheet("""
            QWidget {
                font-size: 14px;
                background-color: #ffffff;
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
            #chat_output {
                background-color: #ffffff;
                color: #333333;
            }
        """)
        print("ChatbotApp UI initialized.")

    def update_completer(self, text):
        names = [name for name in get_chatbot_names() if name.lower().startswith(text.lower())]
        self.completer = QCompleter(names, self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.search_bar.setCompleter(self.completer)


    def load_selected_chatbot(self):
        chatbot_name = self.search_bar.text()
        chatbot = get_chatbot_by_name(chatbot_name)
        if chatbot:
            _, name, system_prompt = chatbot
            self.prompt_input.setText(system_prompt)
            self.setWindowTitle(f"GPT-4 Chatbot - {name}")

    def send_message(self):
        system_prompt = self.prompt_input.text()
        user_message = self.user_input.text()
        selected_voice = self.voice_combo.currentText()

        if not system_prompt or not user_message:
            return

        # Add user message to conversation history
        self.conversation_history.append({"role": "user", "content": user_message})
        self.add_message("User", user_message, "#007bff")
        self.user_input.clear()

        # Run the GPT stream in a separate thread
        self.gpt_thread = GPTStreamThread(system_prompt, self.conversation_history)
        self.gpt_thread.update_output.connect(lambda x: self.update_chat("GPT", x))
        self.gpt_thread.final_response_signal.connect(lambda x: self.text_to_speech(x, selected_voice))
        self.gpt_thread.start()

    def add_message(self, sender, message, color):
        self.chat_output.append(f'<p style="margin-top:0; margin-bottom:5px;"><b style="color:{color};">{sender}:</b> {message}</p>')
        self.chat_output.verticalScrollBar().setValue(self.chat_output.verticalScrollBar().maximum())

    def update_chat(self, sender, message):
        # Update the chat window with the latest message
        self.chat_output.setText(message)
        if sender == "GPT":
            # Add GPT's response to conversation history
            self.conversation_history.append({"role": "assistant", "content": message})

    def text_to_speech(self, text, selected_voice):
        print(f"text_to_speech called with text: {text}, selected_voice: {selected_voice}")
        if selected_voice == "Free Voice (Pyttsx3)":
            text_to_speech_stream(text)
        elif selected_voice == "ElevenLabs: Adam":
            audio_stream = text_to_speech_stream(text, voice_id="pNInz6obpgDQGcFmaJgB")
            if audio_stream:
                play_audio_stream(audio_stream)
        elif selected_voice == "OpenAI":
            audio_stream = text_to_speech_stream(text, voice_id="OpenAI")
            if audio_stream:
                play_audio_stream(audio_stream)

    def open_persona_manager(self):
        dialog = PersonaManagerDialog()
        dialog.exec()

if __name__ == "__main__":
    print("Starting application...")
    app = QApplication(sys.argv)
    window = ChatbotApp()
    window.show()
    sys.exit(app.exec())