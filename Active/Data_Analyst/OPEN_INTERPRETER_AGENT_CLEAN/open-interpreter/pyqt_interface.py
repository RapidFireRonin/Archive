import sys
from PyQt5 import QtWidgets, QtCore
from interpreter import interpreter  # Assumes interpreter.chat() is available.

def safe_interpreter_chat(msg):
    """
    Wraps interpreter.chat() so that if it tries to start a new event loop,
    that call is suppressed.
    """
    # Save the original exec_ method
    original_exec = QtCore.QCoreApplication.exec_
    
    # Define a dummy exec_ that does nothing (or returns immediately)
    def dummy_exec():
        return 0  # or simply return, depending on what interpreter.chat() expects
    
    # Temporarily patch QCoreApplication.exec_ so that any internal event loop start is ignored.
    QtCore.QCoreApplication.exec_ = dummy_exec
    try:
        result = interpreter.chat(msg)
    except Exception as e:
        result = f"Error: {str(e)}"
    finally:
        # Restore the original exec_ method.
        QtCore.QCoreApplication.exec_ = original_exec
    return result

class ChatWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Chat with Interpreter")
        self.setGeometry(100, 100, 600, 400)

        # Main widget and layout
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)
        layout = QtWidgets.QVBoxLayout(central_widget)

        # Chat display area
        self.text_display = QtWidgets.QTextEdit()
        self.text_display.setReadOnly(True)
        layout.addWidget(self.text_display)

        # Input line for user messages
        self.input_line = QtWidgets.QLineEdit()
        layout.addWidget(self.input_line)
        self.input_line.returnPressed.connect(self.send_message)

        # Send button
        send_button = QtWidgets.QPushButton("Send")
        send_button.clicked.connect(self.send_message)
        layout.addWidget(send_button)

    def append_chat(self, sender, message):
        self.text_display.append(f"<b>{sender}:</b> {message}")

    def send_message(self):
        user_message = self.input_line.text().strip()
        if not user_message:
            return
        self.append_chat("User", user_message)
        try:
            result = safe_interpreter_chat(user_message)
            # If result is a list, join it into a string.
            if isinstance(result, list):
                result = "\n".join(str(item) for item in result)
            elif result is None:
                result = ""
            response = result.strip() or "Command executed."
        except Exception as e:
            response = f"Error: {str(e)}"
        self.append_chat("Interpreter", response)
        self.input_line.clear()

def main():
    app = QtWidgets.QApplication(sys.argv)
    window = ChatWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
