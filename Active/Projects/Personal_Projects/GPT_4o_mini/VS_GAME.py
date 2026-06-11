import sys
import os
import openai
import pyttsx3
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QLabel, 
    QComboBox, QTextEdit, QFrame
)
from PyQt6.QtGui import QPalette, QBrush, QPixmap, QColor
from PyQt6.QtCore import Qt, QSize
from io import BytesIO
from elevenlabs import VoiceSettings
from elevenlabs.client import ElevenLabs
from typing import IO
from pydub import AudioSegment
from pydub.playback import play

# Load the API keys from environment variables
openai.api_key = os.getenv("OPENAI_API_KEY")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")

# Initialize ElevenLabs client
elevenlabs_client = ElevenLabs(api_key=ELEVENLABS_API_KEY)

# Initialize pyttsx3 engine for free TTS
engine = pyttsx3.init()

def text_to_speech_stream(text: str, voice_id: str = "pNInz6obpgDQGcFmaJgB", use_free_tts=False) -> IO[bytes]:
    if use_free_tts:
        engine.say(text)
        engine.runAndWait()
        return None
    else:
        try:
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
            return audio_stream
        except Exception as e:
            print(f"Error in text_to_speech_stream: {str(e)}")
            return None

def play_audio_stream(audio_stream: IO[bytes]):
    if audio_stream:
        try:
            with open("temp_audio.mp3", "wb") as f:
                f.write(audio_stream.read())
            audio = AudioSegment.from_file("temp_audio.mp3", format="mp3")
            play(audio)
        except Exception as e:
            print(f"Error in play_audio_stream: {str(e)}")

class BattleGame(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.conversation_history = []

    def init_ui(self):
        self.setWindowTitle("Battle to the Death Game")

        # Set background image
        background_image = "C:/Users/Garrett/Desktop/Images/Heroes_1.webp"
        self.background_label = QLabel(self)
        self.background_label.setPixmap(QPixmap(background_image))
        self.background_label.setScaledContents(True)
        self.background_label.resize(self.size())

        self.setStyleSheet("""
            QWidget {
                font-size: 14px;
                color: white;
            }
            QComboBox {
                background-color: rgba(240, 240, 240, 0.8);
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
                background-color: rgba(240, 240, 240, 0.8);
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
                color: white;
            }
        """)

        main_layout = QHBoxLayout()

        # Left Section Layout (existing UI elements)
        left_layout = QVBoxLayout()

        # Characters and Location
        character1_layout = QVBoxLayout()
        character1_label = QLabel("Character 1:")
        self.character1_input = QLineEdit(self)
        self.character1_input.setPlaceholderText("Enter first character name")
        character1_layout.addWidget(character1_label)
        character1_layout.addWidget(self.character1_input)
        
        character2_layout = QVBoxLayout()
        character2_label = QLabel("Character 2:")
        self.character2_input = QLineEdit(self)
        self.character2_input.setPlaceholderText("Enter second character name")
        character2_layout.addWidget(character2_label)
        character2_layout.addWidget(self.character2_input)

        characters_layout = QHBoxLayout()
        characters_layout.addLayout(character1_layout)
        characters_layout.addLayout(character2_layout)
        left_layout.addLayout(characters_layout)

        location_layout = QVBoxLayout()
        location_label = QLabel("Battle Location:")
        self.location_input = QLineEdit(self)
        self.location_input.setPlaceholderText("Enter battle location")
        location_layout.addWidget(location_label)
        location_layout.addWidget(self.location_input)
        left_layout.addLayout(location_layout)

        # Fight Rules
        rules_layout = QVBoxLayout()
        rules_label = QLabel("Fight Rules:")
        self.rules_dropdown = QComboBox(self)
        self.rules_dropdown.addItems([
            "None",
            "No Magic: No magic allowed",
            "Bare Fists Only",
            "Melee Weapons Only",
            "Long-Range Weapons Only",
            "Archery Duel",
            "Blades of Fury",
            "Blunt Force",
            "Poisoned Weapons",
            "Energy Weapons Only",
            "Superpowers Unleashed",
            "Power Suppression",
            "Restricted Superpowers",
            "Anything Goes",
            "Fight to Incapacitation",
            "Fight to the Death",
            "First Blood",
            "Surrender or Perish",
            "Hazardous Battlefield",
            "No Environmental Interaction",
            "No Healing",
            "Limited Healing",
            "Endurance Test",
            "Armored Combat",
            "Armorless Duel",
            "One-Handed Combat",
            "Blind Battle",
            "Beastmaster",
            "Vehicle Warfare",
            "Dueling Pistols",
            "Ancient Weapons",
            "Underwater Brawl",
            "Aerial Combat",
            "Illusionary Warfare",
            "No Deception",
            "Time Stands Still",
            "Temporal Chaos",
            "Silent Duel",
            "Verbal Assaults",
            "Limited Ammunition",
            "Infinite Arsenal"
        ])
        self.rules_dropdown.setCurrentIndex(0)  # Set "None" as the default option
        rules_layout.addWidget(rules_label)
        rules_layout.addWidget(self.rules_dropdown)
        left_layout.addLayout(rules_layout)

        # Victory Conditions
        victory_layout = QVBoxLayout()
        victory_label = QLabel("Victory Condition:")
        self.victory_dropdown = QComboBox(self)
        self.victory_dropdown.addItems([
            "Fight to the Death",  # Default
            "Knockout",
            "Submission",
            "Incapacitation",
            "First to Draw Blood",
            "Surrender",
            "Points-Based Victory"
        ])
        self.victory_dropdown.setCurrentIndex(0)  # Set "Fight to the Death" as the default option
        victory_layout.addWidget(victory_label)
        victory_layout.addWidget(self.victory_dropdown)
        left_layout.addLayout(victory_layout)

        # TTS Engine Selection
        tts_label = QLabel("Select TTS Engine:")
        self.tts_dropdown = QComboBox(self)
        self.tts_dropdown.addItems(["None", "ElevenLabs", "Free TTS (pyttsx3)"])
        self.tts_dropdown.setCurrentIndex(0)  # Set "None" as the default option
        left_layout.addWidget(tts_label)
        left_layout.addWidget(self.tts_dropdown)

        # Add the left layout to the main layout
        main_layout.addLayout(left_layout)

        # Right Section Layout (Combatant Profiles)
        right_layout = QVBoxLayout()

        profile1_layout = QVBoxLayout()
        profile1_label = QLabel("Character 1 Profile:")
        self.profile1_display = QTextEdit(self)
        self.profile1_display.setReadOnly(True)
        self.profile1_display.setStyleSheet("""
            QTextEdit {
                background-color: rgba(0, 0, 0, 0.7);
                color: #ffcc00;
                font-family: Courier;
                font-size: 12px;
                border: 1px solid #ccc;
                border-radius: 4px;
            }
        """)
        profile1_layout.addWidget(profile1_label)
        profile1_layout.addWidget(self.profile1_display)
        right_layout.addLayout(profile1_layout)

        profile2_layout = QVBoxLayout()
        profile2_label = QLabel("Character 2 Profile:")
        self.profile2_display = QTextEdit(self)
        self.profile2_display.setReadOnly(True)
        self.profile2_display.setStyleSheet("""
            QTextEdit {
                background-color: rgba(0, 0, 0, 0.7);
                color: #ffcc00;
                font-family: Courier;
                font-size: 12px;
                border: 1px solid #ccc;
                border-radius: 4px;
            }
        """)
        profile2_layout.addWidget(profile2_label)
        profile2_layout.addWidget(self.profile2_display)
        right_layout.addLayout(profile2_layout)

        # Add the right layout to the main layout
        main_layout.addLayout(right_layout)

        # Output Display (Bottom)
        output_layout = QVBoxLayout()
        self.output_display = QTextEdit(self)
        self.output_display.setReadOnly(True)
        self.output_display.setStyleSheet("""
            QTextEdit {
                background-color: rgba(0, 0, 0, 0.9);
                color: #00ff00;
                font-family: Courier;
                font-size: 14px;
                border: 1px solid #ccc;
                border-radius: 4px;
            }
        """)
        output_layout.addWidget(self.output_display)
        main_layout.addLayout(output_layout)

        # Start Battle Button
        self.start_button = QPushButton("Start Battle", self)
        self.start_button.clicked.connect(self.start_battle)
        main_layout.addWidget(self.start_button)

        # Set the main layout
        self.setLayout(main_layout)

    def resizeEvent(self, event):
        self.background_label.resize(self.size())
        super().resizeEvent(event)

    def start_battle(self):
        character1 = self.character1_input.text()
        character2 = self.character2_input.text()
        location = self.location_input.text()
        rules = self.rules_dropdown.currentText()
        victory_condition = self.victory_dropdown.currentText()

        self.output_display.clear()
        self.conversation_history.clear()

        # Retrieve and display profiles
        profile1_text = self.retrieve_profile(character1)
        self.profile1_display.setPlainText(profile1_text)

        profile2_text = self.retrieve_profile(character2)
        self.profile2_display.setPlainText(profile2_text)

        # Generate battle intro
        intro_text = (
            f"Ladies and gentlemen, prepare for a clash of titans! "
            f"Today, {character1} faces {character2} at {location}. "
            f"The rules are set: '{rules}', and the victory condition is '{victory_condition}'. "
            f"Let the battle begin!"
        )
        self.update_output_display(intro_text)
        self.play_text(intro_text)

        # Fighter introductions
        fighter_intro = (
            f"Meet our combatants:\n\n"
            f"{character1}, a warrior with unmatched skill, stands ready in {location}, "
            f"the battle conditions are '{rules}'.\n\n"
            f"Opposing them is {character2}, rested and ready to battle. "
            f"Their strengths and weaknesses will be tested to the fullest."
        )
        self.update_output_display(fighter_intro)
        self.play_text(fighter_intro)

        # Battle Rounds
        for round_num in range(1, 3):
            round_text = (
                f"Round {round_num} begins! "
                f"{character1} and {character2} know that they must battle under the condition of '{rules}', "
                f"this will take place at {location}. "
                f"Victory is determined by '{victory_condition}', and only one will prevail."
            )
            self.update_output_display(round_text)
            self.play_text(round_text)

            round_prompt = (
                f"This whole response must be only 1 paragraph Personify a charismatic and witty sports announcer, with the charm of a late-night talk show host and the energy of a ringside commentator. "
                f"Welcome to Round {round_num}! In the heart of {location}, {character1} and {character2} are about to throw down in an epic showdown. "
                f"With the rule of '{rules}' looming over them like a referee on a caffeine high, {character1} gears up to show {character2} who’s boss. "
                f"But here’s the kicker: this battle isn’t just about brawn—oh no, the real question is whether {character2} can keep up or if they’ll crumble under the pressure. "
                f"Stay tuned, folks! Is {character2} going to survive the chaos, or is the universe tipping the scales in {character1}'s favor? Let the drama unfold!"
            
            )
            final_text = self.run_gpt(round_prompt)
            self.update_output_display(final_text)
            self.play_text(final_text)

        # Conclusion
        conclusion_prompt = (
            f"After two intense rounds, the moment of truth has arrived. "
            f"With the rule of '{rules}' and the victory condition of '{victory_condition}' in mind, "
            f"who stands as the ultimate victor: {character1} or {character2}? "
            f"Summarize the battle and declare the winner.  This whole response must be only 1 paragraph"
        )
        final_text = self.run_gpt(conclusion_prompt)
        self.update_output_display(final_text)
        self.play_text(final_text)

    def retrieve_profile(self, character_name):
        profile_prompt = (
            f"Provide a detailed profile for {character_name}, including their name, skills, powers (if applicable), "
            f"biggest feats, and a brief backstory summary. The profile should be concise but informative, highlighting "
            f"the most important aspects of the character relevant to a battle context."
        )
        try:
            response = openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": profile_prompt}]
            )
            profile_text = response.choices[0].message.content
            return profile_text
        except Exception as e:
            print(f"Error during GPT API call for profile: {e}")
            return f"An error occurred while retrieving the profile for {character_name}."

    def run_gpt(self, prompt):
        try:
            response = openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "system", "content": prompt}]
            )
            final_text = response.choices[0].message.content
            return final_text
        except Exception as e:
            print(f"Error during GPT API call: {e}")
            return "An error occurred while generating the battle."

    def play_text(self, full_text):
        use_free_tts = self.tts_dropdown.currentText() == "Free TTS (pyttsx3)"
        if self.tts_dropdown.currentText() != "None":
            audio_stream = text_to_speech_stream(full_text, use_free_tts=use_free_tts)
            if audio_stream:
                play_audio_stream(audio_stream)

    def update_output_display(self, text):
        self.output_display.append(text)
        self.output_display.verticalScrollBar().setValue(self.output_display.verticalScrollBar().maximum())

if __name__ == '__main__':
    app = QApplication(sys.argv)
    game = BattleGame()
    game.show()
    sys.exit(app.exec())
