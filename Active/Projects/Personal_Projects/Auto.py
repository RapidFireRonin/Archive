import sys
import time
import json
import os
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QCheckBox, QLabel, QTableWidget, QTableWidgetItem, QToolTip, QMessageBox, QTextEdit
from PyQt5.QtCore import QThread, pyqtSignal, Qt
import pyautogui
from pynput import mouse, keyboard

class MacroRecorder(QThread):
    recording_signal = pyqtSignal(str)

    def __init__(self, record_mouse=True, record_keyboard=True):
        super().__init__()
        self.record_mouse = record_mouse
        self.record_keyboard = record_keyboard
        self.recording = False
        self.actions = []
        self.last_mouse_position = None
        self.mouse_move_threshold = 10  # Only record if the mouse moves more than 10 pixels

    def run(self):
        self.recording = True
        self.actions = []
        start_time = time.time()

        if self.record_mouse:
            self.start_mouse_recording(start_time)

        if self.record_keyboard:
            self.start_keyboard_recording(start_time)

        while self.recording:
            time.sleep(0.01)

    def stop(self):
        self.recording = False

    def start_mouse_recording(self, start_time):
        def on_click(x, y, button, pressed):
            if self.recording:
                action = {
                    "time": time.time() - start_time,
                    "type": "mouse_click",
                    "button": str(button),
                    "pressed": pressed,
                    "position": (x, y)
                }
                self.actions.append(action)

        def on_move(x, y):
            if self.recording:
                if self.last_mouse_position is None or ((x - self.last_mouse_position[0]) ** 2 + (y - self.last_mouse_position[1]) ** 2) ** 0.5 > self.mouse_move_threshold:
                    self.last_mouse_position = (x, y)
                    action = {
                        "time": time.time() - start_time,
                        "type": "mouse_move",
                        "position": (x, y)
                    }
                    self.actions.append(action)

        def on_scroll(x, y, dx, dy):
            if self.recording:
                action = {
                    "time": time.time() - start_time,
                    "type": "mouse_scroll",
                    "position": (x, y),
                    "dx": dx,
                    "dy": dy
                }
                self.actions.append(action)

        self.mouse_listener = mouse.Listener(on_click=on_click, on_move=on_move, on_scroll=on_scroll)
        self.mouse_listener.start()

    def start_keyboard_recording(self, start_time):
        def on_press(key):
            if self.recording:
                try:
                    action = {
                        "time": time.time() - start_time,
                        "type": "keyboard_press",
                        "key": key.char
                    }
                except AttributeError:
                    action = {
                        "time": time.time() - start_time,
                        "type": "keyboard_press",
                        "key": str(key)
                    }
                self.actions.append(action)

        def on_release(key):
            if self.recording:
                try:
                    action = {
                        "time": time.time() - start_time,
                        "type": "keyboard_release",
                        "key": key.char
                    }
                except AttributeError:
                    action = {
                        "time": time.time() - start_time,
                        "type": "keyboard_release",
                        "key": str(key)
                    }
                self.actions.append(action)

        self.keyboard_listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        self.keyboard_listener.start()

class MacroPlayer(QThread):
    stop_signal = pyqtSignal()

    def __init__(self, actions):
        super().__init__()
        self.actions = actions
        self.playing = True
        self.stop_signal.connect(self.stop_playing)

    def run(self):
        start_time = time.time()
        for action in self.actions:
            if not self.playing:
                break
            wait_time = action["time"] - (time.time() - start_time)
            if wait_time > 0:
                time.sleep(wait_time)
            if not self.playing:
                break
            if action["type"] == "mouse_click":
                x, y = action["position"]
                if action["pressed"]:
                    pyautogui.mouseDown(x=x, y=y, button=action["button"].split('.')[1])
                else:
                    pyautogui.mouseUp(x=x, y=y, button=action["button"].split('.')[1])
            elif action["type"] == "mouse_move":
                x, y = action["position"]
                pyautogui.moveTo(x, y)
            elif action["type"] == "mouse_scroll":
                x, y, dx, dy = action["position"][0], action["position"][1], action["dx"], action["dy"]
                pyautogui.scroll(dy, x, y)
            elif action["type"] == "keyboard_press":
                pyautogui.keyDown(action["key"])
            elif action["type"] == "keyboard_release":
                pyautogui.keyUp(action["key"])

    def stop_playing(self):
        self.playing = False

class MacroToolAPI:
    def __init__(self, macro_tool_ui):
        self.macro_tool_ui = macro_tool_ui

    def start_recording(self):
        self.macro_tool_ui.start_recording()

    def stop_recording(self):
        self.macro_tool_ui.stop_recording()

    def play_macro(self, macro_name=None):
        self.macro_tool_ui.play_macro(macro_name)

    def delete_macro(self, macro_name=None):
        self.macro_tool_ui.delete_macro(macro_name)

    def list_macros(self):
        return os.listdir('macros')

    def get_macro_actions(self, macro_name):
        with open(f'macros/{macro_name}', 'r') as f:
            actions = json.load(f)
        return actions

class ScriptingInterface(QWidget):
    def __init__(self, api):
        super().__init__()
        self.api = api
        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()

        self.script_editor = QTextEdit()
        layout.addWidget(QLabel("Script Editor:"))
        layout.addWidget(self.script_editor)

        self.execute_button = QPushButton("Execute Script")
        self.execute_button.clicked.connect(self.execute_script)
        layout.addWidget(self.execute_button)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(QLabel("Output:"))
        layout.addWidget(self.output)

        self.setLayout(layout)
        self.setWindowTitle('Scripting Interface')

    def execute_script(self):
        script = self.script_editor.toPlainText()
        try:
            exec(script, {'api': self.api, 'print': self.print_output, 'time': time})
        except Exception as e:
            self.print_output(f"Error: {e}")

    def print_output(self, *args):
        message = ' '.join(map(str, args))
        self.output.append(message)

class MacroToolUI(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.load_macros()
        self.recorder = None
        self.player = None

        # Initialize API for scripting interface
        self.api = MacroToolAPI(self)
        self.scripting_interface = ScriptingInterface(self.api)

    def initUI(self):
        main_layout = QVBoxLayout()

        # Checkboxes for mouse and keyboard recording
        self.mouse_checkbox = QCheckBox("Record Mouse")
        self.mouse_checkbox.setChecked(True)
        self.keyboard_checkbox = QCheckBox("Record Keyboard")
        self.keyboard_checkbox.setChecked(True)

        main_layout.addWidget(self.mouse_checkbox)
        main_layout.addWidget(self.keyboard_checkbox)

        # Buttons for recording and playing back
        self.record_button = QPushButton('Start Recording (1)')
        self.record_button.clicked.connect(self.start_recording)
        self.stop_button = QPushButton('Stop Recording (2)')
        self.stop_button.clicked.connect(self.stop_recording)
        self.play_button = QPushButton('Play Macro (3)')
        self.play_button.clicked.connect(self.play_macro)
        self.delete_button = QPushButton('Delete Macro')
        self.delete_button.clicked.connect(self.delete_macro)
        self.scripting_button = QPushButton('Open Scripting Interface')
        self.scripting_button.clicked.connect(self.open_scripting_interface)
        self.stop_playback_button = QPushButton('Stop Playback (4)')
        self.stop_playback_button.clicked.connect(self.stop_playback)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.record_button)
        button_layout.addWidget(self.stop_button)
        button_layout.addWidget(self.play_button)
        button_layout.addWidget(self.stop_playback_button)
        button_layout.addWidget(self.delete_button)
        button_layout.addWidget(self.scripting_button)
        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)

        # Tooltips
        QToolTip.setFont(QApplication.font())
        self.setToolTip('Keyboard Shortcuts:\n1: Start Recording\n2: Stop Recording\n3: Play Macro\n4: Stop Playback')

        # Dashboard section for saved macros
        self.macro_list = QTableWidget()
        self.macro_list.setColumnCount(1)
        self.macro_list.setHorizontalHeaderLabels(["Saved Macros"])
        main_layout.addWidget(QLabel("Dashboard:"))
        main_layout.addWidget(self.macro_list)

        # Set the window title and size
        self.setWindowTitle('Macro Tool')
        self.setGeometry(300, 300, 600, 400)

        # Keyboard shortcuts
        self.shortcut_map = {
            '1': self.start_recording,
            '2': self.stop_recording,
            '3': self.play_macro,
            '4': self.stop_playback
        }

    def open_scripting_interface(self):
        self.scripting_interface.show()

    def load_macros(self):
        self.macro_list.setRowCount(0)
        if os.path.exists('macros'):
            for i, filename in enumerate(os.listdir('macros')):
                self.macro_list.insertRow(i)
                self.macro_list.setItem(i, 0, QTableWidgetItem(filename))

    def start_recording(self):
        self.record_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.record_mouse = self.mouse_checkbox.isChecked()
        self.record_keyboard = self.keyboard_checkbox.isChecked()

        self.recorder = MacroRecorder(record_mouse=self.record_mouse, record_keyboard=self.record_keyboard)
        self.recorder.start()

    def stop_recording(self):
        if self.recorder:
            self.record_button.setEnabled(True)
            self.stop_button.setEnabled(False)
            self.recorder.stop()
            self.recorder.wait()

            macro_name = f"macro_{int(time.time())}.json"
            if not os.path.exists('macros'):
                os.makedirs('macros')
            with open(f'macros/{macro_name}', 'w') as f:
                json.dump(self.recorder.actions, f)

            self.load_macros()
            self.recorder = None

    def play_macro(self, macro_name=None):
        if not macro_name:
            selected_items = self.macro_list.selectedItems()
            if not selected_items:
                return
            macro_name = selected_items[0].text()

        with open(f'macros/{macro_name}', 'r') as f:
            actions = json.load(f)

        self.player = MacroPlayer(actions)
        self.player.start()

    def stop_playback(self):
        if self.player:
            self.player.stop_signal.emit()
            self.player = None

    def delete_macro(self, macro_name=None):
        if not macro_name:
            selected_items = self.macro_list.selectedItems()
            if not selected_items:
                QMessageBox.warning(self, 'Error', 'No macro selected to delete.')
                return
            macro_name = selected_items[0].text()

        os.remove(f'macros/{macro_name}')
        self.load_macros()

    def keyPressEvent(self, event):
        key = event.text()
        if key in self.shortcut_map:
            self.shortcut_map[key]()

def main():
    app = QApplication(sys.argv)
    macro_tool_ui = MacroToolUI()
    macro_tool_ui.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
