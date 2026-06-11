import os
import sys
import sqlite3
import openai
import pyttsx3
from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QWidget, QLineEdit,
                             QTextEdit, QPushButton, QLabel, QComboBox, QDialog,
                             QHBoxLayout, QTableWidget, QCompleter, QTableWidgetItem, QInputDialog, QHeaderView,
                             QListWidget)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from io import BytesIO
from pydub import AudioSegment
from pydub.playback import play
from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs
from typing import IO
from PyQt6.QtGui import QTextCursor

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
    cursor.execute('''CREATE TABLE IF NOT EXISTS flows (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS flow_steps (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        flow_id INTEGER NOT NULL,
                        step_order INTEGER NOT NULL,
                        persona_id INTEGER NOT NULL,
                        FOREIGN KEY (flow_id) REFERENCES flows(id),
                        FOREIGN KEY (persona_id) REFERENCES personas(id)
                    )''')
    conn.commit()
    conn.close()

def get_chatbot_and_flow_names():
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Get all chatbot names
    cursor.execute("SELECT 'chatbot', id, name FROM personas ORDER BY name ASC")
    chatbot_names = cursor.fetchall()
    
    # Get all flow names
    cursor.execute("SELECT 'flow', id, name FROM flows ORDER BY name ASC")
    flow_names = cursor.fetchall()
    
    conn.close()
    
    return chatbot_names + flow_names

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

def save_flow(name, steps):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO flows (name) VALUES (?)", (name,))
    flow_id = cursor.lastrowid
    for i, persona_id in enumerate(steps):
        cursor.execute("INSERT INTO flow_steps (flow_id, step_order, persona_id) VALUES (?, ?, ?)", (flow_id, i, persona_id))
    conn.commit()
    conn.close()

def update_flow(flow_id, name, steps):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("UPDATE flows SET name = ? WHERE id = ?", (name, flow_id))
    cursor.execute("DELETE FROM flow_steps WHERE flow_id = ?", (flow_id,))
    for i, persona_id in enumerate(steps):
        cursor.execute("INSERT INTO flow_steps (flow_id, step_order, persona_id) VALUES (?, ?, ?)", (flow_id, i, persona_id))
    conn.commit()
    conn.close()

def delete_flow(flow_id):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM flow_steps WHERE flow_id = ?", (flow_id,))
    cursor.execute("DELETE FROM flows WHERE id = ?", (flow_id,))
    conn.commit()
    conn.close()

def get_flows():
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM flows")
    flows = cursor.fetchall()
    conn.close()
    return flows

def get_flow_steps(flow_id):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT step_order, persona_id FROM flow_steps WHERE flow_id = ? ORDER BY step_order ASC", (flow_id,))
    steps = cursor.fetchall()
    conn.close()
    return steps

def get_chatbot_by_name(name):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, system_prompt FROM personas WHERE name = ?", (name,))
    chatbot = cursor.fetchone()
    conn.close()
    return chatbot

def get_chatbot_by_id(persona_id):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, system_prompt FROM personas WHERE id = ?", (persona_id,))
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
    response_completed = pyqtSignal(str)  # Signal when response is fully received

    def __init__(self, prompt, conversation_history):
        super().__init__()
        self.prompt = prompt
        self.conversation_history = conversation_history

    def run(self):
        # Print the prompt and conversation history for debugging
        print(f"GPTStreamThread starting with system prompt: {self.prompt}")
        print("Conversation history being sent to the API:")
        for message in self.conversation_history:
            print(f"{message['role']}: {message['content']}")

        full_response = ""

        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": self.prompt},
                *self.conversation_history  # Send entire conversation history
            ],
            stream=True
        )

        # Accumulate the response without updating the UI until complete
        for chunk in response:
            if chunk.choices[0].delta.content is not None:
                full_response += chunk.choices[0].delta.content

        # Emit the full response at once
        self.response_completed.emit(full_response)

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

class FlowDesignerDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Flow Designer")
        self.setGeometry(350, 350, 600, 400)

        layout = QVBoxLayout()
        
        self.flow_list = QListWidget()
        self.flow_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.flow_list.itemClicked.connect(self.load_flow)
        flows = get_flows()
        for flow in flows:
            self.flow_list.addItem(f"{flow[1]} (ID: {flow[0]})")
        layout.addWidget(self.flow_list)
        
        self.flow_name_input = QLineEdit()
        self.flow_name_input.setPlaceholderText("Enter flow name...")
        layout.addWidget(self.flow_name_input)

        self.persona_list = QListWidget()
        self.persona_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        personas = get_personas()
        for persona in personas:
            self.persona_list.addItem(persona[1])  # Add persona names to the list
        layout.addWidget(self.persona_list)
        
        button_layout = QHBoxLayout()
        
        self.save_button = QPushButton("Save Flow")
        self.save_button.clicked.connect(self.save_flow)
        button_layout.addWidget(self.save_button)
        
        self.delete_button = QPushButton("Delete Flow")
        self.delete_button.clicked.connect(self.delete_flow)
        button_layout.addWidget(self.delete_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)

    def load_flow(self, item):
        # Load the selected flow for editing
        flow_id = int(item.text().split("(ID: ")[1].replace(")", ""))
        flow_steps = get_flow_steps(flow_id)
        flow_name = item.text().split(" (ID")[0]
        
        self.flow_name_input.setText(flow_name)
        
        for i in range(self.persona_list.count()):
            self.persona_list.item(i).setSelected(False)
        
        for _, persona_id in flow_steps:
            for i in range(self.persona_list.count()):
                if get_chatbot_by_id(persona_id)[1] == self.persona_list.item(i).text():
                    self.persona_list.item(i).setSelected(True)

        self.current_flow_id = flow_id

    def save_flow(self):
        flow_name = self.flow_name_input.text()
        selected_personas = self.persona_list.selectedItems()
        if flow_name and selected_personas:
            persona_ids = [get_chatbot_by_name(item.text())[0] for item in selected_personas]
            if hasattr(self, 'current_flow_id'):
                update_flow(self.current_flow_id, flow_name, persona_ids)
            else:
                save_flow(flow_name, persona_ids)
            self.close()

    def delete_flow(self):
        if hasattr(self, 'current_flow_id'):
            delete_flow(self.current_flow_id)
            self.close()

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

        # Flow Designer Button
        self.flow_designer_button = QPushButton("Flow Designer")
        self.flow_designer_button.clicked.connect(self.open_flow_designer)
        layout.addWidget(self.flow_designer_button)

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

        # Search bar for chatbots and flows
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search for a chatbot or flow...")
        layout.addWidget(self.search_bar)

        self.completer = QCompleter([item[2] for item in get_chatbot_and_flow_names()], self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.search_bar.setCompleter(self.completer)
        self.search_bar.editingFinished.connect(self.load_selected_chatbot)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Initialize conversation history
        self.conversation_history = []

        # Initialize flow information
        self.active_flow = None
        self.current_step = 0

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

    def update_chat(self, sender, message):
        # Append the message to the chat output with the sender's name in the specified color
        self.chat_output.append(f"<p><b>{sender}:</b> {message}</p>")
        self.chat_output.verticalScrollBar().setValue(self.chat_output.verticalScrollBar().maximum())


    def update_completer(self, text):
        names = [name for item_type, item_id, name in get_chatbot_and_flow_names() if name.lower().startswith(text.lower())]
        self.completer = QCompleter(names, self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.search_bar.setCompleter(self.completer)

    def load_selected_chatbot(self):
        selection = self.search_bar.text()
        chatbot_or_flow = None

        # Find the selected chatbot or flow
        for item_type, item_id, item_name in get_chatbot_and_flow_names():
            if item_name == selection:
                chatbot_or_flow = (item_type, item_id)
                break

        if chatbot_or_flow:
            item_type, item_id = chatbot_or_flow
            if item_type == 'chatbot':
                chatbot = get_chatbot_by_id(item_id)
                self.prompt_input.setText(chatbot[2])  # Load system prompt
                self.active_flow = None  # No flow active
            elif item_type == 'flow':
                self.active_flow = [{'persona_id': persona_id} for _, persona_id in get_flow_steps(item_id)]
                self.current_step = 0
                self.conversation_history = []  # Reset conversation history
                self.prompt_input.setText(f"Flow: {selection}")  # Indicate that a flow is selected

    def send_message(self):
        user_message = self.user_input.text()
        selected_voice = self.voice_combo.currentText()

        if not user_message:
            return

        # Print the user input
        print(f"User input: {user_message}")

        # Add user message to conversation history
        self.conversation_history.append({"role": "user", "content": user_message})
        self.add_message("User", user_message, "#007bff")
        self.user_input.clear()

        if self.active_flow:
            # Start the flow with the user's input and go through each step
            self.execute_next_flow_step(user_input=user_message)
        else:
            # Normal single chatbot operation
            system_prompt = self.prompt_input.text()

            # Print the system prompt and user input
            print(f"System prompt: {system_prompt}")

            # Combine the system prompt and the user's input, then pass it to the chatbot
            conversation = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]

            # Run the GPT stream in a separate thread
            self.gpt_thread = GPTStreamThread(system_prompt, conversation)
            self.gpt_thread.response_completed.connect(lambda x: self.update_chat("GPT", x))
            self.gpt_thread.start()

    def execute_next_flow_step(self, user_input=None):
        if self.current_step < len(self.active_flow):
            step = self.active_flow[self.current_step]
            persona = get_chatbot_by_id(step['persona_id'])
            system_prompt = persona[2]

            # If it's the first step, use the user's input, otherwise use the previous chatbot's response
            if user_input is None:
                user_input = self.conversation_history[-1]['content'] if self.conversation_history else ""

            # Print the system prompt and user input
            print(f"Executing step {self.current_step + 1} in flow with system prompt: {system_prompt}")
            print(f"User input for this step: {user_input}")

            # Combine the system prompt and the user's input, then pass it to the chatbot
            conversation = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ]

            # Run the GPT stream in a separate thread
            self.gpt_thread = GPTStreamThread(system_prompt, conversation)
            self.gpt_thread.response_completed.connect(lambda x: self.flow_step_completed(x))  # Handle full response
            self.gpt_thread.start()
        else:
            # Flow completed
            self.add_message("System", "Flow completed.", "#28a745")
            self.active_flow = None
            self.current_step = 0

    def flow_step_completed(self, response):
        # Get the name of the current chatbot
        step = self.active_flow[self.current_step]
        persona = get_chatbot_by_id(step['persona_id'])
        chatbot_name = persona[1]  # Get the name from the persona

        # Append the assistant's response to the conversation history
        self.conversation_history.append({"role": "assistant", "content": response})
        
        # Display the assistant's response in the chat output with the chatbot's name
        self.add_message(chatbot_name, response, "#28a745")
        
        # Increment to the next step in the flow
        self.current_step += 1
        
        # If more steps remain, prepare for the next step
        if self.current_step < len(self.active_flow):
            self.execute_next_flow_step()
        else:
            self.add_message("System", "Flow completed.", "#28a745")


    def add_message(self, sender, message, color):
        # Append the new message to the chat output with the sender's name in the specified color
        self.chat_output.append(f'<p style="margin-top:0; margin-bottom:5px;"><b style="color:{color};">{sender}:</b> {message}</p>')
        self.chat_output.verticalScrollBar().setValue(self.chat_output.verticalScrollBar().maximum())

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

    def open_flow_designer(self):
        dialog = FlowDesignerDialog()
        dialog.exec()

if __name__ == "__main__":
    print("Starting application...")
    init_db()
    app = QApplication(sys.argv)
    window = ChatbotApp()
    window.show()
    sys.exit(app.exec())
