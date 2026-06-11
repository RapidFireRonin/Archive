import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QPushButton, QFileDialog, QVBoxLayout, QWidget, QComboBox, QTextEdit
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt
from PIL import Image, ImageOps, ImageDraw
import os


class ImageProcessorApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Image Processor")
        self.setGeometry(100, 100, 800, 600)

        # Central Widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        # Layout
        layout = QVBoxLayout()

        # Widgets
        self.image_label = QLabel("No Image Selected")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.image_label)

        self.choose_format_label = QLabel("Choose Output Format:")
        layout.addWidget(self.choose_format_label)

        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG", "JPEG", "GIF"])
        layout.addWidget(self.format_combo)

        self.upload_button = QPushButton("Upload Image")
        self.upload_button.clicked.connect(self.upload_image)
        layout.addWidget(self.upload_button)

        self.process_button = QPushButton("Process Image")
        self.process_button.clicked.connect(self.process_image)
        layout.addWidget(self.process_button)

        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        layout.addWidget(self.status_text)

        central_widget.setLayout(layout)

        self.image_path = None

    def upload_image(self):
        # Open file dialog to select an image
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getOpenFileName(
            self, "Open Image", "", "Image Files (*.png *.jpeg *.jpg *.gif)"
        )
        if file_path:
            self.image_path = file_path
            self.image_label.setPixmap(QPixmap(file_path).scaled(400, 400, Qt.AspectRatioMode.KeepAspectRatio))
            self.status_text.append(f"Image loaded: {file_path}")

    def process_image(self):
        if not self.image_path:
            self.status_text.append("No image uploaded. Please upload an image first.")
            return

        try:
            output_format = self.format_combo.currentText()
            processed_path = self.process_and_save_image(self.image_path, output_format)
            self.status_text.append(f"Image processed and saved to: {processed_path}")
        except Exception as e:
            self.status_text.append(f"Error processing image: {str(e)}")

    def process_and_save_image(self, image_path, output_format):
        # Open the image
        with Image.open(image_path) as img:
            # Convert image to square by cropping or adding padding
            img = ImageOps.fit(img, (min(img.size), min(img.size)), method=Image.Resampling.LANCZOS)
            self.status_text.append("Image cropped to square.")

            # Create a circular mask
            mask = Image.new("L", img.size, 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0) + img.size, fill=255)

            # Apply the mask to create a circular image
            circular_img = Image.new("RGBA", img.size)
            circular_img.paste(img, mask=mask)
            self.status_text.append("Image cropped into a circular shape.")

            # Save to output format
            output_dir = os.path.join(os.path.dirname(image_path), "processed_images")
            os.makedirs(output_dir, exist_ok=True)
            output_path = os.path.join(output_dir, f"processed_image_circle.{output_format.lower()}")

            # Save the image
            if output_format.upper() in ["JPEG", "JPG"]:
                circular_img = circular_img.convert("RGB")  # Remove alpha channel for JPEG
                circular_img.save(output_path, format=output_format, quality=85)
            else:
                circular_img.save(output_path, format=output_format)

            return output_path


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ImageProcessorApp()
    window.show()
    sys.exit(app.exec())
