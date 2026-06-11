import os
import sys
import threading
import tempfile
import re
import winsound
import soundfile as sf
import json

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QLineEdit, QTextEdit, QComboBox, QPushButton
)
from PyQt5.QtCore import pyqtSignal

from litellm import completion, _turn_on_debug
from kokoro import KPipeline

# Import pydantic for structured outputs.
from pydantic import BaseModel, ValidationError
from typing import List

# Ensure required API keys are set on your machine.
if not os.getenv("OPENAI_API_KEY"):
    raise ValueError("OPENAI_API_KEY is not set!")
if not os.getenv("ANTHROPIC_API_KEY"):
    raise ValueError("ANTHROPIC_API_KEY is not set!")
if not os.getenv("GROQ_API_KEY"):
    raise ValueError("GROQ_API_KEY is not set!")
if not os.getenv("DEEPSEEK_API_KEY"):
    raise ValueError("DEEPSEEK_API_KEY is not set!")

# Enable LiteLLM debug logging and initialize the pipeline.
_turn_on_debug()
PIPELINE = KPipeline(lang_code='a')

# Predefined voice options.
VOICE_OPTIONS = [
    "af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica",
    "af_kore", "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky",
    "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam",
    "am_michael", "am_onyx", "am_puck", "am_santa",
    "bf_alice", "bf_emma", "bf_isabella", "bf_lily",
    "bm_daniel", "bm_fable", "bm_george", "bm_lewis"
]

# Separate the voices by gender.
MALE_VOICES = [v for v in VOICE_OPTIONS if v.startswith("am_") or v.startswith("bm_")]
FEMALE_VOICES = [v for v in VOICE_OPTIONS if v.startswith("af_") or v.startswith("bf_")]

# Mapping of model friendly names to litellm model strings.
MODEL_OPTIONS = {
    "OpenAI GPT-4o": "openai/gpt-4o",
    "Anthropic Claude-3 Opus": "claude-3-opus-20240229",
    "Anthropic Claude-3.5 Sonnet": "claude-3-5-sonnet-20240620",
    "Groq Llama-3.1 8B Instant": "groq/llama-3.1-8b-instant",
    "Groq Llama-3.1 70B Versatile": "groq/llama-3.1-70b-versatile",
    "Groq Llama3 8B 8192": "groq/llama3-8b-8192",
    "Groq Llama3 70B 8192": "groq/llama3-70b-8192",
    "Groq Llama2 70B 4096": "groq/llama2-70b-4096",
    "Groq Mixtral 8x7B 32768": "groq/mixtral-8x7b-32768",
    "Groq Gemma 7B IT": "groq/gemma-7b-it",
    "Deepseek Chat": "deepseek/deepseek-chat",
    "Deepseek Coder": "deepseek/deepseek-coder"
}

# A list of HTML hex colors for dynamic speaker coloring.
COLOR_OPTIONS = [
    "#FF0000", "#00AA00", "#0000FF", "#FF00FF", "#00AAAA", "#FFA500",
    "#800080", "#008000", "#000080", "#FFC0CB", "#FFD700", "#A52A2A"
]

# Define a Pydantic model for a speaker.
class Speaker(BaseModel):
    name: str
    gender: str

def parse_speakers_output(output: str) -> List[Speaker]:
    try:
        data = json.loads(output)
        speakers = [Speaker(**item) for item in data]
        return speakers
    except (json.JSONDecodeError, ValidationError) as e:
        print("Error parsing speakers output with Pydantic:", e, flush=True)
        return []

class MainWindow(QMainWindow):
    responseReceived = pyqtSignal(list)  # Emits list of (speaker, text) tuples.

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Multi-Participant Chat")
        self.resize(800, 750)

        # Conversation history and participants.
        self.chat_history = []  # List of dicts: {"speaker": ..., "role": ..., "content": ...}
        self.participants = {}  # Maps names to voice strings.
        self.participant_colors = {}  # Maps names to HTML hex colors.
        self.next_color_index = 0
        self.next_male_voice_index = 0
        self.next_female_voice_index = 0

        # Set up UI.
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)

        # System Prompt Section.
        system_group = QGroupBox("System Prompt")
        system_layout = QVBoxLayout()
        self.systemPromptTextEdit = QTextEdit()
        self.systemPromptTextEdit.setPlainText(
            "Simulate a conversation among the following participants: {participants}. "
            "Each turn should be prefixed with the speaker’s name in parentheses, e.g. (Alice)"
        )
        system_layout.addWidget(self.systemPromptTextEdit)
        system_group.setLayout(system_layout)
        main_layout.addWidget(system_group)

        # Model Selection Section.
        model_group = QGroupBox("Model Selection")
        model_layout = QHBoxLayout()
        model_layout.addWidget(QLabel("Select Model:"))
        self.modelComboBox = QComboBox()
        self.modelComboBox.addItems(list(MODEL_OPTIONS.keys()))
        model_layout.addWidget(self.modelComboBox)
        model_group.setLayout(model_layout)
        main_layout.addWidget(model_group)

        # Participant Setup (Manual).
        participant_group = QGroupBox("Participant Setup (Manual)")
        part_layout = QHBoxLayout()
        self.participantNameLineEdit = QLineEdit()
        self.participantNameLineEdit.setPlaceholderText("Participant Name")
        self.participantVoiceComboBox = QComboBox()
        self.participantVoiceComboBox.addItems(VOICE_OPTIONS)
        self.addParticipantButton = QPushButton("Add Participant")
        self.addParticipantButton.clicked.connect(self.addParticipant)
        part_layout.addWidget(QLabel("Name:"))
        part_layout.addWidget(self.participantNameLineEdit)
        part_layout.addWidget(QLabel("Voice:"))
        part_layout.addWidget(self.participantVoiceComboBox)
        part_layout.addWidget(self.addParticipantButton)
        participant_group.setLayout(part_layout)
        main_layout.addWidget(participant_group)

        # Participant Creator (Automatic).
        creator_group = QGroupBox("Participant Creator (Automatic)")
        creator_layout = QVBoxLayout()
        self.participantCreatorTextEdit = QTextEdit()
        self.participantCreatorTextEdit.setPlaceholderText("Paste a block of text here...")
        self.extractParticipantsButton = QPushButton("Extract Participants")
        self.extractParticipantsButton.clicked.connect(self.extractParticipants)
        creator_layout.addWidget(QLabel("Text Input for Extraction:"))
        creator_layout.addWidget(self.participantCreatorTextEdit)
        creator_layout.addWidget(self.extractParticipantsButton)
        creator_group.setLayout(creator_layout)
        main_layout.addWidget(creator_group)

        # Conversation Input Section.
        conv_group = QGroupBox("Conversation Input")
        conv_layout = QHBoxLayout()
        self.speakerComboBox = QComboBox()
        self.speakerComboBox.addItem("Default")
        self.messageLineEdit = QLineEdit()
        self.messageLineEdit.setPlaceholderText("Enter your message")
        self.submitButton = QPushButton("Submit")
        self.submitButton.clicked.connect(self.processPrompt)
        conv_layout.addWidget(QLabel("Speaker:"))
        conv_layout.addWidget(self.speakerComboBox)
        conv_layout.addWidget(QLabel("Message:"))
        conv_layout.addWidget(self.messageLineEdit)
        conv_layout.addWidget(self.submitButton)
        conv_group.setLayout(conv_layout)
        main_layout.addWidget(conv_group)

        # Chat Log Section.
        log_group = QGroupBox("Chat Log")
        log_layout = QVBoxLayout()
        self.chatLogTextEdit = QTextEdit()
        self.chatLogTextEdit.setReadOnly(True)
        log_layout.addWidget(self.chatLogTextEdit)
        log_group.setLayout(log_layout)
        main_layout.addWidget(log_group)

        self.responseReceived.connect(self.onResponseReceived)

    def addParticipant(self):
        name = self.participantNameLineEdit.text().strip()
        if name:
            normalized_name = name.title()
            voice = self.participantVoiceComboBox.currentText()
            if normalized_name not in self.participants:
                self.participants[normalized_name] = voice
                self.assign_color_to_participant(normalized_name)
                self.updateSpeakerComboBox()
            self.participantNameLineEdit.clear()

    def assign_color_to_participant(self, participant):
        if participant not in self.participant_colors:
            color = COLOR_OPTIONS[self.next_color_index % len(COLOR_OPTIONS)]
            self.participant_colors[participant] = color
            self.next_color_index += 1

    def updateSpeakerComboBox(self):
        self.speakerComboBox.clear()
        if self.participants:
            self.speakerComboBox.addItems(list(self.participants.keys()))
        else:
            self.speakerComboBox.addItem("Default")

    def extractParticipants(self):
        """
        Use an LLM with a constrained prompt to extract unique speaker names and genders
        from unstructured text (e.g., scripture or natural dialogue). The LLM is provided
        with an example to output only a valid JSON array. The raw output is parsed using
        Pydantic models.
        """
        text = self.participantCreatorTextEdit.toPlainText().strip()
        if not text:
            return

        def worker():
            extracted_raw = self.extractParticipantsFromText(text)
            print("Raw LLM Output:", extracted_raw, flush=True)
            speakers = parse_speakers_output(extracted_raw)
            print("Parsed Speakers (Pydantic):", speakers, flush=True)
            if speakers:
                for sp in speakers:
                    name = sp.name.strip().title()
                    gender = sp.gender.strip().lower()
                    if name and name not in self.participants:
                        if gender == "female":
                            voice = FEMALE_VOICES[self.next_female_voice_index % len(FEMALE_VOICES)]
                            self.next_female_voice_index += 1
                        else:
                            voice = MALE_VOICES[self.next_male_voice_index % len(MALE_VOICES)]
                            self.next_male_voice_index += 1
                        self.participants[name] = voice
                        self.assign_color_to_participant(name)
                self.responseReceived.emit([])

        threading.Thread(target=worker, daemon=True).start()

    def extractParticipantsFromText(self, text):
        """
        Use an LLM with a constrained prompt to output a JSON array of unique speaker objects.
        The input text may be unstructured. Each object must have exactly two keys: "name" and "gender".
        Only output the JSON array.
        
        Example:
          Input: "(Alice) said, 'Hello.' Then Bob replied, 'Hi.'"
          Output:
          [
            {"name": "Alice", "gender": "female"},
            {"name": "Bob", "gender": "male"}
          ]
        
        Now, given the following text, output only the JSON array:
        Text:
        {text}
        """
        prompt = (
            "Extract a JSON array of objects representing the unique voices (participants) in the following text. "
            "The input text may be unstructured and might not always enclose names in parentheses. "
            "For each participant, determine the most likely gender based on context. "
            "Each object must have exactly two keys: 'name' (the participant's name, properly capitalized) and "
            "'gender' (either 'male' or 'female'). Output only the JSON array and nothing else.\n\n"
            "For example, if the text is:\n"
            "\"(Alice) said, 'Hello.' Then Bob replied, 'Hi.'\"\n\n"
            "Then the output should be exactly:\n"
            "[\n  {\"name\": \"Alice\", \"gender\": \"female\"},\n  {\"name\": \"Bob\", \"gender\": \"male\"}\n]\n\n"
            "Now, given the following text, output only the JSON array:\n"
            f"Text:\n{text}"
        )
        try:
            response = completion(
                model="openai/gpt-4o",
                messages=[{"role": "system", "content": prompt}],
                temperature=0.0,
                max_tokens=250
            )
            output = response["choices"][0]["message"]["content"]
            return output
        except Exception as e:
            print("Error extracting participants with LLM:", e, flush=True)
            return ""

    def getGPTResponse(self):
        system_prompt = self.systemPromptTextEdit.toPlainText()
        participants_str = ", ".join(self.participants.keys())
        system_prompt = system_prompt.replace("{participants}", participants_str)
        prompt = system_prompt + "\n\nConversation:\n"
        for turn in self.chat_history:
            prompt += f"({turn['speaker']}) {turn['content']}\n"
        try:
            model_friendly = self.modelComboBox.currentText()
            model = MODEL_OPTIONS.get(model_friendly, "openai/gpt-4o")
            response = completion(
                model=model,
                messages=[{"role": "system", "content": prompt}],
                temperature=0.7,
                max_tokens=2048
            )
            return response["choices"][0]["message"]["content"]
        except Exception as e:
            return f"Error calling {model_friendly}: {str(e)}"

    def parseSpeakers(self, text):
        segments = []
        pattern = r'\((.*?)\)\s*(.*?)((?=\(.*?\))|$)'
        matches = re.findall(pattern, text, re.DOTALL)
        if matches:
            for speaker, speech, _ in matches:
                normalized_speaker = speaker.strip().title()
                segments.append((normalized_speaker, speech.strip()))
        else:
            default_speaker = next(iter(self.participants.keys()), "Default")
            segments.append((default_speaker, text))
        return segments

    def playAudio(self, segments):
        for speaker, text in segments:
            voice = self.participants.get(speaker, "af_heart")
            generator = PIPELINE(text, voice=voice)
            audio = next(generator)[2]
            fd, filename = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            sf.write(filename, audio, 24000)
            winsound.PlaySound(filename, winsound.SND_FILENAME)
            os.remove(filename)

    def processPrompt(self):
        speaker = self.speakerComboBox.currentText().strip().title()
        user_text = self.messageLineEdit.text().strip()
        if not user_text:
            return
        self.appendChatMessage(speaker, user_text)
        self.chat_history.append({"speaker": speaker, "role": "user", "content": user_text})
        self.messageLineEdit.clear()

        def worker():
            ai_response = self.getGPTResponse()
            parsed_segments = self.parseSpeakers(ai_response)
            self.responseReceived.emit(parsed_segments)
        threading.Thread(target=worker, daemon=True).start()

    def appendChatMessage(self, speaker, content):
        color = self.participant_colors.get(speaker, "#000000")
        formatted = f'<span style="color:{color}; font-weight:bold;">{speaker}:</span> {content}'
        self.chatLogTextEdit.append(formatted)

    def onResponseReceived(self, segments):
        if not segments:
            self.updateSpeakerComboBox()
            return
        for spk, content in segments:
            self.chat_history.append({"speaker": spk, "role": "assistant", "content": content})
            self.appendChatMessage(spk, content)
        threading.Thread(target=self.playAudio, args=(segments,), daemon=True).start()

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
