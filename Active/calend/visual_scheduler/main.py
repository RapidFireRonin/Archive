#!/usr/bin/env python3
"""Main entry point for the Visual Scheduler application."""

import sys
from PyQt6.QtWidgets import QApplication
from visual_scheduler.gui.main_window import MainWindow


def main():
    """Main application entry point."""
    app = QApplication(sys.argv)
    app.setApplicationName("Visual Scheduler")
    app.setApplicationVersion("0.1.0")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()