# gamepad_controller.py

import sys
import json
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QDialog,
    QGridLayout, QComboBox, QLineEdit, QLabel, QMessageBox
)
from PyQt5.QtCore import QTimer
import pygame
from pynput.mouse import Controller as MouseController, Button
from pynput.keyboard import Controller as KeyboardController, Key

class RemapWindow(QDialog):
    def __init__(self, parent=None, current_mappings=None):
        super().__init__(parent)
        self.setWindowTitle('Remap Gamepad Buttons')
        self.layout = QGridLayout()
        self.setLayout(self.layout)
        self.current_mappings = current_mappings or {}
        self.setup_ui()

    def setup_ui(self):
        # Define possible action types
        self.action_types = ['Keyboard', 'Mouse']

        # Define possible mouse actions
        self.mouse_actions = ['left_click', 'right_click', 'middle_click']

        # Define possible keyboard keys (extend this list as needed)
        self.keyboard_keys = [
            'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm',
            'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z',
            'ctrl', 'shift', 'alt', 'esc', 'enter', 'space', 'tab', 'backspace',
            'up', 'down', 'left', 'right'
        ]

        # Gamepad buttons to map (excluding axes)
        self.gamepad_buttons = [f'Button {i}' for i in range(10)]  # Adjust range as needed

        # Headers
        self.layout.addWidget(QLabel('Gamepad Button'), 0, 0)
        self.layout.addWidget(QLabel('Action Type'), 0, 1)
        self.layout.addWidget(QLabel('Action'), 0, 2)

        self.mapping_widgets = {}

        for i, button in enumerate(self.gamepad_buttons, start=1):
            row = i
            label = QLabel(button)
            self.layout.addWidget(label, row, 0)

            # Action Type ComboBox
            action_type = QComboBox()
            action_type.addItems(self.action_types)
            self.layout.addWidget(action_type, row, 1)

            # Action Key/Mice Action LineEdit or ComboBox based on Action Type
            action_input = QLineEdit()
            action_input.setPlaceholderText('Enter Key (e.g., a, ctrl) or Mouse Action (left_click)')
            self.layout.addWidget(action_input, row, 2)

            # Load current mapping if exists
            button_index = str(i-1)  # Assuming button indices start at 0
            if button_index in self.current_mappings:
                mapping = self.current_mappings[button_index]
                action_type.setCurrentText(mapping['type'])
                action_input.setText(mapping['key'])

            self.mapping_widgets[button_index] = {'type': action_type, 'key': action_input}

        # Save Button
        save_button = QPushButton('Save Mappings', self)
        save_button.clicked.connect(self.save_mappings)
        self.layout.addWidget(save_button, len(self.gamepad_buttons) + 1, 0, 1, 3)

    def save_mappings(self):
        new_mappings = {}
        for button, widgets in self.mapping_widgets.items():
            action_type = widgets['type'].currentText()
            action_key = widgets['key'].text().strip()

            if action_key:  # Only save if action is defined
                # Validate action_key based on action_type
                if action_type == 'Keyboard':
                    if action_key.lower() not in [
                        'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm',
                        'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z',
                        'ctrl', 'shift', 'alt', 'esc', 'enter', 'space', 'tab', 'backspace',
                        'up', 'down', 'left', 'right'
                    ]:
                        QMessageBox.warning(self, 'Invalid Key',
                                            f"Invalid keyboard key for {self.gamepad_buttons[int(button)]}: {action_key}")
                        return
                elif action_type == 'Mouse':
                    if action_key.lower() not in self.mouse_actions:
                        QMessageBox.warning(self, 'Invalid Mouse Action',
                                            f"Invalid mouse action for {self.gamepad_buttons[int(button)]}: {action_key}")
                        return

                new_mappings[button] = {
                    'type': action_type,
                    'key': action_key.lower()
                }

        self.parent().mappings = new_mappings
        self.parent().save_mappings()
        QMessageBox.information(self, 'Success', 'Mappings saved successfully!')
        self.close()

class GamepadController(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

        self.mouse = MouseController()
        self.keyboard = KeyboardController()

        pygame.init()
        pygame.joystick.init()
        self.joystick = None

        # Mouse movement parameters
        self.deadzone = 0.2           # Joystick deadzone to prevent drift
        self.mouse_sensitivity = 20   # Adjust for natural movement
        self.max_mouse_speed = 30     # Cap the maximum mouse movement speed

        self.timer = QTimer()
        self.timer.timeout.connect(self.map_gamepad)
        self.running = False

        # Load mappings
        self.mappings = self.load_mappings()

    def initUI(self):
        self.setWindowTitle('Gamepad Mouse and Keyboard Controller')
        layout = QVBoxLayout()

        # Start Mapping Button
        self.start_button = QPushButton('Start Mapping', self)
        self.start_button.clicked.connect(self.start_mapping)
        layout.addWidget(self.start_button)

        # Stop Mapping Button
        self.stop_button = QPushButton('Stop Mapping', self)
        self.stop_button.clicked.connect(self.stop_mapping)
        layout.addWidget(self.stop_button)

        # Remap Button
        self.remap_button = QPushButton('Remap', self)
        self.remap_button.clicked.connect(self.open_remap_window)
        layout.addWidget(self.remap_button)

        self.setLayout(layout)
        self.show()

    def load_mappings(self):
        try:
            with open('mappings.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            # Default mappings
            default_mappings = {
                "0": {"type": "Mouse", "key": "right_click"},
                "1": {"type": "Mouse", "key": "left_click"},
                "2": {"type": "Keyboard", "key": "f"},
                "3": {"type": "Keyboard", "key": "q"},
                "4": {"type": "Keyboard", "key": "shift"},
                "5": {"type": "Keyboard", "key": "ctrl"},
                "6": {"type": "Keyboard", "key": "esc"},
                "7": {"type": "Keyboard", "key": "enter"},
                "8": {"type": "Keyboard", "key": "c"},
                "9": {"type": "Keyboard", "key": "v"}
            }
            with open('mappings.json', 'w') as f:
                json.dump(default_mappings, f, indent=4)
            return default_mappings

    def save_mappings(self):
        with open('mappings.json', 'w') as f:
            json.dump(self.mappings, f, indent=4)

    def open_remap_window(self):
        if not self.running:
            QMessageBox.warning(self, 'Warning', 'Start mapping before remapping buttons.')
            return
        remap_window = RemapWindow(self, self.mappings)
        remap_window.exec_()

    def start_mapping(self):
        if not self.running:
            if pygame.joystick.get_count() == 0:
                QMessageBox.critical(self, 'Error', "No gamepad detected.")
                return

            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            print(f"Connected to gamepad: {self.joystick.get_name()}")

            self.running = True
            self.timer.start(16)  # Approximately 60 times per second
            print("Mapping started.")

    def stop_mapping(self):
        if self.running:
            self.timer.stop()
            self.running = False
            print("Mapping stopped.")

    def map_gamepad(self):
        for event in pygame.event.get():
            if event.type == pygame.JOYBUTTONDOWN:
                self.handle_button_press(event.button)
            elif event.type == pygame.JOYBUTTONUP:
                self.handle_button_release(event.button)
            elif event.type == pygame.JOYHATMOTION:
                self.handle_hat_motion(event.hat, event.value)

        self.handle_axis_motion()

    def handle_button_press(self, button):
        print(f"Button pressed: {button}")
        mapping = self.mappings.get(str(button))
        if mapping:
            action_type = mapping['type']
            action_key = mapping['key']
            self.execute_action(action_type, action_key)

    def handle_button_release(self, button):
        print(f"Button released: {button}")
        mapping = self.mappings.get(str(button))
        if mapping:
            action_type = mapping['type']
            action_key = mapping['key']
            self.release_action(action_type, action_key)

    def execute_action(self, action_type, action_key):
        if action_type == 'Mouse':
            if action_key == 'left_click':
                self.mouse.press(Button.left)
            elif action_key == 'right_click':
                self.mouse.press(Button.right)
            elif action_key == 'middle_click':
                self.mouse.press(Button.middle)
            # Add more mouse actions as needed
        elif action_type == 'Keyboard':
            # Handle special keys
            special_keys = {
                'ctrl': Key.ctrl,
                'shift': Key.shift,
                'alt': Key.alt,
                'esc': Key.esc,
                'enter': Key.enter,
                'space': Key.space,
                'tab': Key.tab,
                'backspace': Key.backspace,
                'up': Key.up,
                'down': Key.down,
                'left': Key.left,
                'right': Key.right
                # Add more special keys as needed
            }
            key = special_keys.get(action_key.lower(), action_key)
            self.keyboard.press(key)

    def release_action(self, action_type, action_key):
        if action_type == 'Mouse':
            if action_key == 'left_click':
                self.mouse.release(Button.left)
            elif action_key == 'right_click':
                self.mouse.release(Button.right)
            elif action_key == 'middle_click':
                self.mouse.release(Button.middle)
            # Add more mouse actions as needed
        elif action_type == 'Keyboard':
            # Handle special keys
            special_keys = {
                'ctrl': Key.ctrl,
                'shift': Key.shift,
                'alt': Key.alt,
                'esc': Key.esc,
                'enter': Key.enter,
                'space': Key.space,
                'tab': Key.tab,
                'backspace': Key.backspace,
                'up': Key.up,
                'down': Key.down,
                'left': Key.left,
                'right': Key.right
                # Add more special keys as needed
            }
            key = special_keys.get(action_key.lower(), action_key)
            self.keyboard.release(key)

    def handle_axis_motion(self):
        # Get the joystick axes for left stick
        axis_x = self.joystick.get_axis(0)  # Left stick horizontal
        axis_y = self.joystick.get_axis(1)  # Left stick vertical

        # Apply deadzone
        if abs(axis_x) < self.deadzone:
            axis_x = 0
        if abs(axis_y) < self.deadzone:
            axis_y = 0

        # Calculate mouse movement
        dx = axis_x * self.mouse_sensitivity
        dy = axis_y * self.mouse_sensitivity  # Invert axis_y to fix up/down inversion

        # Cap the mouse speed
        dx = max(min(dx, self.max_mouse_speed), -self.max_mouse_speed)
        dy = max(min(dy, self.max_mouse_speed), -self.max_mouse_speed)

        # Move the mouse if there is significant movement
        if dx != 0 or dy != 0:
            self.mouse.move(dx, dy)

    def handle_hat_motion(self, hat, value):
        # Handle D-Pad (Hat) input if needed
        print(f"Hat {hat} moved to {value}")
        # Map D-Pad directions to keyboard keys
        if value == (0, 1):  # Up
            self.keyboard.press('w')
        elif value == (0, -1):  # Down
            self.keyboard.press('s')
        elif value == (-1, 0):  # Left
            self.keyboard.press('a')
        elif value == (1, 0):  # Right
            self.keyboard.press('d')
        elif value == (0, 0):  # Center (release)
            self.keyboard.release('w')
            self.keyboard.release('a')
            self.keyboard.release('s')
            self.keyboard.release('d')

    def closeEvent(self, event):
        self.stop_mapping()
        pygame.quit()
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = GamepadController()
    sys.exit(app.exec_())
