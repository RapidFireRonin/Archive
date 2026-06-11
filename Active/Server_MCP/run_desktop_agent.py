import subprocess
import sys
import time
import os
from threading import Thread

def launch_mcp_server():
    # Launch FastMCP server as a subprocess
    server_py = os.path.join(os.path.dirname(__file__), "server.py")
    proc = subprocess.Popen([
        sys.executable, server_py
    ])
    return proc

def wait_for_server(port=8050, timeout=15):
    import socket
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=2):
                return True
        except Exception:
            time.sleep(0.5)
    return False

def launch_pyqt_app():
    import requests
    from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QLabel
    from PyQt5.QtCore import Qt
    import sys

    class MCPClientWindow(QWidget):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("MCP Desktop Agent")
            self.setGeometry(100, 100, 350, 160)
            layout = QVBoxLayout()

            self.ping_button = QPushButton("Ping MCP Server")
            self.ping_button.clicked.connect(self.ping_server)
            layout.addWidget(self.ping_button)

            self.result_label = QLabel("Click 'Ping MCP Server' to test.")
            self.result_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(self.result_label)

            self.setLayout(layout)

        def ping_server(self):
            try:
                # Updated endpoint to /tools/ping
                resp = requests.post("http://127.0.0.1:8050/tools/ping")
                if resp.ok:
                    self.result_label.setText(f"Ping result: {resp.text}")
                else:
                    self.result_label.setText(f"Ping failed: {resp.status_code}")
            except Exception as e:
                self.result_label.setText(f"Ping error: {e}")

    app = QApplication(sys.argv)
    win = MCPClientWindow()
    win.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    # Start MCP server in the background
    server_proc = launch_mcp_server()
    if wait_for_server(port=8050):
        launch_pyqt_app()
    else:
        print("Error: MCP server did not start in time.")
        server_proc.terminate()
