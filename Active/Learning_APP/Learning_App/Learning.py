import os
import sys
import json
import markdown

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QLineEdit, QInputDialog, QMenu, QAction, QSplitter,
    QMessageBox, QDialog, QListWidget, QLabel, QComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QRunnable, QThreadPool
from PyQt5.QtGui import QPalette, QColor

# Import the OpenAI integration from LangChain
from langchain_openai import OpenAI

# ---------- API Key Check and LLM Instantiation ----------
if "OPENAI_API_KEY" not in os.environ:
    app_temp = QApplication(sys.argv)
    key, ok = QInputDialog.getText(None, "API Key Required", "Enter your OpenAI API key:")
    if ok and key:
        os.environ["OPENAI_API_KEY"] = key
    else:
        QMessageBox.critical(None, "Error", "An API key is required to run this application.")
        sys.exit(1)
    app_temp.quit()

llm = OpenAI()  # LLM is now properly defined.

# ---------- Global Data Object for Shared Agents and Vocabulary ----------
class GlobalData(QObject):
    agentsChanged = pyqtSignal(list)
    vocabChanged = pyqtSignal(list)
    
    def __init__(self):
        super().__init__()
        self.agents = [{"name": "Default", "prompt": ""}]
        self.vocab = []
    
    def setAgents(self, agents):
        self.agents = agents
        self.agentsChanged.emit(self.agents)
    
    def setVocab(self, vocab):
        self.vocab = vocab
        self.vocabChanged.emit(self.vocab)
    
    def getAgents(self):
        return self.agents
    
    def getVocab(self):
        return self.vocab

global_data = GlobalData()  # Single global instance.

# ---------- Markdown Rendering Helper with Syntax Highlighting ----------
def render_markdown(md_text):
    html = markdown.markdown(md_text, extensions=['fenced_code', 'codehilite'])
    style = '''
    <style>
    pre code {
        font-family: "Courier New", Courier, monospace;
        background-color: #000000;
        color: #f8f8f2;
        padding: 10px;
        border: 1px solid #444;
        border-radius: 4px;
        display: block;
        white-space: pre-wrap;
    }
    </style>
    '''
    return style + html

# ---------- Worker Classes for Asynchronous LLM Calls ----------
class WorkerSignals(QObject):
    result = pyqtSignal(str)

class Worker(QRunnable):
    def __init__(self, question, llm):
        super().__init__()
        self.question = question
        self.llm = llm
        self.signals = WorkerSignals()
    
    def run(self):
        try:
            # Call the LLM as a callable instead of using .invoke
            answer = self.llm(self.question)
        except Exception as e:
            answer = "Error: " + str(e)
        self.signals.result.emit(answer)

# ---------- Dialog for Editing a Single Agent ----------
class AgentEditDialog(QDialog):
    def __init__(self, name="", prompt="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Agent")
        layout = QVBoxLayout(self)
        
        self.name_label = QLabel("Agent Name:")
        self.name_edit = QLineEdit(name)
        self.prompt_label = QLabel("System Prompt:")
        self.prompt_edit = QTextEdit(prompt)
        
        layout.addWidget(self.name_label)
        layout.addWidget(self.name_edit)
        layout.addWidget(self.prompt_label)
        layout.addWidget(self.prompt_edit)
        
        buttonLayout = QHBoxLayout()
        self.okButton = QPushButton("OK")
        self.cancelButton = QPushButton("Cancel")
        buttonLayout.addWidget(self.okButton)
        buttonLayout.addWidget(self.cancelButton)
        layout.addLayout(buttonLayout)
        
        self.okButton.clicked.connect(self.accept)
        self.cancelButton.clicked.connect(self.reject)
        
    def getData(self):
        return {"name": self.name_edit.text(), "prompt": self.prompt_edit.toPlainText()}

# ---------- Dialog to Manage Multiple Agents ----------
class AgentsDialog(QDialog):
    def __init__(self, agents, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manage Agents")
        self.agents = agents.copy()  # Work on a copy.
        self.resize(400, 300)
        layout = QVBoxLayout(self)
        
        self.listWidget = QListWidget()
        for agent in self.agents:
            self.listWidget.addItem(agent["name"])
        layout.addWidget(self.listWidget)
        
        btnLayout = QHBoxLayout()
        self.addButton = QPushButton("Add")
        self.editButton = QPushButton("Edit")
        self.deleteButton = QPushButton("Delete")
        btnLayout.addWidget(self.addButton)
        btnLayout.addWidget(self.editButton)
        btnLayout.addWidget(self.deleteButton)
        layout.addLayout(btnLayout)
        
        okCancelLayout = QHBoxLayout()
        self.okButton = QPushButton("OK")
        self.cancelButton = QPushButton("Cancel")
        okCancelLayout.addWidget(self.okButton)
        okCancelLayout.addWidget(self.cancelButton)
        layout.addLayout(okCancelLayout)
        
        self.addButton.clicked.connect(self.addAgent)
        self.editButton.clicked.connect(self.editAgent)
        self.deleteButton.clicked.connect(self.deleteAgent)
        self.okButton.clicked.connect(self.accept)
        self.cancelButton.clicked.connect(self.reject)
        
    def addAgent(self):
        dialog = AgentEditDialog(parent=self)
        if dialog.exec_() == QDialog.Accepted:
            agent = dialog.getData()
            self.agents.append(agent)
            self.listWidget.addItem(agent["name"])
            
    def editAgent(self):
        current_row = self.listWidget.currentRow()
        if current_row < 0:
            return
        agent = self.agents[current_row]
        dialog = AgentEditDialog(agent["name"], agent["prompt"], parent=self)
        if dialog.exec_() == QDialog.Accepted:
            new_agent = dialog.getData()
            self.agents[current_row] = new_agent
            self.listWidget.item(current_row).setText(new_agent["name"])
            
    def deleteAgent(self):
        current_row = self.listWidget.currentRow()
        if current_row < 0:
            return
        del self.agents[current_row]
        self.listWidget.takeItem(current_row)
        
    def getAgents(self):
        return self.agents

# ---------- Topic Tab Widget (Per-Tab Notes, Chat, with Global Agents & Vocabulary) ----------
class TopicTab(QWidget):
    # Signal emitted when a question is asked.
    questionAsked = pyqtSignal(str, object)
    
    def __init__(self, notes_text="", chat_history_text="", parent=None):
        super().__init__(parent)
        self.notes_text = notes_text
        self.chat_history_text = chat_history_text
        self.initUI()
        global_data.agentsChanged.connect(self.updateAgents)
        global_data.vocabChanged.connect(self.updateVocabTable)
    
    def initUI(self):
        main_layout = QHBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        
        # Left pane: User notes.
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Your notes here...")
        self.notes_edit.setText(self.notes_text)
        
        # Right pane: Chat and vocabulary.
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        
        # Top controls: Agent selection and clear conversation.
        top_layout = QHBoxLayout()
        self.agent_combo = QComboBox()
        self.agent_combo.addItems([agent["name"] for agent in global_data.getAgents()])
        self.manage_agents_button = QPushButton("Manage Agents")
        self.clear_chat_button = QPushButton("Clear Conversation")
        top_layout.addWidget(QLabel("Agent:"))
        top_layout.addWidget(self.agent_combo)
        top_layout.addWidget(self.manage_agents_button)
        top_layout.addWidget(self.clear_chat_button)
        right_layout.addLayout(top_layout)
        
        # Chat history area.
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setHtml(self.chat_history_text)
        right_layout.addWidget(self.chat_history)
        
        # Input area for questions.
        input_layout = QHBoxLayout()
        self.question_input = QLineEdit()
        self.question_input.setPlaceholderText("Type your question here...")
        self.send_button = QPushButton("Send")
        input_layout.addWidget(self.question_input)
        input_layout.addWidget(self.send_button)
        right_layout.addLayout(input_layout)
        
        # Vocabulary section.
        vocab_top_layout = QHBoxLayout()
        vocab_label = QLabel("Vocabulary:")
        self.add_vocab_button = QPushButton("Add Word")
        self.delete_vocab_button = QPushButton("Delete Word")
        vocab_top_layout.addWidget(vocab_label)
        vocab_top_layout.addStretch()
        vocab_top_layout.addWidget(self.add_vocab_button)
        vocab_top_layout.addWidget(self.delete_vocab_button)
        right_layout.addLayout(vocab_top_layout)
        
        # Vocabulary table (editable with vertical scrolling).
        self.vocab_table = QTableWidget()
        self.vocab_table.setColumnCount(2)
        self.vocab_table.setHorizontalHeaderLabels(["Word", "Definition"])
        self.vocab_table.setWordWrap(True)
        self.vocab_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        # Set a maximum height so that the table becomes scrollable when many rows exist.
        self.vocab_table.setMaximumHeight(250)
        header = self.vocab_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        right_layout.addWidget(self.vocab_table)
        
        self.updateVocabTable(global_data.getVocab())
        
        splitter.addWidget(self.notes_edit)
        splitter.addWidget(right_widget)
        main_layout.addWidget(splitter)
        
        # Connect signals.
        self.send_button.clicked.connect(self.handleQuestion)
        self.question_input.returnPressed.connect(self.handleQuestion)
        self.manage_agents_button.clicked.connect(self.openAgentsDialog)
        self.clear_chat_button.clicked.connect(self.clearConversation)
        self.add_vocab_button.clicked.connect(self.addVocabWord)
        self.delete_vocab_button.clicked.connect(self.deleteVocabWord)
        self.vocab_table.cellChanged.connect(self.onVocabCellChanged)
        
    def updateAgents(self, agents):
        self.agent_combo.blockSignals(True)
        self.agent_combo.clear()
        self.agent_combo.addItems([agent["name"] for agent in agents])
        self.agent_combo.blockSignals(False)
        
    def updateVocabTable(self, vocab):
        self.vocab_table.blockSignals(True)
        self.vocab_table.setRowCount(0)
        for item in vocab:
            row = self.vocab_table.rowCount()
            self.vocab_table.insertRow(row)
            self.vocab_table.setItem(row, 0, QTableWidgetItem(item.get("word", "")))
            self.vocab_table.setItem(row, 1, QTableWidgetItem(item.get("definition", "")))
        self.vocab_table.resizeRowsToContents()
        self.vocab_table.blockSignals(False)
    
    def onVocabCellChanged(self, row, column):
        vocab = self.getVocabData()
        global_data.setVocab(vocab)
    
    def clearConversation(self):
        self.chat_history.clear()
    
    def handleQuestion(self):
        question = self.question_input.text().strip()
        if question:
            user_html = f'<div style="color: blue;"><b>You:</b> {render_markdown(question)}</div>'
            self.chat_history.append(user_html)
            self.question_input.clear()
            agent_index = self.agent_combo.currentIndex()
            agents = global_data.getAgents()
            system_prompt = agents[agent_index].get("prompt", "") if 0 <= agent_index < len(agents) else ""
            full_query = f"{system_prompt}\nUser: {question}" if system_prompt else question
            self.questionAsked.emit(full_query, self)
            
    def appendLLMResponse(self, answer):
        llm_html = f'<div style="color: green;"><b>LLM:</b> {render_markdown(answer)}</div>'
        self.chat_history.append(llm_html)
        
    def addVocabWord(self):
        row = self.vocab_table.rowCount()
        self.vocab_table.insertRow(row)
        self.vocab_table.setItem(row, 0, QTableWidgetItem(""))
        self.vocab_table.setItem(row, 1, QTableWidgetItem(""))
        self.vocab_table.resizeRowsToContents()
        global_data.setVocab(self.getVocabData())
                
    def deleteVocabWord(self):
        row = self.vocab_table.currentRow()
        if row >= 0:
            self.vocab_table.removeRow(row)
            self.vocab_table.resizeRowsToContents()
            global_data.setVocab(self.getVocabData())
            
    def getVocabData(self):
        data = []
        for row in range(self.vocab_table.rowCount()):
            word_item = self.vocab_table.item(row, 0)
            def_item = self.vocab_table.item(row, 1)
            word = word_item.text() if word_item else ""
            definition = def_item.text() if def_item else ""
            data.append({"word": word, "definition": definition})
        return data
        
    def openAgentsDialog(self):
        dialog = AgentsDialog(global_data.getAgents(), parent=self)
        if dialog.exec_() == QDialog.Accepted:
            new_agents = dialog.getAgents()
            global_data.setAgents(new_agents)

# ---------- Custom QTabWidget with Deletion Confirmation ----------
class CustomTabWidget(QTabWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTabsClosable(True)
        self.tabCloseRequested.connect(self.confirmAndCloseTab)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.openContextMenu)
        
    def confirmAndCloseTab(self, index):
        reply = QMessageBox.question(self, 'Confirm Deletion',
                                     "Are you sure you want to delete this tab?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.removeTab(index)
        
    def openContextMenu(self, pos):
        index = self.tabBar().tabAt(pos)
        if index != -1:
            menu = QMenu()
            renameAction = QAction("Rename Tab", self)
            deleteAction = QAction("Delete Tab", self)
            renameAction.triggered.connect(lambda: self.renameTab(index))
            deleteAction.triggered.connect(lambda: self.confirmAndCloseTab(index))
            menu.addAction(renameAction)
            menu.addAction(deleteAction)
            menu.exec_(self.mapToGlobal(pos))
            
    def renameTab(self, index):
        current_name = self.tabText(index)
        new_name, ok = QInputDialog.getText(self, "Rename Tab", "New name:", text=current_name)
        if ok and new_name:
            self.setTabText(index, new_name)

# ---------- Main Window with Global Text Size Controls & Persistence ----------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Learning App")
        self.resize(1000, 600)
        self.threadpool = QThreadPool()
        self.fontSize = 12  # Global font size.
        
        self.tabs = CustomTabWidget()
        self.setCentralWidget(self.tabs)
        
        toolbar = self.addToolBar("Main")
        new_tab_action = QAction("New Tab", self)
        new_tab_action.triggered.connect(lambda: self.addNewTab())
        toolbar.addAction(new_tab_action)
        
        # Global text size controls.
        increase_font_action = QAction("A+", self)
        decrease_font_action = QAction("A-", self)
        increase_font_action.triggered.connect(self.increaseFont)
        decrease_font_action.triggered.connect(self.decreaseFont)
        toolbar.addAction(increase_font_action)
        toolbar.addAction(decrease_font_action)
        
        self.loadTabs()
        self.updateStyleSheet()
        
    def updateStyleSheet(self):
        self.setStyleSheet(f"""
        QWidget {{
            font-size: {self.fontSize}pt;
        }}
        QLineEdit, QTextEdit, QTableWidget {{
            border: 1px solid #444;
            background-color: #000;
            color: #FFF;
        }}
        QPushButton {{
            border: 1px solid #444;
            padding: 5px;
            background-color: #111;
            color: #FFF;
        }}
        QPushButton:hover {{
            background-color: #222;
        }}
        QHeaderView::section {{
            background-color: #000;
            padding: 4px;
            border: 1px solid #444;
        }}
        """)
    
    def increaseFont(self):
        self.fontSize += 1
        self.updateStyleSheet()
    
    def decreaseFont(self):
        if self.fontSize > 1:
            self.fontSize -= 1
            self.updateStyleSheet()
    
    def addNewTab(self, name="New Topic", notes_text="", chat_history_text=""):
        tab = TopicTab(notes_text, chat_history_text)
        tab.questionAsked.connect(self.startLLMQuery)
        index = self.tabs.addTab(tab, name)
        self.tabs.setCurrentIndex(index)
        
    def startLLMQuery(self, question, tab):
        worker = Worker(question, llm)
        worker.signals.result.connect(lambda answer: self.handleLLMResult(answer, tab))
        self.threadpool.start(worker)
        
    def handleLLMResult(self, answer, tab):
        tab.appendLLMResponse(answer)
        
    def closeEvent(self, event):
        self.saveTabs()
        event.accept()
        
    def saveTabs(self):
        tabs_data = []
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            tab_info = {
                "name": self.tabs.tabText(i),
                "notes": widget.notes_edit.toPlainText(),
                "chat_history": widget.chat_history.toHtml()
            }
            tabs_data.append(tab_info)
        data = {
            "tabs": tabs_data,
            "global": {
                "agents": global_data.getAgents(),
                "vocab": global_data.getVocab()
            }
        }
        try:
            with open("tabs_data.json", "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print("Error saving tabs:", e)
            
    def loadTabs(self):
        if os.path.exists("tabs_data.json"):
            try:
                with open("tabs_data.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                if "global" in data:
                    global_data.setAgents(data["global"].get("agents", [{"name": "Default", "prompt": ""}]))
                    global_data.setVocab(data["global"].get("vocab", []))
                for tab in data.get("tabs", []):
                    self.addNewTab(
                        tab["name"],
                        tab.get("notes", ""),
                        tab.get("chat_history", "")
                    )
            except Exception as e:
                print("Error loading tabs:", e)
                self.addNewTab("Topic 1")
        else:
            self.addNewTab("Topic 1")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # Jet-black dark mode palette.
    darkPalette = QPalette()
    darkPalette.setColor(QPalette.Window, QColor(0, 0, 0))
    darkPalette.setColor(QPalette.WindowText, QColor(255, 255, 255))
    darkPalette.setColor(QPalette.Base, QColor(0, 0, 0))
    darkPalette.setColor(QPalette.AlternateBase, QColor(0, 0, 0))
    darkPalette.setColor(QPalette.ToolTipBase, QColor(255, 255, 255))
    darkPalette.setColor(QPalette.ToolTipText, QColor(255, 255, 255))
    darkPalette.setColor(QPalette.Text, QColor(255, 255, 255))
    darkPalette.setColor(QPalette.Button, QColor(0, 0, 0))
    darkPalette.setColor(QPalette.ButtonText, QColor(255, 255, 255))
    darkPalette.setColor(QPalette.BrightText, QColor(255, 0, 0))
    darkPalette.setColor(QPalette.Link, QColor(42, 130, 218))
    darkPalette.setColor(QPalette.Highlight, QColor(42, 130, 218))
    darkPalette.setColor(QPalette.HighlightedText, QColor(0, 0, 0))
    app.setPalette(darkPalette)
    
    # Custom stylesheet for well-defined UI.
    app.setStyleSheet(f"""
    QWidget {{
        font-size: 12pt;
    }}
    QLineEdit, QTextEdit, QTableWidget {{
        border: 1px solid #444;
        background-color: #000;
        color: #FFF;
    }}
    QPushButton {{
        border: 1px solid #444;
        padding: 5px;
        background-color: #111;
        color: #FFF;
    }}
    QPushButton:hover {{
        background-color: #222;
    }}
    QHeaderView::section {{
        background-color: #000;
        padding: 4px;
        border: 1px solid #444;
    }}
    """)
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
