import sys
import os
import platform
import getpass
import re
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QWidget, 
                             QTextEdit, QLineEdit, QPushButton, QHBoxLayout, QLabel)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QTextCursor, QTextBlockFormat, QFontDatabase

from google import genai
from interpreter import interpreter

# --- Configuration ---
MODEL_NAME = "gemini-2.5-flash"

# --- BEAUTIFIER ENGINE ---
def highlight_code(code):
    """Simple syntax highlighter for Python code blocks."""
    # 1. Strings (Green)
    code = re.sub(r'(?<!\\)(".*?"|\'.*?\')', r'<span style="color: #a6e22e;">\1</span>', code)
    # 2. Keywords (Pink/Red)
    keywords = r'\b(def|class|import|from|return|if|else|elif|while|for|try|except|with|as|pass|print)\b'
    code = re.sub(keywords, r'<span style="color: #f92672; font-weight: bold;">\1</span>', code)
    # 3. Built-ins/Functions (Blue)
    code = re.sub(r'\b(True|False|None|self)\b', r'<span style="color: #66d9ef;">\1</span>', code)
    # 4. Comments (Grey) - tricky in regex, keeping simple
    code = re.sub(r'(#.*)', r'<span style="color: #75715e;">\1</span>', code)
    return code

def format_text(text):
    """Converts Markdown-style text to HTML."""
    # Bold (**text**) -> <b>text</b>
    text = re.sub(r'\*\*(.*?)\*\*', r'<b style="color: white;">\1</b>', text)
    # Italic (*text*) -> <i>text</i>
    text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
    # Code (`text`) -> Orange box
    text = re.sub(r'`(.*?)`', r'<span style="background-color: #333; color: #e6db74; padding: 2px 4px; border-radius: 3px;">\1</span>', text)
    # Newlines
    text = text.replace("\n", "<br>")
    return text

# --- SMART CONTEXT ---
def get_system_context():
    os_name = platform.system()
    user = getpass.getuser()
    return f"""
    SYSTEM CONTEXT:
    - OS: {os_name}
    - User: {user}
    - CWD: {os.getcwd()}
    
    RULES:
    1. You are running on {os_name}. Use {os_name} commands.
    2. If on Windows, use 'start' to open apps.
    3. Use Python (os/pathlib) for file operations.
    4. Keep responses concise.
    """

# --- CSS STYLING ---
CSS = """
    /* Main Window */
    QWidget { background-color: #1e1e2e; color: #cdd6f4; font-family: 'Segoe UI', sans-serif; }

    /* Chat Area */
    QTextEdit { 
        background-color: #1e1e2e; 
        border: none; 
        padding: 20px; 
        font-size: 15px; 
        line-height: 1.6;
    }

    /* Input Field */
    QLineEdit { 
        background-color: #313244; 
        color: #cdd6f4; 
        border: 1px solid #45475a; 
        border-radius: 20px; 
        padding: 12px 20px;
        font-size: 14px;
    }
    QLineEdit:focus { border: 1px solid #89b4fa; }

    /* Buttons */
    QPushButton { 
        background-color: #89b4fa; 
        color: #1e1e2e; 
        border-radius: 20px; 
        padding: 8px 20px; 
        font-weight: bold; 
    }
    QPushButton:hover { background-color: #b4befe; }
"""

class ConnectionCheck:
    @staticmethod
    def verify():
        try:
            print(f"Testing connection to {MODEL_NAME}...")
            client = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY"))
            client.models.generate_content(model=MODEL_NAME, contents="Hi")
            print("Connection Status: OK")
            return True
        except Exception as e:
            print(f"Connection Failed: {e}")
            return False

class InterpreterWorker(QThread):
    chunk_received = pyqtSignal(str, str) 
    finished = pyqtSignal()

    def __init__(self, message):
        super().__init__()
        self.message = message
        interpreter.llm.model = f"gemini/{MODEL_NAME}"
        interpreter.auto_run = True 
        interpreter.llm.context_window = 1000000 
        interpreter.offline = False
        interpreter.verbose = False 
        interpreter.system_message = get_system_context()

    def run(self):
        try:
            for chunk in interpreter.chat(self.message, stream=True):
                content = ""
                type_ = ""

                # Extract content
                if chunk.get("type") == "message" and "content" in chunk:
                    type_ = "message"
                    content = str(chunk["content"])
                elif chunk.get("type") == "code" and "content" in chunk:
                    type_ = "code"
                    content = str(chunk["content"])
                elif chunk.get("type") == "console" and "content" in chunk:
                    type_ = "output"
                    content = str(chunk["content"])

                # --- AGGRESSIVE CLEANING ---
                if type_ == "output":
                    if "C:\\Users" in content and ">" in content: continue
                    if "Microsoft Windows" in content: continue
                    if "(c) Microsoft" in content: continue
                    if content.strip() in ['""', 'None', '1', '0']: continue
                
                if content:
                    self.chunk_received.emit(type_, content)

        except Exception as e:
            self.chunk_received.emit("error", str(e))
        finally:
            self.finished.emit()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gemini Studio")
        self.resize(1100, 850)
        self.setStyleSheet(CSS)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Header
        header = QHBoxLayout()
        title = QLabel(f"✨ {MODEL_NAME}")
        title.setStyleSheet("color: #a6adc8; font-weight: bold; font-size: 14px;")
        header.addWidget(title)
        
        reset_btn = QPushButton("Reset Context")
        reset_btn.setFixedSize(130, 32)
        reset_btn.clicked.connect(self.reset_memory)
        # Custom style for reset button (Red/Pink accent)
        reset_btn.setStyleSheet("background-color: #313244; color: #f38ba8; border: none; font-size: 12px;")
        header.addWidget(reset_btn, alignment=Qt.AlignRight)
        layout.addLayout(header)

        # Chat Display
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display)

        # Input Area
        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("How can I help you today?")
        self.input_field.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.input_field)

        send_btn = QPushButton("Send")
        send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(send_btn)
        layout.addLayout(input_layout)

        self.last_type = None

    def send_message(self):
        text = self.input_field.text().strip()
        if not text: return

        # 1. User Message: Now a sleek ROYAL PURPLE bubble with white text
        user_html = f"""
        <div style="width: 100%; display: flex; justify-content: flex-end; margin-bottom: 15px;">
            <div style="background-color: #5e35b1; color: white; padding: 12px 18px; border-radius: 18px 18px 0 18px; font-weight: 500; font-size: 15px; box-shadow: 0px 2px 5px rgba(0,0,0,0.2);">
                {text}
            </div>
        </div>
        """
        self.chat_display.append(user_html)
        
        # 2. FORCE LEFT ALIGNMENT
        cursor = self.chat_display.textCursor()
        block_fmt = QTextBlockFormat()
        block_fmt.setAlignment(Qt.AlignLeft)
        cursor.insertBlock(block_fmt)
        self.chat_display.setTextCursor(cursor)

        # Disable Input
        self.input_field.clear()
        self.input_field.setDisabled(True)

        # Start Worker
        self.worker = InterpreterWorker(text)
        self.worker.chunk_received.connect(self.handle_stream)
        self.worker.finished.connect(lambda: self.input_field.setDisabled(False))
        self.worker.finished.connect(lambda: self.input_field.setFocus())
        self.worker.start()

    def handle_stream(self, type, content):
        if not content: return

        # Visual spacer
        if self.last_type != type and self.last_type is not None:
             self.chat_display.moveCursor(QTextCursor.End)
             self.chat_display.insertHtml("<div style='height: 10px;'></div>")

        self.chat_display.moveCursor(QTextCursor.End)
        
        if type == "message":
            # AI Text: Apply Markdown formatting
            formatted_content = format_text(content)
            self.chat_display.insertHtml(f"<span style='color: #cdd6f4; font-size: 15px;'>{formatted_content}</span>")
            
        elif type == "code":
            # Code Block: Syntax Highlighted!
            # We treat content as raw text first to avoid HTML injection, then highlight
            safe_content = content.replace("<", "&lt;").replace(">", "&gt;")
            highlighted = highlight_code(safe_content)
            
            html = f"""
            <div style="background-color: #181825; border: 1px solid #313244; border-radius: 8px; padding: 15px; margin: 8px 0; font-family: 'Consolas', monospace;">
                <pre style="margin: 0; color: #f8f8f2;">{highlighted}</pre>
            </div>
            """
            self.chat_display.insertHtml(html)

        elif type == "output":
            # Console Output: Matrix/Hacker style (Green/Black)
            safe_content = content.replace("<", "&lt;").replace(">", "&gt;")
            html = f"""
            <div style="background-color: #000; border-left: 4px solid #a6e22e; padding: 10px; margin-bottom: 12px; border-radius: 0 4px 4px 0;">
                <pre style="color: #a6e22e; font-family: 'Consolas', monospace; margin: 0; font-size: 13px;">{safe_content}</pre>
            </div>
            """
            self.chat_display.insertHtml(html)
            
        elif type == "error":
             self.chat_display.insertHtml(f"<div style='color: #f38ba8; font-weight: bold; padding: 5px;'>Error: {content}</div>")

        self.chat_display.ensureCursorVisible()
        self.last_type = type

    def reset_memory(self):
        interpreter.messages = []
        self.chat_display.clear()
        
        cursor = self.chat_display.textCursor()
        block_fmt = QTextBlockFormat()
        block_fmt.setAlignment(Qt.AlignLeft)
        cursor.setBlockFormat(block_fmt)
        self.chat_display.setTextCursor(cursor)
        
        self.chat_display.insertHtml("<div style='color: #6c7086; text-align: center; margin: 20px;'><i>✨ Context Cleared ✨</i></div>")

if __name__ == "__main__":
    if not ConnectionCheck.verify():
        sys.exit(1)
    
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())