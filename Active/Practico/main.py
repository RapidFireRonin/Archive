import sys
import os
import re
import keyboard
from pathlib import Path
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QPushButton, 
                             QFileDialog, QLabel, QHBoxLayout, QFrame, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PIL import ImageGrab, Image
from pypdf import PdfWriter

class CaptureThread(QThread):
    """Handles global hotkey '1' to snap screenshots in the background."""
    captured = pyqtSignal(str)

    def __init__(self, session_path):
        super().__init__()
        self.session_path = session_path
        self.page_count = 1
        self.active = False

    def run(self):
        self.active = True
        keyboard.add_hotkey('1', self.take_screenshot)
        while self.active:
            self.msleep(100) 

    def take_screenshot(self):
        if not self.active: return
        
        # Use 4-digit zero-padding (Page_0001.pdf) to ensure OS-level sorting
        filename = f"Page_{self.page_count:04d}.pdf"
        filepath = os.path.join(self.session_path, filename)
        
        try:
            # Capture and convert to RGB (Alpha channel is not supported in basic PDF)
            screenshot = ImageGrab.grab()
            pdf_screenshot = screenshot.convert('RGB')
            pdf_screenshot.save(filepath, "PDF")
            
            self.captured.emit(filename)
            self.page_count += 1
        except Exception as e:
            print(f"Capture Error: {e}")

    def stop(self):
        self.active = False
        keyboard.remove_all_hotkeys()
        self.quit()

class PDFCollector(QWidget):
    def __init__(self):
        super().__init__()
        self.base_dir = ""
        self.worker = None
        self.files_to_merge = []
        self.initUI()

    def initUI(self):
        self.setWindowTitle('PDF Collector & Natural Merger')
        self.setGeometry(300, 300, 500, 450)
        layout = QVBoxLayout()

        # --- SECTION 1: SCREENSHOT COLLECTION ---
        layout.addWidget(QLabel("<b>1. Screenshot Collector (Hotkey: 1)</b>"))
        self.path_label = QLabel('Step 1: Select a base folder')
        self.path_label.setWordWrap(True)
        layout.addWidget(self.path_label)

        btn_browse = QPushButton('Browse Base Folder')
        btn_browse.clicked.connect(self.browse_folder)
        layout.addWidget(btn_browse)

        ctrl_layout = QHBoxLayout()
        self.btn_start = QPushButton('Start Session')
        self.btn_start.clicked.connect(self.start_session)
        self.btn_start.setEnabled(False)
        self.btn_stop = QPushButton('Stop Session')
        self.btn_stop.clicked.connect(self.stop_session)
        self.btn_stop.setEnabled(False)
        ctrl_layout.addWidget(self.btn_start)
        ctrl_layout.addWidget(self.btn_stop)
        layout.addLayout(ctrl_layout)

        self.status_label = QLabel('Status: Waiting for folder...')
        self.status_label.setStyleSheet("color: gray;")
        layout.addWidget(self.status_label)
        self.session_info = QLabel('')
        layout.addWidget(self.session_info)

        layout.addWidget(QFrame(frameShape=QFrame.HLine, frameShadow=QFrame.Sunken))

        # --- SECTION 2: PDF MERGER ---
        layout.addWidget(QLabel("<b>2. PDF Merger (Fixes Order Automatically)</b>"))
        self.merge_label = QLabel("No files selected")
        layout.addWidget(self.merge_label)

        btn_select_pdfs = QPushButton('Select PDFs to Combine')
        btn_select_pdfs.clicked.connect(self.select_pdfs)
        layout.addWidget(btn_select_pdfs)

        self.btn_merge = QPushButton('Merge into Single File')
        self.btn_merge.clicked.connect(self.merge_pdfs)
        self.btn_merge.setEnabled(False)
        layout.addWidget(self.btn_merge)

        self.setLayout(layout)

    def browse_folder(self):
        directory = QFileDialog.getExistingDirectory(self, "Select Base Directory")
        if directory:
            self.base_dir = directory
            self.path_label.setText(f"Base Directory: {directory}")
            self.btn_start.setEnabled(True)

    def start_session(self):
        i = 1
        while True:
            session_dir = Path(self.base_dir) / f"Session_{i}"
            if not session_dir.exists():
                session_dir.mkdir(parents=True)
                break
            i += 1
        
        self.worker = CaptureThread(str(session_dir))
        self.worker.captured.connect(self.update_capture_status)
        self.worker.start()

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.status_label.setText("Status: ACTIVE (Press '1')")
        self.status_label.setStyleSheet("font-weight: bold; color: green;")
        self.session_info.setText(f"Session_{i} | Page_0001")

    def stop_session(self):
        if self.worker:
            self.worker.stop()
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.status_label.setText("Status: Stopped")
        self.status_label.setStyleSheet("color: red;")

    def update_capture_status(self, filename):
        self.session_info.setText(f"Saved: {filename} | Next: Page_{self.worker.page_count:04d}")

    def natural_sort_key(self, s):
        """Logic to ensure 'Page_2' comes before 'Page_10'."""
        return [int(text) if text.isdigit() else text.lower()
                for text in re.split('([0-9]+)', s)]

    def select_pdfs(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select PDF Files", self.base_dir, "PDF Files (*.pdf)"
        )
        if files:
            # Sort files naturally so 1, 2, 3... 10 is maintained
            self.files_to_merge = sorted(files, key=self.natural_sort_key)
            self.merge_label.setText(f"Selected {len(files)} files (Order Verified)")
            self.btn_merge.setEnabled(True)

    def merge_pdfs(self):
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Merged PDF", self.base_dir, "PDF (*.pdf)")
        if save_path:
            try:
                writer = PdfWriter()
                for pdf in self.files_to_merge:
                    writer.append(pdf)
                writer.write(save_path)
                writer.close()
                QMessageBox.information(self, "Success", "PDFs merged in correct numerical order!")
                self.btn_merge.setEnabled(False)
                self.merge_label.setText("Done.")
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = PDFCollector()
    ex.show()
    sys.exit(app.exec_())