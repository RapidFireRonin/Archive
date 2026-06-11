import os
import sys

# ================= CRITICAL WINDOWS FIXES =================
# Forces Windows to ignore Intel MKL/OpenMP DLL conflicts
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
# ==========================================================

import tempfile
import time
import soundfile as sf
import numpy as np

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTextEdit, QComboBox, QPushButton, 
                             QLabel, QProgressBar, QMessageBox, QSplitter)
from PyQt6.QtCore import QThread, pyqtSignal, Qt, QUrl
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtGui import QTextCursor

# Try importing AI libraries
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None
    print("WARNING: OpenAI library not found. pip install openai")

try:
    import anthropic
except ImportError:
    anthropic = None
    print("WARNING: Anthropic library not found. pip install anthropic")

try:
    import google.generativeai as genai
except ImportError:
    genai = None
    print("WARNING: Google Generative AI library not found. pip install google-generativeai")

# --- WINDOWS SETUP: Configure eSpeak Path ---
if os.name == 'nt':
    espeak_paths = [
        r"C:\Program Files\eSpeak NG",
        r"C:\Program Files (x86)\eSpeak NG"
    ]
    for path in espeak_paths:
        if os.path.exists(path):
            os.environ['PATH'] += ';' + path
            os.environ['PHONEMIZER_ESPEAK_PATH'] = path
            break

try:
    from kokoro import KPipeline
except ImportError:
    print("CRITICAL ERROR: 'kokoro' not found. Run: pip install kokoro soundfile numpy torch")
    sys.exit(1)

# ================= DATA: MODELS & VOICES =================
MODELS = {
    "OpenAI: GPT-4o Mini": ("openai", "gpt-4o-mini"),
    "OpenAI: GPT-4o": ("openai", "gpt-4o"),
    "Anthropic: Claude 3.5 Sonnet": ("anthropic", "claude-sonnet-4-6"),
    "Anthropic: Claude 3.5 Haiku": ("anthropic", "claude-haiku-4-5-20251001"),
    "Gemini: 1.5 Pro": ("gemini", "gemini-1.5-pro"),
    "Gemini: 1.5 Flash": ("gemini", "gemini-1.5-flash"),
}

VOICES = {
    # --- US English ---
    "🇺🇸 US Female: Heart (A, ❤️)": ("af_heart", "a"),
    "🇺🇸 US Female: Bella (A-, 🔥)": ("af_bella", "a"),
    "🇺🇸 US Female: Nicole (B-, 🎧)": ("af_nicole", "a"),
    "🇺🇸 US Male: Michael (C+)": ("am_michael", "a"),
    "🇺🇸 US Male: Fenrir (C+)": ("am_fenrir", "a"),
    "🇺🇸 US Male: Puck (C+)": ("am_puck", "a"),
    "🇬🇧 UK Female: Emma (B-)": ("bf_emma", "b"),
    "🇬🇧 UK Male: George (C)": ("bm_george", "b"),
    "��🇵 Japanese Female: Alpha (C+)": ("jf_alpha", "j"),
    "��🇳 Chinese Female: Xiaobei (D)": ("zf_xiaobei", "z"),
}

# ================= THREAD 1: AI MULTI-PROVIDER =================
class AIWorker(QThread):
    finished = pyqtSignal(str) # Emits AI response text
    error = pyqtSignal(str)

    def __init__(self, provider, model, api_key, user_text, system_prompt="You are a helpful assistant."):
        super().__init__()
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self.user_text = user_text
        self.system_prompt = system_prompt

    def run(self):
        try:
            if self.provider == "openai":
                if OpenAI is None:
                    raise ImportError("OpenAI library not found. Run: pip install openai")
                client = OpenAI(api_key=self.api_key)
                completion = client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": self.user_text}
                    ]
                )
                response_text = completion.choices[0].message.content
            
            elif self.provider == "anthropic":
                if anthropic is None:
                    raise ImportError("Anthropic library not found. Run: pip install anthropic")
                client = anthropic.Anthropic(api_key=self.api_key)
                message = client.messages.create(
                    model=self.model,
                    max_tokens=2048,
                    system=self.system_prompt,
                    messages=[
                        {"role": "user", "content": self.user_text}
                    ]
                )
                # Claude returns a list of content blocks
                response_text = "".join([block.text for block in message.content if hasattr(block, 'text')])

            elif self.provider == "gemini":
                if genai is None:
                    raise ImportError("Google Generative AI library not found. Run: pip install google-generativeai")
                genai.configure(api_key=self.api_key)
                model = genai.GenerativeModel(self.model)
                response = model.generate_content(
                    f"System Instruction: {self.system_prompt}\n\nUser: {self.user_text}"
                )
                response_text = response.text

            else:
                raise ValueError(f"Unknown provider: {self.provider}")

            self.finished.emit(response_text)
        except Exception as e:
            self.error.emit(f"{self.provider.capitalize()} Error: {str(e)}")

# ================= THREAD 2: KOKORO TTS =================
class TTSWorker(QThread):
    finished = pyqtSignal(str) # Emits path to wav file
    error = pyqtSignal(str)
    
    def __init__(self, text, voice_id, lang_code):
        super().__init__()
        self.text = text
        self.voice_id = voice_id
        self.lang_code = lang_code
        self.pipeline = None

    def run(self):
        try:
            # Init pipeline inside the thread to avoid UI freeze
            pipeline = KPipeline(lang_code=self.lang_code) 
            
            generator = pipeline(
                self.text, 
                voice=self.voice_id, 
                speed=1, 
                split_pattern=r'\n+'
            )

            all_audio = []
            for _, _, audio in generator:
                all_audio.append(audio)

            if not all_audio:
                self.error.emit("No audio generated.")
                return

            # Padding
            silence = np.zeros(int(24000 * 0.5))
            all_audio.append(silence)
            full_audio = np.concatenate(all_audio)
            
            # Save unique file
            temp_dir = tempfile.gettempdir()
            filename = f"kokoro_chat_{int(time.time())}.wav"
            output_path = os.path.join(temp_dir, filename)
            
            sf.write(output_path, full_audio, 24000)
            self.finished.emit(output_path)

        except Exception as e:
            self.error.emit(f"TTS Error: {str(e)}")

# ================= MAIN GUI =================
class ChatBotApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kokoro AI - Multimedia Chat")
        self.resize(900, 700)
        
        self.ai_worker = None
        self.tts_worker = None
        
        # Load API Keys
        self.api_keys = {
            "openai": os.getenv("OPENAI_API_KEY"),
            "anthropic": os.getenv("ANTHROPIC_API_KEY"),
            "gemini": os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        }
        
        self.init_ui()
        self.init_audio()
        self.apply_styles()

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0f172a;
            }
            QWidget {
                color: #e2e8f0;
                font-family: 'Segoe UI', system-ui, sans-serif;
            }
            QTextEdit#chat_display {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 12px;
                padding: 15px;
                font-size: 14px;
                selection-background-color: #3b82f6;
            }
            QTextEdit#user_input {
                background-color: #1e293b;
                border: 2px solid #334155;
                border-radius: 10px;
                padding: 10px;
                font-size: 14px;
            }
            QTextEdit#user_input:focus {
                border-color: #3b82f6;
            }
            QPushButton#send_btn {
                background-color: #3b82f6;
                color: white;
                border-radius: 10px;
                font-weight: bold;
                padding: 10px 20px;
            }
            QPushButton#send_btn:hover {
                background-color: #2563eb;
            }
            QPushButton#send_btn:disabled {
                background-color: #1e293b;
                color: #64748b;
            }
            QPushButton#stop_btn {
                background-color: #ef4444;
                color: white;
                border-radius: 10px;
                font-weight: bold;
            }
            QPushButton#stop_btn:hover {
                background-color: #dc2626;
            }
            QComboBox {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 5px 10px;
                min-width: 150px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QLabel {
                font-weight: 600;
                color: #94a3b8;
            }
            QProgressBar {
                border: none;
                background-color: #1e293b;
                height: 4px;
                text-align: center;
                border-radius: 2px;
            }
            QProgressBar::chunk {
                background-color: #3b82f6;
                border-radius: 2px;
            }
        """)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # 1. Header with Model & Voice selection
        top_bar = QHBoxLayout()
        
        # Model Selection
        model_vbox = QVBoxLayout()
        model_vbox.addWidget(QLabel("LLM MODEL"))
        self.model_combo = QComboBox()
        self.model_combo.addItems(MODELS.keys())
        model_vbox.addWidget(self.model_combo)
        top_bar.addLayout(model_vbox)

        # Voice Selection
        voice_vbox = QVBoxLayout()
        voice_vbox.addWidget(QLabel("VOICE (KOKORO)"))
        self.voice_combo = QComboBox()
        self.voice_combo.addItems(VOICES.keys())
        voice_vbox.addWidget(self.voice_combo)
        top_bar.addLayout(voice_vbox)
        
        layout.addLayout(top_bar)

        # 2. Chat History
        self.chat_display = QTextEdit()
        self.chat_display.setObjectName("chat_display")
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display)

        # 3. Input Area & Buttons
        bottom_layout = QVBoxLayout()
        
        input_row = QHBoxLayout()
        self.user_input = QTextEdit()
        self.user_input.setObjectName("user_input")
        self.user_input.setMaximumHeight(100)
        self.user_input.setPlaceholderText("Message the AI...")
        
        btn_layout = QVBoxLayout()
        self.send_btn = QPushButton("Send Message")
        self.send_btn.setObjectName("send_btn")
        self.send_btn.setMinimumHeight(50)
        self.send_btn.clicked.connect(self.start_chat_cycle)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("stop_btn")
        self.stop_btn.setMinimumHeight(35)
        self.stop_btn.clicked.connect(self.stop_everything)
        
        btn_layout.addWidget(self.send_btn)
        btn_layout.addWidget(self.stop_btn)
        
        input_row.addWidget(self.user_input, stretch=4)
        input_row.addLayout(btn_layout, stretch=1)
        bottom_layout.addLayout(input_row)

        # 4. Status
        self.status_bar = QProgressBar()
        self.status_bar.setRange(0, 0)
        self.status_bar.hide()
        bottom_layout.addWidget(self.status_bar)

        self.status_label = QLabel("System Ready")
        self.status_label.setStyleSheet("font-size: 11px; font-weight: normal; color: #64748b;")
        bottom_layout.addWidget(self.status_label)
        
        layout.addLayout(bottom_layout)

    def init_audio(self):
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(1.0)

    def append_chat(self, sender, text):
        color = "blue" if sender == "You" else "green"
        self.chat_display.append(f"<b style='color:{color}'>{sender}:</b> {text}<br>")
        self.chat_display.moveCursor(QTextCursor.MoveOperation.End)

    def start_chat_cycle(self):
        user_text = self.user_input.toPlainText().strip()
        if not user_text:
            return

        # Get Selected Model
        model_name = self.model_combo.currentText()
        provider, model_id = MODELS[model_name]
        api_key = self.api_keys.get(provider)

        if not api_key:
             QMessageBox.critical(self, "Missing API Key", 
                                  f"API Key for {provider.capitalize()} not found.\n"
                                  f"Please set the appropriate environment variable.")
             return

        # UI Updates
        self.append_chat("You", user_text)
        self.user_input.clear()
        self.toggle_inputs(False)
        self.status_label.setText(f"Thinking ({provider.capitalize()})...")
        self.status_bar.show()

        # Step 1: Call AI
        self.ai_worker = AIWorker(provider, model_id, api_key, user_text)
        self.ai_worker.finished.connect(self.on_ai_response)
        self.ai_worker.error.connect(self.on_error)
        self.ai_worker.start()

    def on_ai_response(self, response_text):
        self.append_chat("AI", response_text)
        self.status_label.setText("Generating Voice (Kokoro)...")
        
        # Step 2: Call TTS
        selected_key = self.voice_combo.currentText()
        voice_id, lang_code = VOICES[selected_key]
        
        self.tts_worker = TTSWorker(response_text, voice_id, lang_code)
        self.tts_worker.finished.connect(self.on_tts_success)
        self.tts_worker.error.connect(self.on_error)
        self.tts_worker.start()

    def on_tts_success(self, file_path):
        self.status_label.setText("Speaking...")
        self.status_bar.hide()
        
        # Step 3: Play Audio
        self.player.setSource(QUrl.fromLocalFile(file_path))
        self.player.play()
        
        self.toggle_inputs(True)
        self.status_label.setText("Ready")

    def stop_everything(self):
        """Immediately stops Audio, AI generation, and TTS generation."""
        # 1. Stop Audio
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.stop()

        # 2. Kill AI Worker if running
        if self.ai_worker and self.ai_worker.isRunning():
            self.ai_worker.terminate()
            self.ai_worker.wait()
            self.ai_worker = None

        # 3. Kill TTS Worker if running
        if self.tts_worker and self.tts_worker.isRunning():
            self.tts_worker.terminate()
            self.tts_worker.wait()
            self.tts_worker = None

        # 4. Reset UI
        self.status_bar.hide()
        self.status_label.setText("Stopped by user.")
        self.toggle_inputs(True)

    def on_error(self, msg):
        # Only show error if not manually stopped
        if self.status_label.text() != "Stopped by user.":
            QMessageBox.critical(self, "Error", msg)
            self.status_label.setText("Error")
        
        self.stop_everything() # Reset state

    def toggle_inputs(self, enabled):
        self.user_input.setEnabled(enabled)
        self.send_btn.setEnabled(enabled)
        self.voice_combo.setEnabled(enabled)
        self.model_combo.setEnabled(enabled)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ChatBotApp()
    window.show()
    sys.exit(app.exec())