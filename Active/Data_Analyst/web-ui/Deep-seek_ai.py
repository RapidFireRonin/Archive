import os
import sys
from openai import OpenAI
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QPushButton, QLabel, QSpinBox, QComboBox,
    QSplitter, QStatusBar, QAction, QProgressBar
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QMutex
from PyQt5.QtGui import QFont, QColor, QPalette, QTextCursor

COLORS = {
    'background': '#1a1a1a',
    'surface': '#2d2d2d',
    'primary': '#3a3a3a',
    'text': '#e0e0e0',
    'accent': '#4a9cff',
    'error': '#ff4a4a'
}

class InputTextEdit(QTextEdit):
    enterPressed = pyqtSignal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return and event.modifiers() & Qt.ControlModifier:
            self.enterPressed.emit()
        else:
            super().keyPressEvent(event)

class ApiWorker(QThread):
    response_chunk = pyqtSignal(str)
    response_complete = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, api_key, messages, model, temperature):
        super().__init__()
        self.api_key = api_key
        self.messages = messages
        self.model = model
        self.temperature = temperature

    def run(self):
        try:
            client = OpenAI(
                api_key=self.api_key,
                base_url="https://api.deepseek.com"
            )

            response = client.chat.completions.create(
                model=self.model,
                messages=self.messages,
                temperature=self.temperature,
                stream=True  # Enable streaming
            )

            full_response = ""
            for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_response += content
                    self.response_chunk.emit(content)

            self.response_complete.emit(full_response)

        except Exception as e:
            self.error_occurred.emit(f"API Error: {str(e)}")

class DeepSeekChatApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        self.conversation_history = []
        self.worker = None
        self._mutex = QMutex()
        self.init_ui()
        self.check_api_key()

    def init_ui(self):
        self.setWindowTitle("DeepSeek Assistant")
        self.setGeometry(100, 100, 1200, 800)
        self.setup_menu()
        self.setup_ui_components()
        self.apply_dark_theme()

    def setup_ui_components(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(15, 15, 15, 15)

        # Model Configuration
        config_layout = QHBoxLayout()
        self.model_combo = QComboBox()
        self.model_combo.addItems(["deepseek-chat", "deepseek-reasoner"])

        self.temperature_spin = QSpinBox()
        self.temperature_spin.setRange(0, 20)
        self.temperature_spin.setValue(7)
        self.temperature_spin.setSingleStep(1)

        config_layout.addWidget(QLabel("Model:"))
        config_layout.addWidget(self.model_combo)
        config_layout.addWidget(QLabel("Temperature:"))
        config_layout.addWidget(self.temperature_spin)

        # Chat Areas
        splitter = QSplitter(Qt.Vertical)

        self.history_area = QTextEdit()
        self.history_area.setReadOnly(True)

        self.input_area = InputTextEdit()
        self.input_area.setMaximumHeight(100)
        self.input_area.setPlaceholderText("Type your message here (Ctrl+Enter to send)")
        self.input_area.enterPressed.connect(self.send_message)

        splitter.addWidget(self.history_area)
        splitter.addWidget(self.input_area)

        # Controls
        control_layout = QHBoxLayout()
        self.send_btn = QPushButton("Send")
        self.send_btn.clicked.connect(self.send_message)

        self.progress_bar = QProgressBar()
        self.progress_bar.hide()

        control_layout.addWidget(self.progress_bar)
        control_layout.addStretch()
        control_layout.addWidget(self.send_btn)

        layout.addLayout(config_layout)
        layout.addWidget(splitter)
        layout.addLayout(control_layout)

    def apply_dark_theme(self):
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(COLORS['background']))
        palette.setColor(QPalette.WindowText, QColor(COLORS['text']))
        palette.setColor(QPalette.Base, QColor(COLORS['surface']))
        palette.setColor(QPalette.Text, QColor(COLORS['text']))
        palette.setColor(QPalette.Button, QColor(COLORS['primary']))
        palette.setColor(QPalette.ButtonText, QColor(COLORS['text']))
        self.setPalette(palette)

        self.setStyleSheet(f"""
            QTextEdit, QComboBox, QSpinBox {{
                background-color: {COLORS['surface']};
                color: {COLORS['text']};
                border: 1px solid {COLORS['primary']};
                padding: 8px;
                border-radius: 4px;
            }}
            QPushButton {{
                background-color: {COLORS['primary']};
                color: {COLORS['text']};
                padding: 8px 16px;
                border-radius: 4px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent']};
            }}
            QProgressBar {{
                background-color: {COLORS['surface']};
                border: 1px solid {COLORS['primary']};
                border-radius: 4px;
            }}
            QProgressBar::chunk {{
                background-color: {COLORS['accent']};
            }}
        """)

    def check_api_key(self):
        if not self.api_key:
            self.show_error("DEEPSEEK_API_KEY environment variable not found!")

    def show_error(self, message):
        self.history_area.setTextColor(QColor(COLORS['error']))
        self.history_area.append(f"ERROR: {message}")
        self.history_area.setTextColor(QColor(COLORS['text']))

    def send_message(self):
        user_input = self.input_area.toPlainText().strip()
        if not user_input or not self.api_key:
            return

        self.conversation_history.append({"role": "user", "content": user_input})
        self.update_history_display()

        self.progress_bar.show()
        self.send_btn.setEnabled(False)
        self.input_area.setEnabled(False)

        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()

        self.worker = ApiWorker(
            api_key=self.api_key,
            messages=self.conversation_history,
            model=self.model_combo.currentText(),
            temperature=self.temperature_spin.value() / 10
        )

        self.worker.response_chunk.connect(self.handle_response_chunk)
        self.worker.response_complete.connect(self.handle_response_complete)
        self.worker.error_occurred.connect(self.handle_error)
        self.worker.start()

        self.input_area.clear()

    def handle_response_chunk(self, chunk):
        self.history_area.moveCursor(QTextCursor.End)
        self.history_area.insertPlainText(chunk)
        self.history_area.ensureCursorVisible()

    def handle_response_complete(self, full_response):
        self.conversation_history.append({"role": "assistant", "content": full_response})
        self.progress_bar.hide()
        self.send_btn.setEnabled(True)
        self.input_area.setEnabled(True)

    def handle_error(self, error_message):
        self.show_error(error_message)
        self.progress_bar.hide()
        self.send_btn.setEnabled(True)
        self.input_area.setEnabled(True)

    def update_history_display(self):
        self.history_area.clear()
        for msg in self.conversation_history:
            role = "You" if msg["role"] == "user" else "Assistant"
            self.history_area.append(f"<strong style='color: {COLORS['accent']}'>{role}:</strong>")
            self.history_area.append(msg["content"] + "\n")

    def setup_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu('&File')
        exit_action = QAction('Exit', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Arial", 12))
    window = DeepSeekChatApp()
    window.show()
    sys.exit(app.exec_())
