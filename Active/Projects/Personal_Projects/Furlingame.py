import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QTextEdit, QVBoxLayout, QWidget, QLineEdit, QAction, qApp
from PyQt5.QtGui import QFont, QTextCursor, QIcon
from PyQt5.QtCore import Qt

from mechanics import Game

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.history = []
        self.history_index = -1
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle('Epic Text-Based RPG')
        self.setGeometry(100, 100, 800, 600)
        self.setWindowIcon(QIcon('game_icon.png'))  # Ensure you have an icon file

        # Set up layout and central widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Text display setup for game output
        self.text_display = QTextEdit()
        self.text_display.setReadOnly(True)
        self.text_display.setFont(QFont('Consolas', 12))
        self.text_display.setStyleSheet("background-color: #282a36; color: #f8f8f2;")
        layout.addWidget(self.text_display)

        # Text input setup for player commands
        self.text_input = QLineEdit()
        self.text_input.setFont(QFont('Consolas', 12))
        self.text_input.setStyleSheet("background-color: #44475a; color: #f8f8f2;")
        self.text_input.setPlaceholderText("Type your command here and press enter...")
        self.text_input.returnPressed.connect(self.process_player_input)
        self.text_input.installEventFilter(self)
        layout.addWidget(self.text_input)

        # Create the menu
        self.create_menu()

        # Start the game
        self.start_game()

    def create_menu(self):
        main_menu = self.menuBar()
        file_menu = main_menu.addMenu('File')

        exit_action = QAction('Exit', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(qApp.quit)
        file_menu.addAction(exit_action)

        # Accessibility features
        increase_font_action = QAction('Increase Font', self)
        increase_font_action.triggered.connect(lambda: self.adjust_font_size(1))
        file_menu.addAction(increase_font_action)

        decrease_font_action = QAction('Decrease Font', self)
        decrease_font_action.triggered.connect(lambda: self.adjust_font_size(-1))
        file_menu.addAction(decrease_font_action)

    def adjust_font_size(self, adjustment):
        font = self.text_display.font()
        new_size = max(8, font.pointSize() + adjustment)
        font.setPointSize(new_size)
        self.text_display.setFont(font)
        self.text_input.setFont(font)

    def start_game(self):
        # Create a game instance with the output callback
        self.game = Game(output_callback=self.append_text)
        self.game.start()

    def append_text(self, text):
        self.text_display.moveCursor(QTextCursor.End)
        self.text_display.append(text)

    def process_player_input(self):
        user_input = self.text_input.text()
        self.history.append(user_input)
        self.history_index = len(self.history)
        self.game.process_input(user_input)
        self.text_input.clear()

    
if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = MainWindow()
    ex.show()
    sys.exit(app.exec_())
