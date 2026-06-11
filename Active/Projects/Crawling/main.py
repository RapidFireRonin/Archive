import sys
import os
from PyQt5.QtWidgets import QApplication
from dotenv import load_dotenv

# Local Imports
from ui import MainWindow
from tool_manager import ensure_default_tools

def main():
    """Main function to set up and run the application."""
    # Load environment variables from .env file
    load_dotenv()
    print("Loaded .env file.")

    # Ensure the default tools file exists before starting the UI
    ensure_default_tools()
    print(f"Ensured default tools file exists.")

    app = QApplication(sys.argv)
    print("QApplication created.")

    # Set style if desired (example, Fusion)
    # app.setStyle('Fusion')

    window = MainWindow()
    print("MainWindow instance created.")
    window.show()
    print("MainWindow shown.")

    print("Starting application event loop...")
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
