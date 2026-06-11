import sys
import os
import requests
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QLineEdit, QPushButton, QTextEdit, QLabel, QTabWidget, QMessageBox
from PyQt6.QtCore import Qt

class WolframAlphaCalculator:
    def __init__(self):
        self.base_url = "https://www.wolframalpha.com/api/v1/llm-api"
        self.appid = os.getenv("WOLFRAM_ALPHA_APPID")  # Ensure this is correctly set in your environment

    def query(self, input_query, language='en'):
        if not self.appid:
            raise ValueError("Wolfram Alpha API key (WOLFRAM_ALPHA_APPID) is missing.")

        if language != 'en':
            input_query = self.translate_to_english(input_query, language)

        simplified_query = self.simplify_query(input_query)
        query_url = f"{self.base_url}?input={self.url_encode(simplified_query)}&appid={self.appid}"
        
        try:
            response = requests.get(query_url)
            response.raise_for_status()  # Raises an HTTPError if the HTTP request returned an unsuccessful status code

            if response.headers.get('Content-Type', '').startswith('text/plain'):
                formatted_response = self.process_plain_text_response(response.text)

                if language != 'en':
                    formatted_response = self.translate_to_original(formatted_response, language)

                return formatted_response
            else:
                raise Exception(f"Unexpected response format. Content-Type: {response.headers.get('Content-Type')}")

        except requests.exceptions.RequestException as e:
            raise Exception(f"Network error occurred: {str(e)}")

        except Exception as e:
            raise Exception(f"An error occurred while processing the query: {str(e)}")

    def url_encode(self, query):
        return query.replace(" ", "+")

    def process_plain_text_response(self, response_text):
        lines = response_text.strip().split("\n")
        result = []
        current_section = None

        for line in lines:
            if line.startswith("Query:"):
                current_section = "Query"
                result.append(f"\n**{line.strip()}**")
            elif line.startswith("Result:"):
                current_section = "Result"
                result.append(f"\n**{line.strip()}**")
            elif line.startswith("Input interpretation:"):
                current_section = "Input interpretation"
                result.append(f"\n**{line.strip()}**")
            elif line.startswith("Images:"):
                current_section = "Images"
                result.append(f"\n**{line.strip()}**")
            elif "image:" in line:
                result.append(f"![Image]({line.split(': ')[1].strip()})")
            elif "Wolfram Language code" in line:
                result.append(f"\n**{line.strip()}**")
            elif current_section:
                result.append(f"{line.strip()}")

        return "\n".join(result)

    def simplify_query(self, query):
        query = query.lower()
        if "how many people live in" in query:
            country = query.split("how many people live in")[-1].strip()
            return f"{country} population"
        return query

class WolframAlphaApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.calculator = WolframAlphaCalculator()
        self.initUI()

    def initUI(self):
        self.setWindowTitle('Wolfram Alpha Query App')

        self.setStyleSheet("""
            QWidget {
                font-size: 14px;
                background-color: #ffffff;
            }
            QTabWidget::pane {
                border: 1px solid #cccccc;
                background: white;
            }
            QTabWidget::tab-bar {
                left: 5px;
            }
            QTabBar::tab {
                background: #f0f0f0;
                border: 1px solid #cccccc;
                padding: 5px;
                min-width: 50px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                border-bottom-color: #ffffff;
            }
            QComboBox {
                background-color: #f0f0f0;
                color: #333333;
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 5px;
            }
            QComboBox QAbstractItemView {
                background-color: #ffffff;
                color: #333333;
                selection-background-color: #007bff;
                selection-color: white;
                border: 1px solid #ccc;
            }
            QLineEdit, QTextEdit {
                border: 1px solid #ccc;
                border-radius: 4px;
                padding: 8px;
                font-size: 14px;
                background-color: #f0f0f0;
                color: #333333;
            }
            QPushButton {
                background-color: #007bff;
                color: white;
                padding: 10px;
                border-radius: 4px;
                border: none;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QLabel {
                color: #333333;
            }
        """)

        widget = QWidget()
        layout = QVBoxLayout()

        self.input_label = QLabel("Enter your query:")
        layout.addWidget(self.input_label)

        self.input_field = QLineEdit()
        layout.addWidget(self.input_field)

        self.query_button = QPushButton("Send Query")
        self.query_button.clicked.connect(self.send_query)
        layout.addWidget(self.query_button)

        self.result_area = QTextEdit()
        self.result_area.setReadOnly(True)
        layout.addWidget(self.result_area)

        widget.setLayout(layout)
        self.setCentralWidget(widget)

    def send_query(self):
        query = self.input_field.text()
        if not query:
            QMessageBox.warning(self, "Input Error", "Please enter a query.")
            return

        try:
            result = self.calculator.query(query)
            self.result_area.setPlainText(result)
        except ValueError as ve:
            QMessageBox.critical(self, "API Key Error", str(ve))
        except Exception as e:
            QMessageBox.critical(self, "Query Error", str(e))

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = WolframAlphaApp()
    window.show()
    sys.exit(app.exec())
