import sys
import re
from pynput.mouse import Controller
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QGridLayout, QLineEdit,
    QLabel, QSlider, QHBoxLayout, QShortcut
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QKeySequence

class AdvancedMouseControlApp(QWidget):
    def __init__(self):
        super().__init__()
        self.speed_interval = 10  # Default speed: interval in milliseconds
        self.current_speed = 0.1  # Default speed: fraction of the distance moved per step
        self.mouse = Controller()
        self.current_position = self.mouse.position
        self.target_position = self.current_position
        self.logging_enabled = True
        self.timer = QTimer()
        self.timer.timeout.connect(self.continuous_move)
        self.sequence_commands = []
        self.initUI()
        self.init_shortcuts()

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

        # Create sliders for speed adjustment
        self.speed_slider = QSlider(Qt.Horizontal, self)
        self.speed_slider.setMinimum(1)
        self.speed_slider.setMaximum(100)
        self.speed_slider.setValue(int(self.current_speed * 100))
        self.speed_slider.valueChanged.connect(self.adjust_speed)

        # Create a text box and a button to execute patterns
        self.command_input = QLineEdit(self)
        self.execute_command_button = QPushButton('Execute Command', self)
        self.execute_command_button.clicked.connect(self.start_command_execution)

        # Create a label for command examples
        self.command_label = QLabel(
            "Example commands:\n"
            "left(30), down(20), right(40), up(10), left(25), down(15), right(35), up(20), left(10), down(30)"
        )

        # Create layouts
        control_layout = QGridLayout()
        control_layout.addWidget(self.up_button, 0, 1)
        control_layout.addWidget(self.left_button, 1, 0)
        control_layout.addWidget(self.right_button, 1, 2)
        control_layout.addWidget(self.down_button, 2, 1)

        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel('Speed:'))
        speed_layout.addWidget(self.speed_slider)

        command_layout = QVBoxLayout()
        command_layout.addWidget(QLabel('Command:'))
        command_layout.addWidget(self.command_input)
        command_layout.addWidget(self.execute_command_button)
        command_layout.addWidget(self.command_label)

        main_layout = QVBoxLayout()
        main_layout.addLayout(control_layout)
        main_layout.addLayout(speed_layout)
        main_layout.addLayout(command_layout)

        self.setLayout(main_layout)
        self.setWindowTitle('Advanced Mouse Control App')
        self.show()

    def init_shortcuts(self):
        QShortcut(QKeySequence("W"), self).activated.connect(lambda: self.start_continuous_move('up'))
        QShortcut(QKeySequence("A"), self).activated.connect(lambda: self.start_continuous_move('left'))
        QShortcut(QKeySequence("S"), self).activated.connect(lambda: self.start_continuous_move('down'))
        QShortcut(QKeySequence("D"), self).activated.connect(lambda: self.start_continuous_move('right'))

        self.keyReleaseEvent = self.key_release_event

    def key_release_event(self, event):
        if event.key() in [Qt.Key_W, Qt.Key_A, Qt.Key_S, Qt.Key_D]:
            self.stop_continuous_move()

    def log(self, message):
        if self.logging_enabled:
            print(message)

    def adjust_speed(self, value):
        self.current_speed = value / 100.0
        self.log(f'Speed adjusted to {self.current_speed}')

    def parse_command(self, command):
        match = re.match(r"(up|down|left|right)\((\d+)\)", command)
        if not match:
            raise ValueError("Invalid command format")
        direction = match.group(1)
        distance = int(match.group(2))
        return direction, distance

    def start_command_execution(self):
        command_string = self.command_input.text()
        self.sequence_commands = [self.parse_command(cmd.strip()) for cmd in command_string.split(',')]
        self.execute_next_command()

    def execute_next_command(self):
        if self.sequence_commands:
            direction, distance = self.sequence_commands.pop(0)
            self.set_target_position(direction, distance)
            self.timer.start(self.speed_interval)  # Start the timer for the next command
        else:
            self.log("Command sequence completed")
            self.timer.stop()

    def set_target_position(self, direction, distance):
        self.current_position = self.mouse.position
        x, y = self.current_position

        if direction == 'up':
            self.target_position = (x, y - distance)
        elif direction == 'down':
            self.target_position = (x, y + distance)
        elif direction == 'left':
            self.target_position = (x - distance, y)
        elif direction == 'right':
            self.target_position = (x + distance, y)

        self.log(f'Setting target position to {self.target_position}')

    def continuous_move(self):
        x, y = self.mouse.position
        target_x, target_y = self.target_position
        dx = target_x - x
        dy = target_y - y

        if abs(dx) < 1 and abs(dy) < 1:
            self.mouse.position = self.target_position
            self.log(f'Movement to {self.target_position} completed')
            self.timer.stop()
            self.execute_next_command()  # Immediately start the next command
        else:
            step_x = dx * self.current_speed
            step_y = dy * self.current_speed
            self.mouse.move(step_x, step_y)
            self.current_position = (x + step_x, y + step_y)
            self.log(f'Moving to {self.current_position}, Target: {self.target_position}')

    def start_continuous_move(self, direction):
        self.stop_continuous_move()
        self.set_target_position(direction, 1000)  # Move continuously in one direction
        self.timer.start(self.speed_interval)

    def stop_continuous_move(self):
        self.timer.stop()

def main():
    app = QApplication(sys.argv)
    ex = AdvancedMouseControlApp()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
