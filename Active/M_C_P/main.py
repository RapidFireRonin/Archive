# main.py
import sys
import os
from colorama import init, Fore

# Initialize colorama
init()

# Add project root to Python path to allow imports like 'core.models'
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QTextCursor

from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow
from utils.config import get_openai_api_key

if __name__ == '__main__':
    # Check for API key early
    api_key = get_openai_api_key()
    if not api_key:
        print("--- --- --- --- ---")
        print(Fore.WHITE + "ERROR: OPENAI_API_KEY environment variable not set.")
        print(Fore.WHITE + "Please create a .env file in the project root with OPENAI_API_KEY=sk-...")
        print(Fore.WHITE + "Or set the environment variable directly.")
        print(Fore.WHITE + "Application cannot run without an API key.")
        print("--- --- --- --- ---")
        # In a GUI app, ideally show this in a message box before exiting
        # For simplicity here, we print and exit.
        sys.exit(1) # Exit if no key
    else:
         # Optionally mask the key partially if printing confirmation
         print(Fore.WHITE + f"OpenAI API Key found (starts with: {api_key[:5]}...).")

    app = QApplication(sys.argv)
    main_win = MainWindow()
    main_win.show()
    sys.exit(app.exec())
