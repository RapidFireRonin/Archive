import os
import sys
import time
import json
import threading
import subprocess
import io
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

import pyautogui
import torch
from PIL import Image

# Use the official imports per documentation:
from transformers import Qwen2VLForConditionalGeneration, AutoTokenizer, AutoProcessor
from qwen_vl_utils import process_vision_info

from askui import VisionAgent
from askui.utils import AutomationError

from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QTextEdit,
    QMessageBox,
    QScrollArea,
    QProgressBar,
    QCheckBox,
    QSpinBox,
    QFileDialog,
    QInputDialog,
    QMenu
)
from PyQt5.QtCore import pyqtSignal, QObject, QTimer, Qt, QSettings
from PyQt5.QtGui import QIcon, QFont

# Platform-specific COM initialization
if sys.platform == 'win32':
    try:
        import pythoncom
        pythoncom.CoInitialize()
    except ImportError:
        print("pywin32 not installed, COM initialization skipped")
    except Exception as e:
        print(f"COM initialization error: {e}")
else:
    pythoncom = None

# ----------------- MacroSequence Class -----------------
class MacroSequence:
    def __init__(self, name: str, steps: List[Tuple[str, str]]):
        self.name = name
        self.steps = steps

    @staticmethod
    def from_dict(data: Dict) -> 'MacroSequence':
        return MacroSequence(data['name'], data['steps'])

    def to_dict(self) -> Dict:
        return {'name': self.name, 'steps': self.steps}

# ----------------- LogEmitter -----------------
class LogEmitter(QObject):
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int)

# ----------------- AutomationThread -----------------
class AutomationThread(threading.Thread):
    def __init__(self, steps: List[Tuple[str, str]], 
                 model_id: str, log_emitter: LogEmitter, pre_delay: float,
                 repeat_count: int = 1, verify_steps: bool = False):
        super().__init__()
        self.steps = steps
        self.model_id = model_id
        self.log_emitter = log_emitter
        self.pre_delay = pre_delay
        self.repeat_count = repeat_count
        self.verify_steps = verify_steps
        self.daemon = True
        self.stop_flag = False
        self.main_window = None  # For potential Qwen integration

    def log(self, message: str):
        self.log_emitter.log_signal.emit(message)

    def update_progress(self, progress: int):
        self.log_emitter.progress_signal.emit(progress)

    def stop(self):
        self.stop_flag = True

    def run(self):
        if sys.platform == 'win32' and pythoncom is not None:
            try:
                pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
            except Exception as e:
                if hasattr(e, 'args') and e.args and e.args[0] in (0x80010106, -2147418110):
                    self.log("COM already initialized in thread")
                else:
                    self.log(f"COM init error: {e}")
        try:
            self.log("🚀 Starting automation sequence...")
            total_steps = len(self.steps) * self.repeat_count
            current_step = 0

            for repeat in range(self.repeat_count):
                if self.stop_flag:
                    self.log("⏹️ Automation stopped")
                    break

                if repeat > 0:
                    self.log(f"\nIteration {repeat + 1}/{self.repeat_count}")

                with VisionAgent() as agent:
                    self.log("🤖 VisionAgent initialized")
                    time.sleep(self.pre_delay)

                    for i, (action_type, instruction) in enumerate(self.steps, start=1):
                        if self.stop_flag:
                            break

                        action = action_type.lower().strip()
                        self.log(f"🔧 Step {i}: {action} '{instruction}'")
                        try:
                            if "click" in action:
                                self.handle_click_action(agent, action, instruction)
                            elif action == "type":
                                agent.type(instruction)
                            elif action == "get":
                                # FIX: If instruction is empty and a Qwen model is active, use default messages
                                if not instruction.strip() and "Qwen" in self.model_id:
                                    default_messages = [
                                        {
                                            "role": "user",
                                            "content": [
                                                {
                                                    "type": "image",
                                                    "image": "https://qianwen-res.oss-cn-beijing.aliyuncs.com/Qwen-VL/assets/demo.jpeg"
                                                },
                                                {"type": "text", "text": "Describe this image."}
                                            ]
                                        }
                                    ]
                                    text = self.main_window.qwen_processor.apply_chat_template(
                                        default_messages, tokenize=False, add_generation_prompt=True
                                    )
                                    image_inputs, video_inputs = process_vision_info(default_messages)
                                    inputs = self.main_window.qwen_processor(
                                        text=[text],
                                        images=image_inputs,
                                        videos=video_inputs,
                                        padding=True,
                                        return_tensors="pt"
                                    )
                                    inputs = inputs.to("cuda")
                                    generated_ids = self.main_window.qwen_model.generate(**inputs, max_new_tokens=128)
                                    generated_ids_trimmed = [
                                        out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
                                    ]
                                    result_text = self.main_window.qwen_processor.batch_decode(
                                        generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
                                    )
                                    result = result_text
                                else:
                                    result = agent.get(instruction)
                                self.log(f"🔍 Result: {result}")
                            elif action == "wait":
                                seconds = float(instruction)
                                time.sleep(seconds)
                            elif action == "key_up":
                                agent.key_up(instruction)
                            elif action == "key_down":
                                agent.key_down(instruction)
                            elif action == "act":
                                agent.act(instruction)
                            elif action == "keyboard":
                                keys = [k.strip() for k in instruction.split(',')]
                                if len(keys) > 1:
                                    agent.keyboard(keys[0], modifier_keys=keys[1:])
                                else:
                                    agent.keyboard(keys[0])
                            elif action == "cli":
                                result = subprocess.run(
                                    instruction, shell=True, capture_output=True, text=True)
                                if result.stdout:
                                    self.log(f"💻 CLI Output: {result.stdout}")
                                if result.stderr:
                                    self.log(f"⚠️ CLI Error: {result.stderr}")
                            else:
                                self.log(f"⚠️ Unknown action '{action}'. Skipping.")
                            
                            current_step += 1
                            self.update_progress(int((current_step / total_steps) * 100))
                            self.log(f"✅ Step {i} completed successfully")
                        except Exception as e:
                            self.log(f"❌ Error in step {i}: {str(e)}")
                            if self.verify_steps and not self._confirm_continue():
                                break

                        time.sleep(0.5)
                self.log(f"Iteration {repeat + 1} complete")
            self.log("🎉 Automation sequence finished")
            self.update_progress(100)
        except Exception as e:
            self.log(f"🔥 Automation thread error: {str(e)}")
        finally:
            if sys.platform == 'win32' and pythoncom is not None:
                try:
                    pythoncom.CoUninitialize()
                except Exception as e:
                    self.log(f"COM cleanup error: {e}")

    def handle_click_action(self, agent, action: str, instruction: str):
        repeat_val = 2 if "double" in action else 1
        if "middle" in action or "right" in action:
            self.log("⚠️ Warning: Only left-click is supported; defaulting to left-click.")
        for _ in range(repeat_val):
            agent.click(instruction, model_name=self.model_id)
            time.sleep(0.1)

    def _confirm_continue(self) -> bool:
        return True

# ----------------- MainWindow -----------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Multi-Model Automation Controller")
        self.setGeometry(100, 100, 400, 700)
        self.qwen_processor = None
        self.qwen_model = None

        container = QWidget()
        container.setFixedWidth(400)
        self.setCentralWidget(container)
        self.layout = QVBoxLayout(container)
        self.layout.setSpacing(15)
        self.layout.setContentsMargins(15, 15, 15, 15)

        self.create_menu_bar()

        # Model Selection Section
        self.model_map = {
            "Anthropic Sonnet": "anthropic-claude-3-5-sonnet-20241022",
            "Qwen2-VL-7B": "Qwen/Qwen2-VL-7B-Instruct",
            "Qwen2-VL-2B": "Qwen/Qwen2-VL-2B-Instruct"
        }
        model_row = QWidget()
        model_layout = QHBoxLayout(model_row)
        model_layout.addWidget(QLabel("AI Model:"))
        self.model_combo = QComboBox()
        self.model_combo.addItems(self.model_map.keys())
        self.model_combo.currentTextChanged.connect(self.update_model)
        model_layout.addWidget(self.model_combo)
        self.layout.addWidget(model_row)
        self.model_id = self.model_map[self.model_combo.currentText()]

        # Settings Section
        settings_widget = QWidget()
        settings_layout = QHBoxLayout(settings_widget)
        settings_layout.addWidget(QLabel("Pre-Delay (s):"))
        self.delay_input = QSpinBox()
        self.delay_input.setRange(0, 60)
        self.delay_input.setValue(2)
        settings_layout.addWidget(self.delay_input)
        settings_layout.addWidget(QLabel("Repeat Count:"))
        self.repeat_input = QSpinBox()
        self.repeat_input.setRange(1, 100)
        self.repeat_input.setValue(1)
        settings_layout.addWidget(self.repeat_input)
        self.verify_check = QCheckBox("Verify Steps")
        settings_layout.addWidget(self.verify_check)
        self.layout.addWidget(settings_widget)

        # Steps Section (Scrollable)
        self.steps_scroll = QScrollArea()
        self.steps_scroll.setWidgetResizable(True)
        self.steps_widget = QWidget()
        self.steps_layout = QVBoxLayout(self.steps_widget)
        self.steps_scroll.setWidget(self.steps_widget)
        self.layout.addWidget(self.steps_scroll, 1)

        # Log Area
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setStyleSheet("font-family: monospace;")
        self.log_area.setMaximumHeight(200)
        self.layout.addWidget(self.log_area)

        self.step_rows = []
        for _ in range(3):
            self.add_step_row()

        # Control Buttons
        controls_widget = QWidget()
        controls_layout = QHBoxLayout(controls_widget)
        self.add_btn = QPushButton("➕ Add Step")
        self.add_btn.clicked.connect(self.add_step_row)
        self.clear_btn = QPushButton("🧹 Clear All")
        self.clear_btn.clicked.connect(self.clear_steps)
        self.run_btn = QPushButton("▶️ Run Automation")
        self.run_btn.clicked.connect(self.run_automation)
        controls_layout.addWidget(self.add_btn)
        controls_layout.addWidget(self.clear_btn)
        controls_layout.addWidget(self.run_btn)
        self.layout.addWidget(controls_widget)

        # Progress Bar
        self.progress = QProgressBar()
        self.progress.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.progress)

        self.log_emitter = LogEmitter()
        self.log_emitter.log_signal.connect(self.append_log)
        self.log_emitter.progress_signal.connect(self.update_progress)

        self.automation_thread = None
        self.settings = QSettings('AskUI', 'AutomationController')
        self.load_settings()

        self.timer = QTimer()
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.check_automation_status)

    def create_menu_bar(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu('File')
        save_macro = file_menu.addAction('Save Macro')
        save_macro.triggered.connect(self.save_macro)
        load_macro = file_menu.addAction('Load Macro')
        load_macro.triggered.connect(self.load_macro)
        export_steps = file_menu.addAction('Export Steps')
        export_steps.triggered.connect(self.export_steps)
        import_steps = file_menu.addAction('Import Steps')
        import_steps.triggered.connect(self.import_steps)
        file_menu.addSeparator()
        exit_action = file_menu.addAction('Exit')
        exit_action.triggered.connect(self.close)

        tools_menu = menubar.addMenu('Tools')
        launch_browser = tools_menu.addAction('Launch Browser')
        launch_browser.triggered.connect(self.launch_browser)
        clear_log = tools_menu.addAction('Clear Log')
        clear_log.triggered.connect(self.clear_log)

    def load_settings(self):
        self.delay_input.setValue(self.settings.value('delay', 2, int))
        self.repeat_input.setValue(self.settings.value('repeat', 1, int))
        self.verify_check.setChecked(self.settings.value('verify', False, bool))
        self.model_combo.setCurrentText(self.settings.value('model', 'Anthropic Sonnet'))

    def save_settings(self):
        self.settings.setValue('delay', self.delay_input.value())
        self.settings.setValue('repeat', self.repeat_input.value())
        self.settings.setValue('verify', self.verify_check.isChecked())
        self.settings.setValue('model', self.model_combo.currentText())

    def update_model(self, model_name: str):
        # If a Qwen model is selected, load it per the official documentation
        if "Qwen" in model_name:
            reply = QMessageBox.question(
                self, "Resource Warning",
                "Qwen requires 8GB+ VRAM. Continue?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                self.model_combo.setCurrentText("Anthropic Sonnet")
                return

            try:
                # Follow the official documentation exactly:
                # 1. Import the dedicated Qwen2VL class (already imported at the top).
                # 2. Load the model on the available device(s)
                self.qwen_model = Qwen2VLForConditionalGeneration.from_pretrained(
                    "Qwen/Qwen2-VL-7B-Instruct", torch_dtype="auto", device_map="auto"
                )
                # 3. Load the processor (default processor)
                self.qwen_processor = AutoProcessor.from_pretrained("Qwen/Qwen2-VL-7B-Instruct")
                self.append_log("Qwen model initialized successfully")
            except Exception as e:
                self.append_log(f"Qwen init failed: {str(e)}")
                error_msg = ("Failed to load Qwen model. Ensure you're either:\n"
                             "1. Logged in via `huggingface-cli login`\n"
                             "2. Set HF_TOKEN environment variable\n"
                             "3. Have access to the private repository")
                QMessageBox.critical(self, "Error", error_msg)
                self.model_combo.setCurrentText("Anthropic Sonnet")
                return

        self.model_id = self.model_map[model_name]
        self.append_log(f"Active model: {model_name}")

    def save_macro(self):
        name, ok = QInputDialog.getText(self, "Save Macro", "Enter macro name:")
        if ok and name:
            steps = []
            for i in range(self.steps_layout.count()):
                row = self.steps_layout.itemAt(i).widget()
                combo = row.layout().itemAt(0).widget()
                instruction = row.layout().itemAt(1).widget()
                steps.append((combo.currentText().strip(), instruction.text().strip()))
            macro = MacroSequence(name, steps)
            file_path, _ = QFileDialog.getSaveFileName(self, "Save Macro", "", "JSON Files (*.json)")
            if file_path:
                with open(file_path, 'w') as f:
                    json.dump(macro.to_dict(), f)
                self.append_log(f"Macro '{name}' saved to {file_path}.")

    def load_macro(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Load Macro", "", "JSON Files (*.json)")
        if file_path:
            with open(file_path, 'r') as f:
                data = json.load(f)
            macro = MacroSequence.from_dict(data)
            self.clear_steps()
            for action, instr in macro.steps:
                self.add_step_row()
                row = self.steps_layout.itemAt(self.steps_layout.count()-1).widget()
                combo = row.layout().itemAt(0).widget()
                instruction = row.layout().itemAt(1).widget()
                index = combo.findText(action)
                if index != -1:
                    combo.setCurrentIndex(index)
                instruction.setText(instr)
            self.append_log(f"Macro '{macro.name}' loaded.")

    def export_steps(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Export Steps", "", "JSON Files (*.json)")
        if file_path:
            steps = []
            for i in range(self.steps_layout.count()):
                row = self.steps_layout.itemAt(i).widget()
                combo = row.layout().itemAt(0).widget()
                instruction = row.layout().itemAt(1).widget()
                steps.append((combo.currentText().strip(), instruction.text().strip()))
            with open(file_path, 'w') as f:
                json.dump(steps, f)
            self.append_log(f"Steps exported to {file_path}.")

    def import_steps(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Import Steps", "", "JSON Files (*.json)")
        if file_path:
            with open(file_path, 'r') as f:
                steps = json.load(f)
            self.clear_steps()
            for action, instr in steps:
                self.add_step_row()
                row = self.steps_layout.itemAt(self.steps_layout.count()-1).widget()
                combo = row.layout().itemAt(0).widget()
                instruction = row.layout().itemAt(1).widget()
                index = combo.findText(action)
                if index != -1:
                    combo.setCurrentIndex(index)
                instruction.setText(instr)
            self.append_log(f"Steps imported from {file_path}.")

    def clear_steps(self):
        reply = QMessageBox.question(
            self, 'Clear Steps',
            'Are you sure you want to remove all steps?',
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            while self.steps_layout.count():
                child = self.steps_layout.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()
            self.append_log("All steps cleared.")

    def add_step_row(self):
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)

        action_combo = QComboBox()
        action_combo.addItems([
            "click_left",
            "click_right",
            "click_middle",
            "double_click_left",
            "double_click_right",
            "double_click_middle",
            "type",
            "get",
            "wait",
            "key_up",
            "key_down",
            "act",
            "keyboard",
            "cli"
        ])
        
        instruction_input = QLineEdit()
        instruction_input.setPlaceholderText("Enter target or command...")
        
        delete_btn = QPushButton("❌")
        delete_btn.setFixedWidth(40)
        delete_btn.clicked.connect(lambda: self.delete_step_row(row))
        
        row_layout.addWidget(action_combo)
        row_layout.addWidget(instruction_input)
        row_layout.addWidget(delete_btn)
        
        self.steps_layout.addWidget(row)
        self.append_log(f"Added new step: {action_combo.currentText()} with instruction '{instruction_input.text()}'")

    def delete_step_row(self, row):
        self.steps_layout.removeWidget(row)
        row.deleteLater()

    def append_log(self, message):
        self.log_area.append(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

    def update_progress(self, value):
        self.progress.setValue(value)

    def clear_log(self):
        self.log_area.clear()

    def launch_browser(self):
        self.append_log("Launching browser...")
        try:
            with VisionAgent() as agent:
                agent.tools.webbrowser.open_new("http://www.google.com")
            self.append_log("Browser launched.")
        except Exception as e:
            self.append_log(f"Error launching browser: {e}")

    def run_automation(self):
        required_vars = ['ASKUI_WORKSPACE_ID', 'ASKUI_TOKEN', 'ANTHROPIC_API_KEY']
        if "Qwen" in self.model_id and not os.environ.get("HF_TOKEN"):
            required_vars.append('HF_TOKEN')
        missing = [var for var in required_vars if not os.environ.get(var)]
        if missing:
            QMessageBox.critical(self, "Error", f"Missing variables: {', '.join(missing)}")
            return

        steps = []
        for i in range(self.steps_layout.count()):
            row = self.steps_layout.itemAt(i).widget()
            combo = row.layout().itemAt(0).widget()
            instruction = row.layout().itemAt(1).widget()
            action = combo.currentText().strip()
            instr_text = instruction.text().strip()
            # Only add step if instruction is non-empty or the action involves clicking
            if instr_text or "click" in action:
                steps.append((action, instr_text))

        if not steps:
            QMessageBox.warning(self, "Warning", "No automation steps provided.")
            return

        try:
            pre_delay = float(self.delay_input.text())
        except Exception:
            pre_delay = 2.0

        repeat_count = self.repeat_input.value()
        verify = self.verify_check.isChecked()

        self.append_log("Starting automation...")
        self.run_btn.setEnabled(False)
        self.showMinimized()

        self.automation_thread = AutomationThread(
            steps, self.model_id, self.log_emitter,
            pre_delay, repeat_count, verify
        )
        self.automation_thread.main_window = self
        self.automation_thread.start()
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_automation_status)
        self.timer.start(500)
        self.save_settings()

    def check_automation_status(self):
        if self.automation_thread and not self.automation_thread.is_alive():
            self.timer.stop()
            self.run_btn.setEnabled(True)
            self.showNormal()
            self.append_log("🏁 Automation complete. Ready for new tasks.")

    def closeEvent(self, event):
        self.save_settings()
        if self.automation_thread and self.automation_thread.is_alive():
            self.automation_thread.stop()
            self.automation_thread.join(timeout=1)
        event.accept()

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    exit_code = app.exec_()
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
