import sys
import json
import logging
import os
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton, QLineEdit, QTextEdit, QLabel, QInputDialog
from PyQt5.QtCore import QTimer, pyqtSlot
import pyautogui
import pygetwindow as gw
from openai import OpenAI

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Set the API key and model name
MODEL = "gpt-4o-mini"
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

MAX_ACTIONS = 5  # Maximum number of actions allowed
MAX_ELEMENTS = 50  # Maximum number of elements to send to the LLM

class DesktopAutomationUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LLM-powered Desktop Automation")
        self.setGeometry(100, 100, 800, 600)

        # Main widget and layout
        main_widget = QWidget()
        main_layout = QVBoxLayout()

        # Application input and Refresh button
        app_layout = QHBoxLayout()
        self.app_input = QLineEdit()
        self.app_input.setPlaceholderText("Enter application name")
        app_layout.addWidget(self.app_input)
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_app)
        app_layout.addWidget(self.refresh_button)
        main_layout.addLayout(app_layout)

        # Interactable elements list
        self.elements_list = QListWidget()
        main_layout.addWidget(QLabel("Interactable Elements:"))
        main_layout.addWidget(self.elements_list)

        # Main goal input
        self.main_goal_input = QTextEdit()
        self.main_goal_input.setPlaceholderText("Enter main goal")
        main_layout.addWidget(QLabel("Main Goal:"))
        main_layout.addWidget(self.main_goal_input)

        # LLM output
        self.llm_output = QTextEdit()
        self.llm_output.setReadOnly(True)
        main_layout.addWidget(QLabel("LLM Output:"))
        main_layout.addWidget(self.llm_output)

        # Action button
        self.action_button = QPushButton("Start Automation")
        self.action_button.clicked.connect(self.start_automation)
        main_layout.addWidget(self.action_button)

        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)

        # Store interactable elements and main goal
        self.interactable_elements = []
        self.main_goal = ""
        self.actions = []
        self.action_index = 0
        self.action_count = 0
        self.current_window = None

    @pyqtSlot()
    def refresh_app(self):
        app_name = self.app_input.text()
        windows = gw.getWindowsWithTitle(app_name)
        if windows:
            self.current_window = windows[0]
            self.current_window.activate()
            QTimer.singleShot(1000, self.update_elements_list)
        else:
            logging.error(f"No window found with title: {app_name}")

    def update_elements_list(self):
        if self.current_window:
            self.interactable_elements = []
            pyautogui.PAUSE = 0.1  # Set a small pause between actions
            
            # Get all UI elements
            for x in range(0, self.current_window.width, 50):
                for y in range(0, self.current_window.height, 50):
                    element = pyautogui.locateOnScreen('button.png', region=(self.current_window.left + x, self.current_window.top + y, 50, 50), confidence=0.8)
                    if element:
                        self.interactable_elements.append({
                            'type': 'button',
                            'position': (element.left, element.top),
                            'size': (element.width, element.height)
                        })
                    
                    # Add more checks for other UI elements (e.g., text fields, checkboxes)
            
            self.elements_list.clear()
            for idx, element in enumerate(self.interactable_elements[:MAX_ELEMENTS]):
                self.elements_list.addItem(f"{idx + 1}. {element['type']} at {element['position']}")
            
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
                    pyautogui.click(x=action['x'], y=action['y'])
                elif action['type'] == 'type':
                    pyautogui.typewrite(action['text'])
                elif action['type'] == 'press':
                    pyautogui.press(action['key'])
                elif action['type'] == 'move':
                    pyautogui.moveTo(x=action['x'], y=action['y'])
                elif action['type'] == 'drag':
                    pyautogui.dragTo(x=action['x'], y=action['y'], duration=action.get('duration', 0.5))
                elif action['type'] == 'scroll':
                    pyautogui.scroll(action['amount'])
                else:
                    raise ValueError(f"Unknown action type: {action['type']}")
                QTimer.singleShot(1000, self.handle_action_result)
            except Exception as e:
                logging.error(f"Error executing action: {str(e)}")
                self.handle_action_result()
        else:
            self.handle_action_result()

    def handle_action_result(self):
        logging.info("Action performed successfully")
        if self.action_index < len(self.actions) and self.action_count < MAX_ACTIONS:
            QTimer.singleShot(1000, self.execute_next_action)  # Delay before executing next action
        else:
            QTimer.singleShot(1000, self.update_elements_list)  # Update elements list after all actions

    def get_llm_decision(self, elements_data, main_goal):
        # Prepare the prompt for the LLM
        system_message = """You are an AI assistant capable of analyzing desktop applications and deciding on actions to take based on a main goal. 
        Your task is to interpret the list of interactable elements in a desktop application and the main goal, then decide on a series of next actions to take.
        Respond with a JSON array of objects, where each object is in the following format:
        {
            "type": "click" or "type" or "press" or "move" or "drag" or "scroll",
            "x": X-coordinate (for click, move, and drag actions),
            "y": Y-coordinate (for click, move, and drag actions),
            "text": "The text to type" (for type actions),
            "key": "The key to press" (for press actions, e.g., "enter", "tab", etc.),
            "duration": seconds (optional, for drag actions),
            "amount": scroll amount (for scroll actions, positive for up, negative for down)
        }"""

        user_message = f"""
        Main goal:
        {main_goal}

        Interactable elements in the current application (limited to {MAX_ELEMENTS} elements):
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
    window = DesktopAutomationUI()
    window.show()
    sys.exit(app.exec_())