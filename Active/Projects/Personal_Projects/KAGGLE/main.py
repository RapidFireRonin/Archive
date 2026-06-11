# main.py

import sys
import logging
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QStackedLayout
from ui_components import NavigationBar, ContentEditor

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    filename="app_debug.log",
    filemode="w",
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Content Creation Tool")
        self.setGeometry(100, 100, 1200, 800)
        self.setStyleSheet(open('styles.qss').read())  # Uncomment if you have a stylesheet

        self.init_ui()

    def init_ui(self):
        # Create navigation bar and content editor
        self.nav_bar = NavigationBar(self)
        self.content_editor = ContentEditor(self)

        # Create main layout
        self.layout = QVBoxLayout(self)

        # Add the navigation bar
        self.layout.addWidget(self.nav_bar)

        # Stack the main content widget
        self.content_layout = QStackedLayout()
        self.layout.addLayout(self.content_layout)

        # Add the content editor to the stacked layout
        self.content_layout.addWidget(self.content_editor)

        # Set initial view
        self.content_layout.setCurrentWidget(self.content_editor)

        # Connect navigation signals
        self.nav_bar.editor_btn.clicked.connect(lambda: self.content_layout.setCurrentWidget(self.content_editor))

    def display_content_editor(self):
        self.content_layout.setCurrentWidget(self.content_editor)

if __name__ == '__main__':
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
