import sys
import psutil
import platform
import subprocess
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QPushButton, QTextEdit
from PyQt5.QtCore import QTimer

def get_system_info():
    info = []
    info.append(f"Operating System: {platform.system()} {platform.release()}")
    info.append(f"CPU: {platform.processor()}")
    info.append(f"Total RAM: {round(psutil.virtual_memory().total / (1024**3), 2)} GB")
    info.append(f"Available RAM: {round(psutil.virtual_memory().available / (1024**3), 2)} GB")
    info.append(f"CPU Usage: {psutil.cpu_percent(interval=1)}%")
    info.append(f"Disk Usage: {psutil.disk_usage('/').percent}%")
    info.append(f"Paging File Usage: {psutil.swap_memory().percent}%")
    info.append(f"Active Processes: {len(psutil.pids())}")
    try:
        result = subprocess.run(['ping', '-n', '1', '8.8.8.8'], capture_output=True, text=True)
        if "Received = 1" in result.stdout:
            info.append("Internet: Connected")
        else:
            info.append("Internet: Not Connected")
    except Exception as e:
        info.append(f"Internet Check Failed: {str(e)}")
    return "\n".join(info)

class SystemDiagnosticApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('System Diagnostic Tool')
        self.setGeometry(100, 100, 500, 400)
        layout = QVBoxLayout()

        self.label = QLabel("System Diagnostic Report:")
        layout.addWidget(self.label)

        self.text_area = QTextEdit()
        self.text_area.setReadOnly(True)
        layout.addWidget(self.text_area)

        self.scan_button = QPushButton("Run Diagnostic")
        self.scan_button.clicked.connect(self.run_diagnostic)
        layout.addWidget(self.scan_button)

        self.setLayout(layout)
        self.run_diagnostic()

    def run_diagnostic(self):
        report = get_system_info()
        self.text_area.setText(report)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = SystemDiagnosticApp()
    ex.show()
    sys.exit(app.exec_())
