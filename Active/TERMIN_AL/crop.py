import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton,
    QVBoxLayout, QFileDialog, QMessageBox
)
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import Qt
from PIL import Image, ImageDraw, ImageQt
import os


class CircleCropper(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Circle Image Cropper")
        self.setFixedSize(400, 500)

        self.image_label = QLabel("Upload a square image", self)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setStyleSheet("border: 2px dashed gray; padding: 20px;")

        self.upload_button = QPushButton("Upload Image")
        self.upload_button.clicked.connect(self.upload_image)

        self.crop_button = QPushButton("Crop to Circle")
        self.crop_button.clicked.connect(self.crop_image)
        self.crop_button.setEnabled(False)

        layout = QVBoxLayout()
        layout.addWidget(self.image_label)
        layout.addWidget(self.upload_button)
        layout.addWidget(self.crop_button)
        self.setLayout(layout)

        self.original_image = None
        self.file_path = None

    def upload_image(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select an Image", "", "Images (*.png *.jpg *.jpeg)")
        if file_path:
            self.file_path = file_path
            self.original_image = Image.open(file_path).convert("RGBA")
            if self.original_image.width != self.original_image.height:
                QMessageBox.warning(self, "Invalid Image", "Please select a square image.")
                return
            qt_image = ImageQt.ImageQt(self.original_image)
            pixmap = QPixmap.fromImage(QImage(qt_image))
            self.image_label.setPixmap(pixmap.scaled(300, 300, Qt.AspectRatioMode.KeepAspectRatio))
            self.crop_button.setEnabled(True)

    def crop_image(self):
        size = self.original_image.size
        mask = Image.new('L', size, 0)
        draw = ImageDraw.Draw(mask)
        draw.ellipse((0, 0, size[0], size[1]), fill=255)

        result = Image.new("RGBA", size)
        result.paste(self.original_image, (0, 0), mask)

        output_path = os.path.join(os.path.dirname(self.file_path), "circle_cropped.png")
        result.save(output_path)

        qt_image = ImageQt.ImageQt(result)
        pixmap = QPixmap.fromImage(QImage(qt_image))
        self.image_label.setPixmap(pixmap.scaled(300, 300, Qt.AspectRatioMode.KeepAspectRatio))
        QMessageBox.information(self, "Saved", f"Cropped image saved to:\n{output_path}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CircleCropper()
    window.show()
    sys.exit(app.exec())
