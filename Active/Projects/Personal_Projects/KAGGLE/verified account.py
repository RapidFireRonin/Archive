import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QFileDialog,
    QVBoxLayout, QWidget, QTextEdit, QGraphicsView, QGraphicsScene,
    QGraphicsItem, QGraphicsRectItem, QGraphicsEllipseItem
)
from PyQt6.QtGui import QPixmap, QPen, QBrush, QPainter, QColor, QPainterPath
from PyQt6.QtCore import Qt, QRectF, QPointF
from PIL import Image, ImageDraw


class ResizableEllipseItem(QGraphicsItem):
    handleSize = +8.0
    handleSpace = -4.0

    # Enum for handle positions
    TopLeft, TopRight, BottomLeft, BottomRight, Move = range(5)

    def __init__(self, rect, parent=None):
        super().__init__(parent)
        self.rect = rect
        self.handles = {}
        self._active_handle = None
        self._mousePressPos = None
        self._mousePressRect = None
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setAcceptHoverEvents(True)
        self.updateHandlesPos()

    def boundingRect(self):
        o = self.handleSize + self.handleSpace
        return self.rect.adjusted(-o, -o, o, o)

    def shape(self):
        path = QPainterPath()
        path.addEllipse(self.rect)
        for handle, rect in self.handles.items():
            path.addRect(rect)
        return path

    def paint(self, painter, option, widget):
        # Draw the ellipse
        painter.setPen(QPen(Qt.GlobalColor.red, 2))
        painter.setBrush(QBrush(QColor(255, 255, 255, 50)))
        painter.drawEllipse(self.rect)

        # Draw the resize handles
        painter.setPen(QPen(Qt.GlobalColor.blue))
        painter.setBrush(QBrush(Qt.GlobalColor.white))
        for rect in self.handles.values():
            painter.drawRect(rect)

    def updateHandlesPos(self):
        s = self.handleSize
        b = self.rect
        self.handles = {
            self.TopLeft: QRectF(b.left() - s / 2, b.top() - s / 2, s, s),
            self.TopRight: QRectF(b.right() - s / 2, b.top() - s / 2, s, s),
            self.BottomLeft: QRectF(b.left() - s / 2, b.bottom() - s / 2, s, s),
            self.BottomRight: QRectF(b.right() - s / 2, b.bottom() - s / 2, s, s),
        }

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._mousePressPos = event.pos()
            self._mousePressRect = self.rect

            # Check if any handle is clicked
            for k, v in self.handles.items():
                if v.contains(event.pos()):
                    self._active_handle = k
                    break
            else:
                if self.rect.contains(event.pos()):
                    self._active_handle = self.Move
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._active_handle is not None:
            delta = event.pos() - self._mousePressPos
            rect = QRectF(self._mousePressRect)

            if self._active_handle == self.TopLeft:
                rect.setTopLeft(rect.topLeft() + delta)
            elif self._active_handle == self.TopRight:
                rect.setTopRight(rect.topRight() + delta)
            elif self._active_handle == self.BottomLeft:
                rect.setBottomLeft(rect.bottomLeft() + delta)
            elif self._active_handle == self.BottomRight:
                rect.setBottomRight(rect.bottomRight() + delta)
            elif self._active_handle == self.Move:
                rect.translate(delta)

            self.prepareGeometryChange()
            self.rect = rect.normalized()
            self.updateHandlesPos()
            self.update()
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._active_handle = None
        super().mouseReleaseEvent(event)

    def hoverMoveEvent(self, event):
        cursor = Qt.CursorShape.ArrowCursor
        for handle, rect in self.handles.items():
            if rect.contains(event.pos()):
                if handle == self.TopLeft or handle == self.BottomRight:
                    cursor = Qt.CursorShape.SizeFDiagCursor
                else:
                    cursor = Qt.CursorShape.SizeBDiagCursor
                break
        else:
            if self.rect.contains(event.pos()):
                cursor = Qt.CursorShape.SizeAllCursor
        self.setCursor(cursor)
        super().hoverMoveEvent(event)


class CircularImageApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Circular Image Isolator with Adjustable Cropping")
        self.setGeometry(100, 100, 1000, 800)

        # Central Widget
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        # Layout
        layout = QVBoxLayout()

        # Graphics View and Scene
        self.graphics_view = QGraphicsView()
        self.graphics_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.scene = QGraphicsScene()
        self.graphics_view.setScene(self.scene)
        layout.addWidget(self.graphics_view)

        # Buttons
        self.upload_button = QPushButton("Upload Image")
        self.upload_button.clicked.connect(self.upload_image)
        layout.addWidget(self.upload_button)

        self.process_button = QPushButton("Process Image")
        self.process_button.setEnabled(False)
        self.process_button.clicked.connect(self.process_image)
        layout.addWidget(self.process_button)

        # Status Text
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        layout.addWidget(self.status_text)

        central_widget.setLayout(layout)

        # Internal state
        self.image_path = None
        self.pixmap_item = None
        self.ellipse_item = None

    def upload_image(self):
        # Open file dialog to select an image
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getOpenFileName(
            self, "Open Image", "", "Image Files (*.png *.jpeg *.jpg *.bmp)"
        )
        if file_path:
            self.image_path = file_path
            pixmap = QPixmap(file_path)
            self.scene.clear()
            self.pixmap_item = self.scene.addPixmap(pixmap)
            self.pixmap_item.setFlags(
                QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
                QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            )

            # Fit the view to the image
            self.graphics_view.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

            # Add an adjustable ellipse overlay
            self.add_ellipse_overlay()

            self.status_text.append(f"Image loaded: {file_path}")
            self.process_button.setEnabled(True)

    def add_ellipse_overlay(self):
        if self.ellipse_item:
            self.scene.removeItem(self.ellipse_item)

        # Get the pixmap's bounding rect
        pixmap_rect = self.pixmap_item.boundingRect()

        # Create an ellipse in the center of the image
        ellipse_size = min(pixmap_rect.width(), pixmap_rect.height()) / 2
        ellipse_rect = QRectF(
            pixmap_rect.center().x() - ellipse_size / 2,
            pixmap_rect.center().y() - ellipse_size / 2,
            ellipse_size,
            ellipse_size
        )
        self.ellipse_item = ResizableEllipseItem(ellipse_rect)
        self.scene.addItem(self.ellipse_item)

    def process_image(self):
        if not self.image_path:
            self.status_text.append("No image to process.")
            return

        try:
            # Specify the output directory
            output_dir = r"C:\Users\Garrett\Desktop\Headshots\processed_images"
            os.makedirs(output_dir, exist_ok=True)
            output_path = self.crop_circular_image(self.image_path, output_dir)
            self.status_text.append(f"Circular image saved to: {output_path}")

            # Update the displayed image
            pixmap = QPixmap(output_path)
            self.scene.clear()
            self.pixmap_item = self.scene.addPixmap(pixmap)
            self.graphics_view.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)
        except Exception as e:
            self.status_text.append(f"Error processing image: {str(e)}")

    def crop_circular_image(self, image_path, output_dir):
        # Open the image
        with Image.open(image_path) as img:
            img = img.convert("RGBA")  # Ensure image has alpha channel for transparency

            # Get the ellipse position and size relative to the image
            ellipse_rect = self.ellipse_item.rect

            # Map the ellipse coordinates from scene to image pixels
            scene_rect = self.pixmap_item.boundingRect()
            scale_x = img.width / scene_rect.width()
            scale_y = img.height / scene_rect.height()

            left = (ellipse_rect.left() - scene_rect.left()) * scale_x
            top = (ellipse_rect.top() - scene_rect.top()) * scale_y
            right = (ellipse_rect.right() - scene_rect.left()) * scale_x
            bottom = (ellipse_rect.bottom() - scene_rect.top()) * scale_y

            # Crop the image to the ellipse bounding box
            cropped_img = img.crop((left, top, right, bottom))

            # Create a circular mask
            mask_size = cropped_img.size
            mask = Image.new("L", mask_size, 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, mask_size[0], mask_size[1]), fill=255)

            # Apply the circular mask to the cropped image
            circular_img = Image.new("RGBA", mask_size)
            circular_img.paste(cropped_img, (0, 0), mask=mask)

            # Save the output image
            base_name = os.path.basename(image_path)
            name, _ = os.path.splitext(base_name)
            output_filename = f"{name}_circular.png"
            output_path = os.path.join(output_dir, output_filename)
            circular_img.save(output_path, format="PNG")

            return output_path


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CircularImageApp()
    window.show()
    sys.exit(app.exec())
