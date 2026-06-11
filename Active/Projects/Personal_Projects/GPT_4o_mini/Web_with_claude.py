import sys
import json
import logging
import os
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton, QLineEdit, QTextEdit, QLabel, QInputDialog
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtCore import QUrl, pyqtSlot, QTimer
from PyQt5.QtWebChannel import QWebChannel
from openai import OpenAI

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Set the API key and model name
MODEL = "gpt-4-0125-preview"
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

MAX_ACTIONS = 5  # Maximum number of actions allowed
MAX_ELEMENTS = 50  # Maximum number of elements to send to the LLM

class WebAutomationUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LLM-powered Web Automation")
        self.setGeometry(100, 100, 1200, 800)

        # Main widget and layout
        main_widget = QWidget()
        main_layout = QHBoxLayout()

        # Browser view
        self.browser_view = QWebEngineView()
        main_layout.addWidget(self.browser_view, 2)

        # Set up web channel for communication with the web page
        self.channel = QWebChannel()
        self.page = self.browser_view.page()
        self.page.setWebChannel(self.channel)

        # Right panel
        right_panel = QWidget()
        right_layout = QVBoxLayout()

        # URL input and Go button
        url_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter URL")
        url_layout.addWidget(self.url_input)
        self.go_button = QPushButton("Go")
        self.go_button.clicked.connect(self.load_url)
        url_layout.addWidget(self.go_button)
        right_layout.addLayout(url_layout)

        # Interactable elements list
        self.elements_list = QListWidget()
        right_layout.addWidget(QLabel("Interactable Elements:"))
        right_layout.addWidget(self.elements_list)

        # Main goal input
        self.main_goal_input = QTextEdit()
        self.main_goal_input.setPlaceholderText("Enter main goal")
        right_layout.addWidget(QLabel("Main Goal:"))
        right_layout.addWidget(self.main_goal_input)

        # LLM output
        self.llm_output = QTextEdit()
        self.llm_output.setReadOnly(True)
        right_layout.addWidget(QLabel("LLM Output:"))
        right_layout.addWidget(self.llm_output)

        # Action button
        self.action_button = QPushButton("Start Automation")
        self.action_button.clicked.connect(self.start_automation)
        right_layout.addWidget(self.action_button)

        right_panel.setLayout(right_layout)
        main_layout.addWidget(right_panel, 1)

        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)

        # Connect signals
        self.browser_view.loadFinished.connect(self.on_page_load)

        # Store interactable elements and main goal
        self.interactable_elements = []
        self.main_goal = ""
        self.actions = []
        self.action_index = 0
        self.action_count = 0

    @pyqtSlot()
    def load_url(self):
        url = self.url_input.text()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        self.browser_view.setUrl(QUrl(url))

    @pyqtSlot(bool)
    def on_page_load(self, ok):
        if ok:
            QTimer.singleShot(1000, self.update_elements_list)  # Wait a bit for dynamic content to load
        else:
            logging.error("Page failed to load")

    def update_elements_list(self):
        js = """
        (function() {
            var elements = document.querySelectorAll('button, a, input, select, textarea');
            var elementsData = [];
            elements.forEach(function(el) {
                elementsData.push({
                    tagName: el.tagName,
                    id: el.id,
                    class: el.className,
                    name: el.name,
                    type: el.type,
                    text: el.textContent.trim(),
                    href: el.href,
                    value: el.value,
                    xpath: getXPath(el)
                });
            });
            
            function getXPath(element) {
                if (element.id !== '')
                    return 'id("' + element.id + '")';
                if (element === document.body)
                    return element.tagName;

                var ix = 0;
                var siblings = element.parentNode.childNodes;
                for (var i = 0; i < siblings.length; i++) {
                    var sibling = siblings[i];
                    if (sibling === element)
                        return getXPath(element.parentNode) + '/' + element.tagName + '[' + (ix + 1) + ']';
                    if (sibling.nodeType === 1 && sibling.tagName === element.tagName)
                        ix++;
                }
            }
            
            return JSON.stringify(elementsData);
        })();
        """
        self.page.runJavaScript(js, self.handle_elements_data)

    def handle_elements_data(self, result):
        self.interactable_elements = json.loads(result)
        self.elements_list.clear()
        for element in self.interactable_elements:
            self.elements_list.addItem(f"{element['tagName']} - {element['text'] or element['name'] or element['id'] or 'No identifier'}")
        logging.info(f"Collected {len(self.interactable_elements)} interactable elements")
        
        # If we're in the middle of automation, continue with the next step
        if self.action_index < len(self.actions):
            self.execute_next_action()
        elif self.main_goal:
            self.plan_next_actions()

    @pyqtSlot()
    def start_automation(self):
        self.main_goal = self.main_goal_input.toPlainText()
        self.action_count = 0
        self.plan_next_actions()

    def plan_next_actions(self):
        if self.action_count >= MAX_ACTIONS:
            self.llm_output.setPlainText("Maximum number of actions reached. Automation stopped.")
            return

        # Call LLM API for decision making
        llm_response = self.get_llm_decision(self.interactable_elements[:MAX_ELEMENTS], self.main_goal)
        self.llm_output.setPlainText(llm_response)

        # Log the raw response for debugging
        logging.info(f"LLM response: {llm_response}")

        # Clean up the response
        llm_response = llm_response.strip().strip('```json').strip('```').strip()

        # Parse LLM response and set actions
        try:
            self.actions = json.loads(llm_response)
            self.action_index = 0
            self.execute_next_action()
        except json.JSONDecodeError as e:
            logging.error(f"Error decoding JSON: {str(e)}")
        except Exception as e:
            logging.error(f"Error setting actions: {str(e)}")

    def execute_next_action(self):
        if self.action_index < len(self.actions) and self.action_count < MAX_ACTIONS:
            action = self.actions[self.action_index]
            self.action_index += 1
            self.action_count += 1
            try:
                if action['type'] == 'click':
                    js = f"document.evaluate('{action['xpath']}', document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue.click();"
                    self.page.runJavaScript(js, self.handle_action_result)
                elif action['type'] == 'input':
                    js = f"""
                        var element = document.evaluate('{action['xpath']}', document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue;
                        element.value = '{action['value']}';
                        element.dispatchEvent(new Event('input', {{ bubbles: true }}));
                        element.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    """
                    self.page.runJavaScript(js, self.handle_action_result)
                elif action['type'] == 'keyboard' and action['value'].lower() == 'enter':
                    js = """
                        var evt = new KeyboardEvent('keydown', {'key': 'Enter', 'code': 'Enter', 'keyCode': 13, 'which': 13, 'bubbles': true});
                        document.activeElement.dispatchEvent(evt);
                    """
                    self.page.runJavaScript(js, self.handle_action_result)
                else:
                    raise ValueError(f"Unknown action type: {action['type']}")
            except Exception as e:
                logging.error(f"Error executing action: {str(e)}")
                self.handle_action_result()
        else:
            self.handle_action_result()

    def handle_action_result(self, result=None):
        logging.info("Action performed successfully")
        if self.action_index < len(self.actions) and self.action_count < MAX_ACTIONS:
            QTimer.singleShot(1000, self.execute_next_action)  # Delay before executing next action
        else:
            QTimer.singleShot(1000, self.update_elements_list)  # Update elements list after all actions

    def get_llm_decision(self, elements_data, main_goal):
        # Prepare the prompt for the LLM
        system_message = """You are an AI assistant capable of analyzing web pages and deciding on actions to take based on a main goal. 
        Your task is to interpret the list of interactable elements on a web page and the main goal, then decide on a series of next actions to take. Be sure to add commands to press enter after typing in a search bar before taking the next step.
        Respond with a JSON array of objects, where each object is in the following format:
        {
            "type": "click" or "input" or "keyboard",
            "xpath": "The XPath of the element to interact with (if applicable)",
            "value": "The value to input (for input actions) or the key to press (for keyboard actions)"
        }"""

        user_message = f"""
        Main goal:
        {main_goal}

        Interactable elements on the current web page (limited to {MAX_ELEMENTS} elements):
        {json.dumps(elements_data, indent=2)}

        Based on this information and the main goal, what actions should be taken next?
        """

        try:
            completion = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": user_message}
                ]
            )
            return completion.choices[0].message.content
        except Exception as e:
            logging.error(f"Error calling LLM API: {str(e)}")
            return json.dumps([{"error": "Failed to get LLM decision"}])

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = WebAutomationUI()
    window.show()
    sys.exit(app.exec_())