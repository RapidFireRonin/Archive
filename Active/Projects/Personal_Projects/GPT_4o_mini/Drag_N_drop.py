import sys
import json
import asyncio
import os
import openai
from PyQt5.QtWidgets import (QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget, 
                             QHBoxLayout, QMenu, QInputDialog, QLineEdit, QMessageBox, 
                             QScrollArea, QPushButton, QTextEdit, QFrame)
from PyQt5.QtCore import Qt, QMimeData, pyqtSignal, QObject, QEventLoop
from PyQt5.QtGui import QDrag, QPalette, QColor

# Get API key from environment variable
API_KEY = os.environ.get("OPENAI_API_KEY")
if not API_KEY:
    raise ValueError("Please set the OPENAI_API_KEY environment variable")

openai.api_key = API_KEY

class APIHandler(QObject):
    response_received = pyqtSignal(str, str)

    async def call_gpt4_mini(self, prompt, chatbot_name):
        try:
            response = await asyncio.to_thread(openai.chat.completions.create,
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": prompt}
                ]
            )
            self.response_received.emit(response.choices[0].message.content, chatbot_name)
        except Exception as e:
            self.response_received.emit(f"An error occurred: {str(e)}", chatbot_name)

class DraggableLabel(QLabel):
    def __init__(self, text, var_type, parent, content="", chatbot_id=None):
        super().__init__(text, parent)
        self.var_type = var_type
        self.content = content
        self.chatbot_id = chatbot_id
        self.setAlignment(Qt.AlignCenter)
        self.setFrameStyle(QFrame.Panel | QFrame.Raised)
        self.setStyleSheet(f"""
            background-color: {self.get_color_for_type(var_type)};
            color: black;
            padding: 5px;
            border-radius: 5px;
            font-size: 12px;
        """)
        self.setFixedSize(150, 50)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)

    def get_color_for_type(self, var_type):
        color_map = {
            "system_prompt": "#FFA07A",
            "user_prompt": "#98FB98",
            "output": "#87CEFA"
        }
        return color_map.get(var_type, "#FFFFFF")

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            mimeData = QMimeData()
            mimeData.setText(self.text())
            mimeData.setData("application/x-item", self.var_type.encode())
            mimeData.setData("application/x-content", self.content.encode())
            if self.chatbot_id is not None:
                mimeData.setData("application/x-chatbot-id", str(self.chatbot_id).encode())
            drag = QDrag(self)
            drag.setMimeData(mimeData)
            drag.setHotSpot(event.pos())
            drag.exec_(Qt.MoveAction)
        elif event.button() == Qt.RightButton:
            self.show_context_menu(event.pos())

    def show_context_menu(self, pos):
        menu = QMenu(self)
        rename_action = menu.addAction("Rename")
        change_type_action = menu.addAction("Change Type")
        edit_content_action = menu.addAction("Edit Content")
        remove_action = menu.addAction("Remove")

        action = menu.exec_(self.mapToGlobal(pos))
        if action == rename_action:
            new_text, ok = QInputDialog.getText(self, "Rename Variable", "New name:", QLineEdit.Normal, self.text())
            if ok and new_text:
                self.setText(new_text)
        elif action == change_type_action:
            new_type, ok = QInputDialog.getItem(self, "Change Type", "New type:", 
                                                ["system_prompt", "user_prompt", "output"], 0, False)
            if ok and new_type:
                self.var_type = new_type
                self.setStyleSheet(f"""
                    background-color: {self.get_color_for_type(new_type)};
                    color: black;
                    padding: 5px;
                    border-radius: 5px;
                    font-size: 12px;
                """)
        elif action == edit_content_action:
            new_content, ok = QInputDialog.getMultiLineText(self, "Edit Content", "Content:", self.content)
            if ok:
                self.content = new_content
        elif action == remove_action:
            self.setParent(None)
            self.deleteLater()

class DropArea(QScrollArea):
    def __init__(self, name, api_handler, chatbot_id):
        super().__init__()
        self.setAcceptDrops(True)
        self.setWidgetResizable(True)
        self.setObjectName(name)
        self.api_handler = api_handler
        self.chatbot_id = chatbot_id
        self.components = []

        content = QWidget()
        self.setWidget(content)
        self.layout = QVBoxLayout(content)
        self.layout.setAlignment(Qt.AlignTop)
        self.layout.setSpacing(5)

        title = QLabel(name)
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.layout.addWidget(title)

        self.output_display = QTextEdit()
        self.output_display.setReadOnly(True)
        self.layout.addWidget(self.output_display)

        self.run_button = QPushButton("Run Chatbot")
        self.run_button.clicked.connect(self.run_chatbot)
        self.layout.addWidget(self.run_button)

        self.setStyleSheet("""
            QScrollArea {
                background-color: white;
                border: 1px solid #CCCCCC;
                border-radius: 5px;
            }
        """)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        widget = event.source()
        if isinstance(widget, DraggableLabel):
            event.setDropAction(Qt.MoveAction)
            event.accept()
            var_type = event.mimeData().data("application/x-item").data().decode()
            content = event.mimeData().data("application/x-content").data().decode()
            source_chatbot_id = None
            if event.mimeData().hasFormat("application/x-chatbot-id"):
                source_chatbot_id = int(event.mimeData().data("application/x-chatbot-id").data().decode())
            
            new_widget = DraggableLabel(widget.text(), var_type, self, content, self.chatbot_id)
            self.layout.insertWidget(self.layout.count() - 3, new_widget)
            self.components.append(new_widget)
            
            # Remove the widget from the source chatbot if it's a different one
            if source_chatbot_id is not None and source_chatbot_id != self.chatbot_id:
                source_chatbot = self.parent().findChild(DropArea, f"Chatbot {source_chatbot_id}")
                if source_chatbot:
                    for component in source_chatbot.components:
                        if component.text() == widget.text() and component.var_type == var_type:
                            source_chatbot.components.remove(component)
                            component.setParent(None)
                            component.deleteLater()
                            break

    def run_chatbot(self):
        prompt = self.build_prompt()
        loop = asyncio.get_event_loop()
        loop.run_until_complete(self.api_handler.call_gpt4_mini(prompt, self.objectName()))

    def build_prompt(self):
        prompt_parts = []
        for component in self.components:
            if component.var_type == "system_prompt":
                prompt_parts.append(f"System: {component.content}")
            elif component.var_type == "user_prompt":
                prompt_parts.append(f"Human: {component.content}")
            elif component.var_type == "output":
                prompt_parts.append(f"AI: {component.content}")
        return "\n".join(prompt_parts)

    def update_output(self, response):
        self.output_display.append(response)
        output_component = DraggableLabel("Latest Output", "output", self, response)
        self.layout.insertWidget(self.layout.count() - 3, output_component)
        self.components.append(output_component)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Advanced Chatbot Component Mixer")
        self.setGeometry(100, 100, 1200, 800)

        self.api_handler = APIHandler()
        self.api_handler.response_received.connect(self.handle_api_response)

        main_layout = QHBoxLayout()

        # Create drop areas for chatbots
        self.chatbots = [
            DropArea(f"Chatbot {i+1}", self.api_handler, i+1) for i in range(4)
        ]

        # Create a side panel for draggable variables
        self.side_panel = QWidget()
        self.side_layout = QVBoxLayout()
        self.side_panel.setLayout(self.side_layout)
        self.side_panel.setStyleSheet("background-color: #F0F0F0; padding: 10px; border-right: 1px solid #CCCCCC;")

        # Add default draggable variables to side panel
        self.add_default_variables()

        main_layout.addWidget(self.side_panel, 1)
        for chatbot in self.chatbots:
            main_layout.addWidget(chatbot, 2)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)

        # Set the background color of the main window
        palette = self.palette()
        palette.setColor(QPalette.Window, QColor(240, 240, 240))
        self.setPalette(palette)

    def add_default_variables(self):
        variables = [
            ("System Prompt", "system_prompt"),
            ("User Prompt", "user_prompt"),
            ("Output", "output")
        ]
        for var_text, var_type in variables:
            self.side_layout.addWidget(DraggableLabel(var_text, var_type, self))

    def handle_api_response(self, response, chatbot_name):
        for chatbot in self.chatbots:
            if chatbot.objectName() == chatbot_name:
                chatbot.update_output(response)
                break

if __name__ == "__main__":
    app = QApplication(sys.argv)
    mainWin = MainWindow()
    mainWin.show()
    sys.exit(app.exec_())
