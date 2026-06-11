import sys
import anthropic
import os
import pandas as pd
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QTextEdit, QLabel, QTableView
from PyQt5.QtGui import QColor, QTextCursor
from PyQt5.QtCore import QAbstractTableModel, Qt

# Initialize the Anthropic client
client = anthropic.Anthropic()

class PandasModel(QAbstractTableModel):
    def __init__(self, data):
        QAbstractTableModel.__init__(self)
        self._data = data

    def rowCount(self, parent=None):
        return self._data.shape[0]

    def columnCount(self, parent=None):
        return self._data.shape[1]

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid():
            if role == Qt.DisplayRole:
                return str(self._data.iloc[index.row(), index.column()])
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            if orientation == Qt.Horizontal:
                return self._data.columns[section]
            if orientation == Qt.Vertical:
                return str(self._data.index[section])
        return None

class LearningToolUI(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        # Set up the main layout
        main_layout = QVBoxLayout()

        # Create a horizontal layout for the topic input and send button
        topic_layout = QHBoxLayout()
        
        # Topic input field
        self.topic_input = QLineEdit()
        topic_layout.addWidget(QLabel("Enter Topic:"))
        topic_layout.addWidget(self.topic_input)

        # Create a send button for the topic
        self.send_button = QPushButton('Generate')
        self.send_button.clicked.connect(self.generate_knowledge)
        topic_layout.addWidget(self.send_button)
        
        main_layout.addLayout(topic_layout)

        # Create a text edit to display the comprehensive outline
        self.outline = QTextEdit()
        self.outline.setReadOnly(True)
        main_layout.addWidget(QLabel("Comprehensive Outline:"))
        main_layout.addWidget(self.outline)

        # Create a table for the vocabulary section
        self.vocabulary_table = QTableView()
        main_layout.addWidget(QLabel("Vocabulary:"))
        main_layout.addWidget(self.vocabulary_table)

        # Create a text edit to display main concept examples
        self.examples = QTextEdit()
        self.examples.setReadOnly(True)
        main_layout.addWidget(QLabel("Main Concept Examples:"))
        main_layout.addWidget(self.examples)

        # Set the layout
        self.setLayout(main_layout)

        # Set the window title and size
        self.setWindowTitle('Learning Tool')
        self.setGeometry(300, 300, 800, 600)

    def generate_knowledge(self):
        # Get the topic from the input field
        topic = self.topic_input.text()
        if not topic:
            return

        # Call the Anthropic API to generate the comprehensive outline
        try:
            response_outline = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                temperature=0.7,
                system="Generate a detailed and comprehensive outline about the topic.",
                messages=[
                    {"role": "user", "content": f"Generate a detailed and comprehensive outline about the topic '{topic}'."}
                ]
            )

            # Parse and display the outline
            if response_outline and response_outline.content:
                outline_text = " ".join(block.text for block in response_outline.content)
                self.outline.setText(outline_text)
            else:
                self.outline.setText("Error in generating outline")

            # Call the Anthropic API to generate the vocabulary list
            response_vocab = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                temperature=0.7,
                system="Generate a detailed vocabulary list about the topic.",
                messages=[
                    {"role": "user", "content": f"Generate a detailed vocabulary list about the topic '{topic}' with word definitions."}
                ]
            )

            # Parse and display the vocabulary
            if response_vocab and response_vocab.content:
                vocabulary_list = []
                for block in response_vocab.content:
                    text = block.text.strip()
                    if text.startswith("Here is a vocabulary list related to the topic"):
                        vocab_items = text.split("\n")[1:]  # Skip the first line
                        for vocab_item in vocab_items:
                            if ":" in vocab_item:
                                word, definition = vocab_item.split(":", 1)
                                vocabulary_list.append({"word": word.strip(), "definition": definition.strip()})

                # Convert vocabulary list to DataFrame and display
                df_vocab = pd.DataFrame(vocabulary_list)
                model = PandasModel(df_vocab)
                self.vocabulary_table.setModel(model)
            else:
                self.outline.setText("Error in generating vocabulary")

            # Call the Anthropic API to generate main concept examples
            response_examples = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                temperature=0.7,
                system="Generate examples of main concepts related to the topic.",
                messages=[
                    {"role": "user", "content": f"Generate examples of main concepts related to the topic '{topic}'."}
                ]
            )

            # Parse and display the main concept examples
            if response_examples and response_examples.content:
                examples_text = " ".join(block.text for block in response_examples.content)
                self.examples.setText(examples_text)
            else:
                self.examples.setText("Error in generating examples")

        except Exception as e:
            self.outline.setText(f"Error: {e}")

def main():
    app = QApplication(sys.argv)
    learning_tool_ui = LearningToolUI()
    learning_tool_ui.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
