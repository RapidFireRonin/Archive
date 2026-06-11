"""
NovaAct GUI - A beautiful PyQt6 interface for browser automation
"""
import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QTextEdit, QPushButton, QLabel, QLineEdit,
    QScrollArea, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QPropertyAnimation, QEasingCurve, QTimer
from PyQt6.QtGui import QFont, QPalette, QColor, QTextCursor
from nova_act import NovaAct


class NovaActWorker(QThread):
    """Worker thread to run NovaAct operations without blocking UI"""
    finished = pyqtSignal(str, str)  # parsed output, raw output
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    
    def __init__(self, command, api_key):
        super().__init__()
        self.command = command
        self.api_key = api_key
    
    def run(self):
        try:
            import io
            import sys
            import re
            from contextlib import redirect_stdout, redirect_stderr
            
            # Capture stdout and stderr
            output_buffer = io.StringIO()
            error_buffer = io.StringIO()
            
            with redirect_stdout(output_buffer), redirect_stderr(error_buffer):
                with NovaAct(
                    starting_page="https://google.com",
                    nova_act_api_key=self.api_key
                ) as nova:
                    result = nova.act(self.command)
            
            # Get captured output
            stdout_output = output_buffer.getvalue()
            stderr_output = error_buffer.getvalue()
            
            # Parse the output for key information
            full_output = ""
            
            # Extract session ID and log directory
            session_match = re.search(r'start session (\S+) on (\S+) logs dir (.+)', stdout_output)
            if session_match:
                session_id = session_match.group(1)
                starting_url = session_match.group(2)
                log_dir = session_match.group(3)
                full_output += f"🌐 Started session: {session_id}\n"
                full_output += f"📍 Starting page: {starting_url}\n\n"
            
            # Extract thinking steps
            think_steps = re.findall(r'think\("([^"]+)"\)', stdout_output)
            if think_steps:
                full_output += "🤔 AI Reasoning:\n"
                for i, step in enumerate(think_steps, 1):
                    full_output += f"  {i}. {step}\n"
                full_output += "\n"
            
            # Extract actions
            actions = re.findall(r'agent(Type|Click|Scroll)\([^)]+\)', stdout_output)
            if actions:
                full_output += "⚡ Actions Performed:\n"
                for i, action in enumerate(actions, 1):
                    full_output += f"  {i}. {action}\n"
                full_output += "\n"
            
            # Extract return value
            return_match = re.search(r'return\("([^"]+)"\)', stdout_output)
            if return_match:
                returned_text = return_match.group(1)
                full_output += f"✅ Result:\n{returned_text}\n\n"
            elif result:
                full_output += f"✅ Result:\n{result}\n\n"
            
            # Extract timing info
            time_match = re.search(r'Approx\. Time Worked: (.+)', stdout_output)
            if time_match:
                full_output += f"⏱️  Time: {time_match.group(1)}\n"
            
            # Extract log file path
            log_match = re.search(r'View your act run here: (.+\.html)', stdout_output)
            if log_match:
                log_file = log_match.group(1)
                full_output += f"\n📁 Detailed logs: {log_file}\n"
            
            if not full_output.strip():
                full_output = "✓ Task completed successfully (no output captured)"
            
            # Emit both parsed and raw output
            raw_output = stdout_output + stderr_output
            self.finished.emit(full_output, raw_output)
            
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            self.error.emit(f"✗ Error: {str(e)}\n\nDetails:\n{error_detail}")


class ModernButton(QPushButton):
    """Custom styled button with hover effects"""
    def __init__(self, text, parent=None, primary=False):
        super().__init__(text, parent)
        self.primary = primary
        self.setup_style()
        
    def setup_style(self):
        if self.primary:
            self.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                                stop:0 #667eea, stop:1 #764ba2);
                    color: white;
                    border: none;
                    border-radius: 12px;
                    padding: 14px 28px;
                    font-size: 15px;
                    font-weight: 600;
                    letter-spacing: 0.5px;
                }
                QPushButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                                stop:0 #5568d3, stop:1 #6941a0);
                }
                QPushButton:pressed {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                                stop:0 #4a5bb8, stop:1 #5c3889);
                }
                QPushButton:disabled {
                    background: #cccccc;
                    color: #666666;
                }
            """)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background: #f5f5f7;
                    color: #1d1d1f;
                    border: 2px solid #e5e5e7;
                    border-radius: 12px;
                    padding: 14px 28px;
                    font-size: 15px;
                    font-weight: 600;
                }
                QPushButton:hover {
                    background: #e8e8ea;
                    border-color: #d1d1d6;
                }
                QPushButton:pressed {
                    background: #d8d8da;
                }
            """)


class StatusBadge(QLabel):
    """Animated status indicator"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedHeight(32)
        self.set_idle()
        
    def set_idle(self):
        self.setText("● Ready")
        self.setStyleSheet("""
            QLabel {
                background: #f0f9ff;
                color: #0284c7;
                border-radius: 16px;
                padding: 6px 16px;
                font-size: 13px;
                font-weight: 600;
                letter-spacing: 0.3px;
            }
        """)
    
    def set_running(self):
        self.setText("● Running...")
        self.setStyleSheet("""
            QLabel {
                background: #fef3c7;
                color: #d97706;
                border-radius: 16px;
                padding: 6px 16px;
                font-size: 13px;
                font-weight: 600;
                letter-spacing: 0.3px;
            }
        """)
        
    def set_success(self):
        self.setText("✓ Success")
        self.setStyleSheet("""
            QLabel {
                background: #dcfce7;
                color: #16a34a;
                border-radius: 16px;
                padding: 6px 16px;
                font-size: 13px;
                font-weight: 600;
                letter-spacing: 0.3px;
            }
        """)
        
    def set_error(self):
        self.setText("✗ Error")
        self.setStyleSheet("""
            QLabel {
                background: #fee2e2;
                color: #dc2626;
                border-radius: 16px;
                padding: 6px 16px;
                font-size: 13px;
                font-weight: 600;
                letter-spacing: 0.3px;
            }
        """)


class NovaActGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker = None
        self.raw_output = ""
        self.parsed_output = ""
        self.showing_raw = False
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("NovaAct Browser Automation")
        self.setMinimumSize(900, 700)
        
        # Set application-wide styling
        self.setStyleSheet("""
            QMainWindow {
                background: #fafafa;
            }
        """)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(24)
        
        # Header section
        header_layout = QVBoxLayout()
        header_layout.setSpacing(8)
        
        title = QLabel("NovaAct")
        title.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 42px;
                font-weight: 700;
                letter-spacing: -1px;
            }
        """)
        
        subtitle = QLabel("Intelligent Browser Automation")
        subtitle.setStyleSheet("""
            QLabel {
                color: #86868b;
                font-size: 18px;
                font-weight: 500;
                letter-spacing: 0.2px;
            }
        """)
        
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        main_layout.addLayout(header_layout)
        
        # Status badge
        status_container = QHBoxLayout()
        self.status_badge = StatusBadge()
        status_container.addWidget(self.status_badge)
        status_container.addStretch()
        main_layout.addLayout(status_container)
        
        # API Key section
        api_section = QVBoxLayout()
        api_section.setSpacing(8)
        
        api_label = QLabel("API Key")
        api_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 14px;
                font-weight: 600;
                letter-spacing: 0.2px;
            }
        """)
        
        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("Enter your NovaAct API key...")
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_input.setStyleSheet("""
            QLineEdit {
                background: white;
                border: 2px solid #e5e5e7;
                border-radius: 10px;
                padding: 12px 16px;
                font-size: 14px;
                color: #1d1d1f;
            }
            QLineEdit:focus {
                border-color: #667eea;
                outline: none;
            }
        """)
        
        api_section.addWidget(api_label)
        api_section.addWidget(self.api_key_input)
        main_layout.addLayout(api_section)
        
        # Command section
        command_section = QVBoxLayout()
        command_section.setSpacing(8)
        
        command_label = QLabel("What would you like to do?")
        command_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 14px;
                font-weight: 600;
                letter-spacing: 0.2px;
            }
        """)
        
        self.command_input = QTextEdit()
        self.command_input.setPlaceholderText("e.g., get me the first paragraph on wikipedia for nathan hale")
        self.command_input.setMaximumHeight(120)
        self.command_input.setStyleSheet("""
            QTextEdit {
                background: white;
                border: 2px solid #e5e5e7;
                border-radius: 10px;
                padding: 12px 16px;
                font-size: 14px;
                color: #1d1d1f;
                line-height: 1.5;
            }
            QTextEdit:focus {
                border-color: #667eea;
                outline: none;
            }
        """)
        
        command_section.addWidget(command_label)
        command_section.addWidget(self.command_input)
        main_layout.addLayout(command_section)
        
        # Action buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)
        
        self.run_button = ModernButton("Execute Command", primary=True)
        self.run_button.clicked.connect(self.run_command)
        
        self.clear_button = ModernButton("Clear Output")
        self.clear_button.clicked.connect(self.clear_output)
        
        self.toggle_raw_button = ModernButton("Show Raw Output")
        self.toggle_raw_button.clicked.connect(self.toggle_raw_output)
        self.toggle_raw_button.setEnabled(False)
        
        button_layout.addWidget(self.run_button)
        button_layout.addWidget(self.clear_button)
        button_layout.addWidget(self.toggle_raw_button)
        button_layout.addStretch()
        main_layout.addLayout(button_layout)
        
        # Output section
        output_section = QVBoxLayout()
        output_section.setSpacing(8)
        
        output_label = QLabel("Output")
        output_label.setStyleSheet("""
            QLabel {
                color: #1d1d1f;
                font-size: 14px;
                font-weight: 600;
                letter-spacing: 0.2px;
            }
        """)
        
        self.output_display = QTextEdit()
        self.output_display.setReadOnly(True)
        self.output_display.setStyleSheet("""
            QTextEdit {
                background: #f5f5f7;
                border: 2px solid #e5e5e7;
                border-radius: 10px;
                padding: 16px;
                font-family: 'Monaco', 'Menlo', 'Courier New', monospace;
                font-size: 13px;
                color: #1d1d1f;
                line-height: 1.6;
            }
        """)
        
        output_section.addWidget(output_label)
        output_section.addWidget(self.output_display, 1)
        main_layout.addLayout(output_section, 1)
        
        # Footer info
        footer = QLabel("Starting page: https://google.com")
        footer.setStyleSheet("""
            QLabel {
                color: #86868b;
                font-size: 12px;
                font-weight: 500;
                padding: 8px 0;
            }
        """)
        main_layout.addWidget(footer)
        
    def run_command(self):
        command = self.command_input.toPlainText().strip()
        api_key = self.api_key_input.text().strip()
        
        if not command:
            self.output_display.setPlainText("⚠ Please enter a command")
            return
            
        if not api_key:
            self.output_display.setPlainText("⚠ Please enter your API key")
            return
        
        # Disable button and update status
        self.run_button.setEnabled(False)
        self.toggle_raw_button.setEnabled(False)
        self.status_badge.set_running()
        self.output_display.setPlainText(f"→ Executing: {command}\n\nPlease wait...")
        
        # Create and start worker thread
        self.worker = NovaActWorker(command, api_key)
        self.worker.finished.connect(self.on_task_finished)
        self.worker.error.connect(self.on_task_error)
        self.worker.start()
    
    def on_task_finished(self, parsed, raw):
        self.parsed_output = parsed
        self.raw_output = raw
        self.output_display.setPlainText(parsed)
        self.run_button.setEnabled(True)
        self.toggle_raw_button.setEnabled(True)
        self.status_badge.set_success()
        
        # Reset to idle after 3 seconds
        QTimer.singleShot(3000, self.status_badge.set_idle)
    
    def on_task_error(self, error):
        self.output_display.setPlainText(error)
        self.run_button.setEnabled(True)
        self.status_badge.set_error()
        
        # Reset to idle after 3 seconds
        QTimer.singleShot(3000, self.status_badge.set_idle)
    
    def clear_output(self):
        self.output_display.clear()
        self.parsed_output = ""
        self.raw_output = ""
        self.showing_raw = False
        self.toggle_raw_button.setText("Show Raw Output")
        self.toggle_raw_button.setEnabled(False)
        self.status_badge.set_idle()
    
    def toggle_raw_output(self):
        if self.showing_raw:
            self.output_display.setPlainText(self.parsed_output)
            self.toggle_raw_button.setText("Show Raw Output")
            self.showing_raw = False
        else:
            self.output_display.setPlainText(self.raw_output)
            self.toggle_raw_button.setText("Show Parsed Output")
            self.showing_raw = True


def main():
    app = QApplication(sys.argv)
    
    # Set application font
    font = QFont("SF Pro Display", 10)
    if not font.exactMatch():
        font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    window = NovaActGUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()