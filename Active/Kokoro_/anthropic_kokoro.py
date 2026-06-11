import os
import sys
import tempfile
import time
import soundfile as sf
import numpy as np
import anthropic
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QTextEdit, QComboBox, QPushButton, 
                             QLabel, QProgressBar, QMessageBox)
from PyQt6.QtCore import QThread, pyqtSignal, Qt, QUrl
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtGui import QTextCursor, QFont

# ================= CRITICAL WINDOWS FIXES =================
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# --- WINDOWS SETUP: Configure eSpeak Path ---
if os.name == 'nt':
    espeak_paths = [r"C:\Program Files\eSpeak NG", r"C:\Program Files (x86)\eSpeak NG"]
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
    "Claude 3.5 Sonnet": "claude-sonnet-4-6",
    "Claude 3.5 Haiku": "claude-haiku-4-5-20251001",
}

VOICES = {
    "🇺🇸 Heart (Female)": ("af_heart", "a"),
    "🇺🇸 Bella (Female)": ("af_bella", "a"),
    "🇺🇸 Nicole (Female)": ("af_nicole", "a"),
    "🇺🇸 Michael (Male)": ("am_michael", "a"),
    "🇺🇸 Fenrir (Male)": ("am_fenrir", "a"),
    "🇬🇧 Emma (Female)": ("bf_emma", "b"),
    "🇬🇧 George (Male)": ("bm_george", "b"),
}

# ================= PERSISTENT PIPELINE =================
# Initializing KPipeline is slow. We do it once and reuse it.
class PipelineLoader(QThread):
    loaded = pyqtSignal(object)
    def run(self):
        try:
            # Pre-load both 'a' (US) and 'b' (UK) pipelines if needed, 
            # but usually 'a' is default. We'll start with 'a'.
            pipeline = KPipeline(lang_code='a') 
            self.loaded.emit(pipeline)
        except Exception as e:
            print(f"Pipeline Load Error: {e}")

# ================= THREAD 1: ANTHROPIC WORKER =================
class AnthropicWorker(QThread):
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, model_id, api_key, user_text):
        super().__init__()
        self.model_id = model_id
        self.api_key = api_key
        self.user_text = user_text

    def run(self):
        try:
            client = anthropic.Anthropic(api_key=self.api_key)
            message = client.messages.create(
                model=self.model_id,
                max_tokens=2048,
                system="You are a helpful assistant. Keep responses concise for natural speech.",
                messages=[{"role": "user", "content": self.user_text}]
            )
            response_text = "".join([block.text for block in message.content if hasattr(block, 'text')])
            self.finished.emit(response_text)
        except Exception as e:
            self.error.emit(f"Anthropic Error: {str(e)}")

# ================= THREAD 2: TTS WORKER =================
class TTSWorker(QThread):
    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    
    def __init__(self, pipeline, text, voice_id):
        super().__init__()
        self.pipeline = pipeline
        self.text = text
        self.voice_id = voice_id

    def run(self):
        try:
            if not self.pipeline:
                raise ValueError("TTS Pipeline not initialized.")
                
            generator = self.pipeline(self.text, voice=self.voice_id, speed=1, split_pattern=r'\n+')
            all_audio = []
            for _, _, audio in generator:
                all_audio.append(audio)

            if not all_audio:
                self.error.emit("No audio generated.")
                return

            full_audio = np.concatenate(all_audio)
            
            temp_dir = tempfile.gettempdir()
            filename = f"kokoro_claude_{int(time.time())}.wav"
            output_path = os.path.join(temp_dir, filename)
            
            sf.write(output_path, full_audio, 24000)
            self.finished.emit(output_path)
        except Exception as e:
            self.error.emit(f"TTS Error: {str(e)}")

# ================= MODERN UI =================
class AnthropicKokoroApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Anthropic Kokoro Speed")
        self.resize(700, 800)
        
        self.pipeline = None
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        
        self.init_ui()
        self.init_audio()
        self.apply_styles()
        
        # Start pre-loading pipeline for speed
        self.status_label.setText("Loading TTS Engine...")
        self.loader = PipelineLoader()
        self.loader.loaded.connect(self.on_pipeline_loaded)
        self.loader.start()

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #111111; }
            QWidget { color: #ffffff; font-family: 'Segoe UI', Arial; }
            QTextEdit#chat { 
                background-color: #1a1a1a; border: none; border-radius: 15px; 
                padding: 15px; font-size: 15px; line-height: 1.5;
            }
            QTextEdit#input { 
                background-color: #252525; border: 1px solid #333; border-radius: 20px; 
                padding: 12px 20px; font-size: 14px;
            }
            QPushButton#send_btn { 
                background-color: #D97706; color: white; border-radius: 20px; 
                font-weight: bold; padding: 10px 25px; border: none;
            }
            QPushButton#send_btn:hover { background-color: #F59E0B; }
            QPushButton#send_btn:disabled { background-color: #333; color: #666; }
            QComboBox { 
                background-color: #1a1a1a; border: 1px solid #333; border-radius: 8px; 
                padding: 5px 15px; min-width: 140px;
            }
            QLabel#status { color: #666; font-size: 11px; }
            QProgressBar { border: none; background: #1a1a1a; height: 2px; }
            QProgressBar::chunk { background: #D97706; }
        """)

    def init_ui(self):
        container = QWidget()
        self.setCentralWidget(container)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)

        # Compact Header
        header = QHBoxLayout()
        
        self.model_combo = QComboBox()
        self.model_combo.addItems(MODELS.keys())
        
        self.voice_combo = QComboBox()
        self.voice_combo.addItems(VOICES.keys())
        
        header.addWidget(QLabel("Model:"))
        header.addWidget(self.model_combo)
        header.addStretch()
        header.addWidget(QLabel("Voice:"))
        header.addWidget(self.voice_combo)
        layout.addLayout(header)

        # Chat
        self.chat_display = QTextEdit()
        self.chat_display.setObjectName("chat")
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display)

        # Input Row
        input_container = QHBoxLayout()
        self.user_input = QTextEdit()
        self.user_input.setObjectName("input")
        self.user_input.setMaximumHeight(60)
        self.user_input.setPlaceholderText("Ask Claude anything...")
        
        self.send_btn = QPushButton("Ask")
        self.send_btn.setObjectName("send_btn")
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_btn.clicked.connect(self.process_chat)
        
        input_container.addWidget(self.user_input)
        input_container.addWidget(self.send_btn)
        layout.addLayout(input_container)

        # Status & Progress
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)
        
        self.status_label = QLabel("Initializing...")
        self.status_label.setObjectName("status")
        layout.addWidget(self.status_label)

    def init_audio(self):
        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(1.0)

    def on_pipeline_loaded(self, pipeline):
        self.pipeline = pipeline
        self.status_label.setText("Ready")
        self.progress.hide()

    def append_chat(self, msg, is_user=True):
        sender = "You" if is_user else "Claude"
        color = "#F59E0B" if is_user else "#10B981"
        self.chat_display.append(f"<p><b style='color:{color}'>{sender}:</b> {msg}</p>")
        self.chat_display.moveCursor(QTextCursor.MoveOperation.End)

    def process_chat(self):
        text = self.user_input.toPlainText().strip()
        if not text or not self.api_key:
            if not self.api_key: QMessageBox.warning(self, "API Key Missing", "Please set ANTHROPIC_API_KEY.")
            return

        self.append_chat(text, True)
        self.user_input.clear()
        self.set_ui_state(False)
        self.status_label.setText("Claude is thinking...")
        self.progress.show()

        model_id = MODELS[self.model_combo.currentText()]
        self.ai_worker = AnthropicWorker(model_id, self.api_key, text)
        self.ai_worker.finished.connect(self.on_ai_done)
        self.ai_worker.error.connect(self.on_error)
        self.ai_worker.start()

    def on_ai_done(self, response):
        self.append_chat(response, False)
        self.status_label.setText("Synthesizing voice...")
        
        voice_id, _ = VOICES[self.voice_combo.currentText()]
        self.tts_worker = TTSWorker(self.pipeline, response, voice_id)
        self.tts_worker.finished.connect(self.on_tts_done)
        self.tts_worker.error.connect(self.on_error)
        self.tts_worker.start()

    def on_tts_done(self, path):
        self.status_label.setText("Speaking...")
        self.progress.hide()
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()
        self.set_ui_state(True)
        self.status_label.setText("Ready")

    def on_error(self, msg):
        QMessageBox.critical(self, "Error", msg)
        self.set_ui_state(True)
        self.status_label.setText("Ready")

    def set_ui_state(self, enabled):
        self.user_input.setEnabled(enabled)
        self.send_btn.setEnabled(enabled)
        if enabled: self.user_input.setFocus()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AnthropicKokoroApp()
    window.show()
    sys.exit(app.exec())
