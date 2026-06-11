from PyQt6.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QTextEdit, QLineEdit, QScrollArea, QFrame, QSizePolicy
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QFont, QColor, QPainter

class CharacterCard(QPushButton):
    def __init__(self, char_id, data, parent=None):
        super().__init__(parent)
        self.char_id = char_id
        self.setFixedSize(200, 300)
        self.setStyleSheet("""
            QPushButton {
                background-color: #1a1a1a;
                border: 2px solid #444;
                border-radius: 10px;
                color: white;
                text-align: center;
            }
            QPushButton:hover {
                border: 2px solid #00ffaa;
                background-color: #222;
            }
        """)
        
        layout = QVBoxLayout(self)
        
        # Image
        img_label = QLabel()
        pixmap = QPixmap(data["image"])
        if not pixmap.isNull():
            img_label.setPixmap(pixmap.scaled(180, 180, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        name_label = QLabel(data["name"])
        name_label.setFont(QFont("Courier New", 16, QFont.Weight.Bold))
        name_label.setStyleSheet("color: #00ffaa;")
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        role_label = QLabel(data["role"])
        role_label.setFont(QFont("Courier New", 12))
        role_label.setStyleSheet("color: #888;")
        role_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(img_label)
        layout.addWidget(name_label)
        layout.addWidget(role_label)

class ChatBubble(QFrame):
    def __init__(self, text, is_user=False, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setLineWidth(0)
        
        # Layout to hold the text
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        
        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.label.setFont(QFont("Courier New", 12))
        # Ensure label expands
        self.label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.MinimumExpanding)
        
        layout.addWidget(self.label)
        
        # Styling
        if is_user:
            bg_color = "#0055aa"
            border_color = "#0088ff"
            text_color = "white"
            self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            self.label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        else:
            bg_color = "#222"
            border_color = "#00ffaa"
            text_color = "#00ffaa"
            self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            self.label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color};
                border: 1px solid {border_color};
                border-radius: 10px;
            }}
            QLabel {{
                border: none;
                color: {text_color};
                background-color: transparent;
            }}
        """)
        
        # Size policy - allow expanding height, fixed width relative to parent usually handled by parent layout
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.MinimumExpanding)
        self.setFixedWidth(400) 

class GlitchButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedHeight(50) # Increased height for better clickability
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {
                background-color: rgba(0, 0, 0, 0.7);
                border: 1px solid #ff0055;
                color: #ff0055;
                font-family: 'Courier New';
                font-weight: bold;
                font-size: 16px;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #ff0055;
                color: black;
                border: 1px solid white;
            }
            QPushButton:pressed {
                background-color: #aa0033;
                color: white;
            }
        """)
