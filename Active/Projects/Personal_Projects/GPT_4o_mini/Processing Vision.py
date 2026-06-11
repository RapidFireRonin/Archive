import os
import cv2
import numpy as np
import pytesseract
import openai
from PyQt6.QtWidgets import (QApplication, QMainWindow, QLabel, QPushButton, QVBoxLayout, QWidget, QFileDialog, QMessageBox, QTextEdit, QProgressBar)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PIL import Image
import mss
import traceback

# Set up the OpenAI API key from environment variable
api_key = os.getenv('OPENAI_API_KEY')
if not api_key:
    raise EnvironmentError("OPENAI_API_KEY environment variable not set")
openai.api_key = api_key

# Set the path to the tesseract executable
tesseract_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'  # Adjust this path if necessary
if not os.path.exists(tesseract_path):
    raise EnvironmentError(f"Tesseract executable not found at {tesseract_path}. Ensure it's installed and the path is correct.")
pytesseract.pytesseract.tesseract_cmd = tesseract_path

class OCRWorker(QThread):
    progress = pyqtSignal(int)
    result = pyqtSignal(list, str)

    def __init__(self, image_path):
        super().__init__()
        self.image_path = image_path

    def run(self):
        try:
            print("Starting image preprocessing...")
            preprocessed_image = self.preprocess_image(self.image_path)
            temp_image_path = 'temp_preprocessed_image.png'
            cv2.imwrite(temp_image_path, preprocessed_image)
            self.progress.emit(50)  # Update progress
            print("Image preprocessing completed.")

            print("Starting text extraction...")
            ocr_results = self.extract_text(temp_image_path)
            extracted_text = ' '.join([result[1] for result in ocr_results])
            print(f"Extracted Text: {extracted_text}")
            self.progress.emit(75)  # Update progress

            print("Starting text post-processing...")
            post_processed_text = self.post_process_text(extracted_text)
            print(f"Post-Processed Text: {post_processed_text}")
            self.progress.emit(100)  # Update progress

            self.result.emit(ocr_results, post_processed_text)
        except Exception as e:
            print(f"Error during processing: {str(e)}")
            traceback.print_exc()
            self.result.emit([], '')

    def preprocess_image(self, image_path):
        try:
            image = cv2.imread(image_path)
            upscale_factor = 2
            image = cv2.resize(image, (image.shape[1] * upscale_factor, image.shape[0] * upscale_factor), interpolation=cv2.INTER_CUBIC)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
            gray = cv2.medianBlur(gray, 3)
            coords = np.column_stack(np.where(gray > 0))
            angle = cv2.minAreaRect(coords)[-1]
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
            (h, w) = gray.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            gray = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            return gray
        except Exception as e:
            print(f"Error in preprocess_image: {str(e)}")
            traceback.print_exc()
            raise

    def extract_text(self, image_path):
        try:
            image = Image.open(image_path)
            result = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            formatted_result = []
            for i in range(len(result['text'])):
                if result['text'][i].strip() != '':
                    x, y, w, h = result['left'][i], result['top'][i], result['width'][i], result['height'][i]
                    formatted_result.append(([x, y, x+w, y+h], result['text'][i], result['conf'][i]/100))
            return formatted_result
        except Exception as e:
            print(f"Error in extract_text: {str(e)}")
            traceback.print_exc()
            raise

    def post_process_text(self, text):
        try:
            response = openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": f"Please correct and improve the following OCR text output for better readability and accuracy: {text}"}
                ],
                max_tokens=1024,
                temperature=0.3,
                top_p=1.0,
                n=1,
                stop=None
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Error in post_process_text: {str(e)}")
            traceback.print_exc()
            raise

class ImageWindow(QWidget):
    def __init__(self, image_path):
        super().__init__()
        self.setWindowTitle('Image Display')
        self.setGeometry(100, 100, 800, 600)
        self.image_path = image_path

        self.label = QLabel(self)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pixmap = QPixmap(image_path)
        self.label.setPixmap(pixmap)
        self.label.setScaledContents(True)

        layout = QVBoxLayout()
        layout.addWidget(self.label)
        self.setLayout(layout)

class OCRApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.ocr_results = []  # To store OCR results with location data
        self.image_path = None  # To store the current image path

    def initUI(self):
        self.setWindowTitle('OCR and Text Processing App')
        self.setGeometry(100, 100, 800, 600)

        self.label = QLabel(self)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setText('No Image Loaded')
        self.label.setScaledContents(True)

        self.btn_screenshot = QPushButton('Capture Screenshot', self)
        self.btn_screenshot.clicked.connect(self.capture_screenshot)

        self.btn_upload = QPushButton('Upload Image', self)
        self.btn_upload.clicked.connect(self.upload_image)

        self.btn_process = QPushButton('Process Image', self)
        self.btn_process.clicked.connect(self.process_image)
        self.btn_process.setEnabled(False)

        self.result_area = QTextEdit(self)
        self.result_area.setReadOnly(True)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setValue(0)

        layout = QVBoxLayout()
        layout.addWidget(self.label)
        layout.addWidget(self.btn_screenshot)
        layout.addWidget(self.btn_upload)
        layout.addWidget(self.btn_process)
        layout.addWidget(self.result_area)
        layout.addWidget(self.progress_bar)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def capture_screenshot(self):
        try:
            with mss.mss() as sct:
                sct_img = sct.grab(sct.monitors[0])
                img = Image.frombytes('RGB', (sct_img.width, sct_img.height), sct_img.rgb)
                img_path = 'screenshot.png'
                img.save(img_path)
                self.image_path = img_path
                self.show_image_window(img_path)
                self.btn_process.setEnabled(True)
                print(f"Screenshot captured and displayed.")
        except Exception as e:
            print(f"Error capturing screenshot: {str(e)}")
            traceback.print_exc()
            QMessageBox.critical(self, 'Error', f"Error capturing screenshot: {str(e)}")

    def upload_image(self):
        try:
            options = QFileDialog.Option.ReadOnly
            file_name, _ = QFileDialog.getOpenFileName(self, "QFileDialog.getOpenFileName()", "",
                                                       "Images (.png *.xpm *.jpg *.jpeg);;All Files ()", options=options)
            if file_name:
                self.image_path = file_name
                self.show_image_window(file_name)
                self.btn_process.setEnabled(True)
                print(f"Image uploaded: {file_name}")
        except Exception as e:
            print(f"Error uploading image: {str(e)}")
            traceback.print_exc()
            QMessageBox.critical(self, 'Error', f"Error uploading image: {str(e)}")

    def show_image_window(self, image_path):
        self.image_window = ImageWindow(image_path)
        self.image_window.show()

    def process_image(self):
        if self.image_path:
            try:
                self.progress_bar.setValue(0)
                self.worker = OCRWorker(self.image_path)
                self.worker.progress.connect(self.update_progress)
                self.worker.result.connect(self.show_results)
                self.worker.start()
                print("Image processing started.")
            except Exception as e:
                print(f"Error starting image processing: {str(e)}")
                traceback.print_exc()
                QMessageBox.critical(self, 'Error', f"Error starting image processing: {str(e)}")

    def update_progress(self, value):
        self.progress_bar.setValue(value)
        print(f"Progress updated: {value}%")

    def show_results(self, ocr_results, post_processed_text):
        print(f"show_results called with ocr_results: {ocr_results} and post_processed_text: '{post_processed_text}'")
        if ocr_results and post_processed_text:
            self.ocr_results = ocr_results  # Save the OCR results with location data
            formatted_ocr_results = self.format_ocr_results(ocr_results)
            print(f"Formatted OCR Results: {formatted_ocr_results}")
            self.result_area.setText(f"Post-Processed Text:\n{post_processed_text}\n\nOCR Results with Locations:\n{formatted_ocr_results}")
            self.final_output = post_processed_text  # Save the final output for next steps
            print("Results displayed successfully.")
        else:
            QMessageBox.critical(self, 'Error', 'Error in processing results. Check the console for more details.')
            print(f"Error in processing: OCR Results: {ocr_results}, Post-Processed Text: {post_processed_text}")

    def format_ocr_results(self, results):
        formatted_results = []
        for (bbox, text, prob) in results:
            formatted_results.append(f"Text: {text}\nLocation: {bbox}\nConfidence: {prob}\n")
        return "\n".join(formatted_results)

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    ex = OCRApp()
    ex.show()
    sys.exit(app.exec())
