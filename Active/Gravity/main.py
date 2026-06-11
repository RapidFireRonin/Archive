import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget, QLabel, QLineEdit, QScrollArea, QFrame, QPushButton, QSizePolicy
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QFont

from ui_components import ChatBubble, GlitchButton
from game_engine import GameEngine
from story_config import STORY_CONFIG, WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE, COLOR_BG, COLOR_TEXT

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        
        self.engine = GameEngine()
        
        # Main Layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QHBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Left Panel (Visuals & Stats)
        self.left_panel = QFrame()
        self.left_panel.setFixedWidth(int(WINDOW_WIDTH * 0.4))
        self.left_panel.setStyleSheet(f"background-color: {COLOR_BG}; border-right: 1px solid #333;")
        self.left_layout = QVBoxLayout(self.left_panel)
        
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setScaledContents(True)
        self.image_label.setFixedHeight(400)
        
        self.stats_label = QLabel()
        self.stats_label.setFont(QFont("Courier New", 12))
        self.stats_label.setStyleSheet(f"color: {COLOR_TEXT}; padding: 10px;")
        self.stats_label.setWordWrap(True)
        
        self.left_layout.addWidget(self.image_label)
        self.left_layout.addWidget(self.stats_label)
        self.left_layout.addStretch()
        
        # Right Panel (Story & Interaction)
        self.right_panel = QFrame()
        self.right_panel.setStyleSheet(f"background-color: #111;")
        self.right_layout = QVBoxLayout(self.right_panel)
        
        # Story Text
        self.story_text = QLabel()
        self.story_text.setFont(QFont("Courier New", 14))
        self.story_text.setStyleSheet(f"color: {COLOR_TEXT}; padding: 20px;")
        self.story_text.setWordWrap(True)
        self.story_text.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        # Chat Area (Hidden by default)
        self.chat_area = QScrollArea()
        self.chat_area.setWidgetResizable(True)
        self.chat_area.setStyleSheet("background: transparent; border: none;")
        self.chat_container = QWidget()
        self.chat_vbox = QVBoxLayout(self.chat_container)
        self.chat_vbox.addStretch()
        self.chat_area.setWidget(self.chat_container)
        self.chat_area.hide()
        
        # Choices / Input Area
        self.interaction_area = QWidget()
        self.interaction_area.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum) # Don't take too much space
        self.interaction_layout = QVBoxLayout(self.interaction_area)
        self.interaction_layout.setSpacing(10) # Add spacing between buttons
        
        self.right_layout.addWidget(self.story_text)
        self.right_layout.addWidget(self.chat_area)
        self.right_layout.addWidget(self.interaction_area)
        
        self.main_layout.addWidget(self.left_panel)
        self.main_layout.addWidget(self.right_panel)
        
        # Start Game
        self.update_ui()

    def update_ui(self):
        node = self.engine.get_current_node()
        if not node:
            return

        # Update Image
        if "image" in node:
            pixmap = QPixmap(node["image"])
            if not pixmap.isNull():
                self.image_label.setPixmap(pixmap.scaled(self.image_label.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))
        
        # Update Text
        self.story_text.setText(node["text"])
        
        # Update Stats
        stats_text = f"SUSPICION: {self.engine.state['suspicion']}%\n"
        if self.engine.state['character']:
            stats_text += f"CHARACTER: {self.engine.state['character']}\n"
        self.stats_label.setText(stats_text)
        
        # Clear Interaction Area
        for i in reversed(range(self.interaction_layout.count())): 
            w = self.interaction_layout.itemAt(i).widget()
            if w: w.setParent(None)
            
        # Handle Node Type
        if node.get("type") == "interrogation":
            self.setup_interrogation_ui(node)
        else:
            self.chat_area.hide()
            self.story_text.show()
            self.setup_choices_ui(node)

    def setup_choices_ui(self, node):
        if "choices" not in node:
            return
            
        for i, choice in enumerate(node["choices"]):
            btn = GlitchButton(choice["text"])
            btn.clicked.connect(lambda checked, idx=i: self.make_choice(idx))
            self.interaction_layout.addWidget(btn)

    def setup_interrogation_ui(self, node):
        self.story_text.hide()
        self.chat_area.show()
        
        # Input Field
        input_layout = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText(f"Interrogate {node['target']}...")
        self.input_field.setStyleSheet("padding: 10px; color: white; background: #222; border: 1px solid #444;")
        self.input_field.returnPressed.connect(lambda: self.send_message(node))
        
        send_btn = GlitchButton("SEND")
        send_btn.setFixedWidth(100)
        send_btn.clicked.connect(lambda: self.send_message(node))
        
        # Decisions
        decision_layout = QHBoxLayout()
        trust_btn = QPushButton("TRUST (HUMAN)")
        trust_btn.setStyleSheet("background: #0055aa; color: white; padding: 15px; font-weight: bold;")
        trust_btn.clicked.connect(lambda: self.resolve_interrogation(True))
        
        doubt_btn = QPushButton("ACCUSE (ALIEN)")
        doubt_btn.setStyleSheet("background: #ff0055; color: white; padding: 15px; font-weight: bold;")
        doubt_btn.clicked.connect(lambda: self.resolve_interrogation(False))
        
        decision_layout.addWidget(trust_btn)
        decision_layout.addWidget(doubt_btn)
        
        input_layout.addWidget(self.input_field)
        input_layout.addWidget(send_btn)
        
        self.interaction_layout.addLayout(input_layout)
        self.interaction_layout.addSpacing(10)
        self.interaction_layout.addLayout(decision_layout)

    def make_choice(self, index):
        self.engine.make_choice(index)
        self.update_ui()

    def send_message(self, node):
        text = self.input_field.text().strip()
        if not text: return
        
        self.add_chat_bubble(text, is_user=True)
        self.input_field.clear()
        QApplication.processEvents()
        
        reply = self.engine.chat_with_npc(text, node["target"], node["is_alien"])
        self.add_chat_bubble(reply, is_user=False)

    def add_chat_bubble(self, text, is_user):
        bubble = ChatBubble(text, is_user)
        self.chat_vbox.addWidget(bubble, alignment=Qt.AlignmentFlag.AlignRight if is_user else Qt.AlignmentFlag.AlignLeft)
        QTimer.singleShot(10, lambda: self.chat_area.verticalScrollBar().setValue(self.chat_area.verticalScrollBar().maximum()))

    def resolve_interrogation(self, success):
        # Check if the player was correct
        node = self.engine.get_current_node()
        
        if not node:
            print("ERROR: Node is None in resolve_interrogation")
            # Fallback or return to avoid crash
            return

        is_actually_alien = node.get("is_alien", False) # Safe access
        
        # Logic: 
        # If I trust (success=True) and they are human (is_alien=False) -> Correct
        # If I accuse (success=False) and they are alien (is_alien=True) -> Correct
        
        player_is_correct = (success and not is_actually_alien) or (not success and is_actually_alien)
        
        self.engine.resolve_interrogation(player_is_correct)
        
        # Clear chat for next time
        for i in reversed(range(self.chat_vbox.count())): 
            w = self.chat_vbox.itemAt(i).widget()
            if w: w.setParent(None)
        self.chat_vbox.addStretch()
            
        self.update_ui()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
