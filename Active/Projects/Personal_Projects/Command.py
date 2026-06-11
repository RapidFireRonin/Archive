import sys
import pyautogui
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QVBoxLayout, QGridLayout, QLineEdit, QLabel
from PyQt5.QtCore import Qt, QTimer

class ControlApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.timer = QTimer()
        self.timer.timeout.connect(self.continuous_move)
        self.current_direction = None
        self.move_speed = 1  # Tiny increments for smoother movement
        self.increment_steps = 10  # Number of increments per timer event
        self.command_queue = []
        self.command_timer = QTimer()
        self.command_timer.timeout.connect(self.execute_next_command)

    def initUI(self):
        # Create directional buttons for mouse control
        self.up_button = QPushButton('↑', self)
        self.down_button = QPushButton('↓', self)
        self.left_button = QPushButton('←', self)
        self.right_button = QPushButton('→', self)

        # Connect buttons to mouse functions
        self.up_button.pressed.connect(lambda: self.start_continuous_move('up'))
        self.down_button.pressed.connect(lambda: self.start_continuous_move('down'))
        self.left_button.pressed.connect(lambda: self.start_continuous_move('left'))
        self.right_button.pressed.connect(lambda: self.start_continuous_move('right'))

        self.up_button.released.connect(self.stop_continuous_move)
        self.down_button.released.connect(self.stop_continuous_move)
        self.left_button.released.connect(self.stop_continuous_move)
        self.right_button.released.connect(self.stop_continuous_move)

        # Create a text box and a button to execute commands
        self.command_input = QLineEdit(self)
        self.execute_button = QPushButton('Execute', self)
        self.execute_button.clicked.connect(self.start_command_execution)

        # Create full keyboard buttons
        keys = [
            '1', '2', '3', '4', '5', '6', '7', '8', '9', '0',
            'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P',
            'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L',
            'Z', 'X', 'C', 'V', 'B', 'N', 'M', 'Space'
        ]

        self.key_buttons = {}

        # Layout setup for the keyboard
        keyboard_layout = QGridLayout()
        row, col = 0, 0
        for key in keys:
            button = QPushButton(key, self)
            button.pressed.connect(self.create_press_key_function(key.lower()))
            self.key_buttons[key.lower()] = button
            keyboard_layout.addWidget(button, row, col)
            col += 1
            if col > 9:  # Move to the next row after 10 keys
                row += 1
                col = 0

        # Add mouse control buttons to the layout
        control_layout = QGridLayout()
        control_layout.addWidget(self.up_button, 0, 1)
        control_layout.addWidget(self.left_button, 1, 0)
        control_layout.addWidget(self.right_button, 1, 2)
        control_layout.addWidget(self.down_button, 2, 1)

        main_layout = QVBoxLayout()
        main_layout.addWidget(QLabel('Command Input:'))
        main_layout.addWidget(self.command_input)
        main_layout.addWidget(self.execute_button)
        main_layout.addLayout(control_layout)
        main_layout.addLayout(keyboard_layout)

        self.setLayout(main_layout)
        
        self.setWindowTitle('Control App')
        self.show()

    def create_press_key_function(self, key):
        def press_key():
            if key == 'space':
                pyautogui.press('space')
            else:
                pyautogui.press(key)
        return press_key

    def move_mouse(self, direction):
        for _ in range(self.increment_steps):
            if direction == 'up':
                pyautogui.move(0, -self.move_speed)
            elif direction == 'down':
                pyautogui.move(0, self.move_speed)
            elif direction == 'left':
                pyautogui.move(-self.move_speed, 0)
            elif direction == 'right':
                pyautogui.move(self.move_speed, 0)

    def start_continuous_move(self, direction):
        self.current_direction = direction
        self.timer.start(1)  # Move every 1 ms for extremely smooth motion

    def stop_continuous_move(self):
        self.timer.stop()

    def continuous_move(self):
        if self.current_direction:
            self.move_mouse(self.current_direction)

    def press_arrow_key(self, direction):
        if direction == 'up':
            self.up_button.click()
        elif direction == 'down':
            self.down_button.click()
        elif direction == 'left':
            self.left_button.click()
        elif direction == 'right':
            self.right_button.click()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.start_command_execution()
        elif event.key() == Qt.Key_W:
            self.start_continuous_move('up')
        elif event.key() == Qt.Key_A:
            self.start_continuous_move('left')
        elif event.key() == Qt.Key_S:
            self.start_continuous_move('down')
        elif event.key() == Qt.Key_D:
            self.start_continuous_move('right')
        elif event.key() == Qt.Key_Up:
            self.start_continuous_move('up')
        elif event.key() == Qt.Key_Down:
            self.start_continuous_move('down')
        elif event.key() == Qt.Key_Left:
            self.start_continuous_move('left')
        elif event.key() == Qt.Key_Right:
            self.start_continuous_move('right')
        else:
            key_char = event.text().lower()
            if key_char in self.key_buttons:
                self.key_buttons[key_char].click()

    def keyReleaseEvent(self, event):
        if event.key() in [Qt.Key_W, Qt.Key_A, Qt.Key_S, Qt.Key_D, Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right]:
            self.stop_continuous_move()

    def start_command_execution(self):
        command_string = self.command_input.text()
        self.command_queue = [cmd.strip() for cmd in command_string.split(',')]
        self.execute_next_command()

    def execute_next_command(self):
        if self.command_queue:
            command = self.command_queue.pop(0)
            if command in self.key_buttons:
                self.key_buttons[command].click()
            elif command == ' ':
                self.key_buttons['space'].click()
            elif command == 'up':
                self.press_arrow_key('up')
            elif command == 'down':
                self.press_arrow_key('down')
            elif command == 'left':
                self.press_arrow_key('left')
            elif command == 'right':
                self.press_arrow_key('right')
            QApplication.processEvents()
            QTimer.singleShot(100, self.execute_next_command)  # Adjust delay for execution speed
        else:
            self.command_timer.stop()

def main():
    app = QApplication(sys.argv)
    ex = ControlApp()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
