import sys
import time
import json
import os
from PyQt5.QtWidgets import QApplication, QMainWindow, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QLabel, QCheckBox, QFileDialog
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QKeyEvent
import pyautogui
import keyboard
import mouse

class AutomationTool(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Comprehensive Automation Tool")
        self.setGeometry(100, 100, 400, 200)

        self.recording = False
        self.playing = False
        self.actions = []
        self.screenshot_enabled = False
        self.screenshot_timer = QTimer(self)
        self.screenshot_timer.timeout.connect(self.take_screenshot)

        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Record and Play buttons
        button_layout = QHBoxLayout()
        self.record_button = QPushButton("Record")
        self.play_button = QPushButton("Play")
        self.save_button = QPushButton("Save")
        self.load_button = QPushButton("Load")
        self.record_button.clicked.connect(self.toggle_record)
        self.play_button.clicked.connect(self.play_actions)
        self.save_button.clicked.connect(self.save_actions)
        self.load_button.clicked.connect(self.load_actions)
        button_layout.addWidget(self.record_button)
        button_layout.addWidget(self.play_button)
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.load_button)
        main_layout.addLayout(button_layout)

        # Screenshot toggle
        self.screenshot_checkbox = QCheckBox("Enable Screenshots (every 3 seconds)")
        self.screenshot_checkbox.stateChanged.connect(self.toggle_screenshots)
        main_layout.addWidget(self.screenshot_checkbox)

        # Status label
        self.status_label = QLabel("Ready")
        main_layout.addWidget(self.status_label)

    def toggle_record(self):
        self.recording = not self.recording
        if self.recording:
            self.record_button.setText("Stop Recording")
            self.status_label.setText("Recording...")
            self.actions = []
            self.start_time = time.time()
            keyboard.hook(self.on_key_event)
            mouse.hook(self.on_mouse_event)
            if self.screenshot_enabled:
                self.screenshot_timer.start(3000)  # 3000 ms = 3 seconds
        else:
            self.record_button.setText("Record")
            self.status_label.setText("Recording stopped")
            keyboard.unhook_all()
            mouse.unhook_all()
            self.screenshot_timer.stop()

    def play_actions(self):
        if not self.playing:
            self.playing = True
            self.play_button.setText("Stop Playing")
            self.status_label.setText("Playing...")
            self.play_index = 0
            self.play_start_time = time.time()
            QTimer.singleShot(0, self.play_next_action)
        else:
            self.playing = False
            self.play_button.setText("Play")
            self.status_label.setText("Playback stopped")

    def play_next_action(self):
        if not self.playing or self.play_index >= len(self.actions):
            self.playing = False
            self.play_button.setText("Play")
            self.status_label.setText("Playback finished")
            return

        current_time = time.time() - self.play_start_time
        while self.play_index < len(self.actions) and self.actions[self.play_index]['time'] <= current_time:
            self.execute_action(self.actions[self.play_index])
            self.play_index += 1

        if self.play_index < len(self.actions):
            next_action_time = self.actions[self.play_index]['time'] - current_time
            QTimer.singleShot(int(next_action_time * 1000), self.play_next_action)
        else:
            self.playing = False
            self.play_button.setText("Play")
            self.status_label.setText("Playback finished")

    def execute_action(self, action):
        if action['type'] == 'move':
            pyautogui.moveTo(action['x'], action['y'], duration=0)
        elif action['type'] == 'click':
            pyautogui.click(action['x'], action['y'], button=action['button'])
        elif action['type'] == 'scroll':
            pyautogui.scroll(action['amount'])
        elif action['type'] == 'key':
            if action['event_type'] == 'down':
                pyautogui.keyDown(action['key'])
            else:
                pyautogui.keyUp(action['key'])

    def on_mouse_event(self, event):
        if self.recording:
            if isinstance(event, mouse.MoveEvent):
                self.actions.append({
                    'type': 'move',
                    'x': event.x,
                    'y': event.y,
                    'time': time.time() - self.start_time
                })
            elif isinstance(event, mouse.ButtonEvent):
                if event.event_type == 'down':
                    self.actions.append({
                        'type': 'click',
                        'x': event.x,
                        'y': event.y,
                        'button': event.button,
                        'time': time.time() - self.start_time
                    })
            elif isinstance(event, mouse.WheelEvent):
                self.actions.append({
                    'type': 'scroll',
                    'amount': event.delta,
                    'time': time.time() - self.start_time
                })

    def on_key_event(self, e):
        if self.recording:
            self.actions.append({
                'type': 'key',
                'key': e.name,
                'event_type': e.event_type,
                'time': time.time() - self.start_time
            })

    def save_actions(self):
        file_name, _ = QFileDialog.getSaveFileName(self, "Save Actions", "", "JSON Files (*.json)")
        if file_name:
            with open(file_name, 'w') as f:
                json.dump(self.actions, f)
            self.status_label.setText(f"Actions saved to {file_name}")

    def load_actions(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Load Actions", "", "JSON Files (*.json)")
        if file_name:
            with open(file_name, 'r') as f:
                self.actions = json.load(f)
            self.status_label.setText(f"Actions loaded from {file_name}")

    def toggle_screenshots(self, state):
        self.screenshot_enabled = state == Qt.Checked

    def take_screenshot(self):
        if self.recording and self.screenshot_enabled:
            screenshot = pyautogui.screenshot()
            timestamp = time.strftime("%Y%m%d-%H%M%S")
            filename = f"C:\\Users\\Garrett\\Desktop\\Screenshots\\screenshot_{timestamp}.png"
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            screenshot.save(filename)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    tool = AutomationTool()
    tool.show()
    sys.exit(app.exec_())