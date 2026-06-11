# gamepad_controller.py

import sys
import threading
import json
import time
import os
import base64
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout,
    QHBoxLayout, QLineEdit, QLabel, QTextEdit
)
from PyQt5.QtCore import QTimer, pyqtSignal, QObject
import pygame
from pynput.mouse import Controller as MouseController, Button
from pynput.keyboard import Controller as KeyboardController, Key, Listener
from PIL import ImageGrab
import logging
from openai import OpenAI
client = OpenAI()


# Configure logging to output messages to the console
logging.basicConfig(
    level=logging.INFO,  # Set the logging level to INFO
    format='%(asctime)s - %(levelname)s - %(message)s',  # Define the log message format
    handlers=[
        logging.StreamHandler(sys.stdout)  # Output logs to stdout
    ]
)

# Create a logger instance
logger = logging.getLogger(__name__)

class Communicate(QObject):
    display_message = pyqtSignal(str)
    display_error = pyqtSignal(str)

# Initialize OpenAI client with API key
OpenAI.api_key = os.getenv('OPENAI_API_KEY')
if not OpenAI.api_key:
    raise ValueError("OpenAI API key not found in environment variables.")

def encode_image(image_path):
    """
    Encodes the image at the given path to a Base64 string.

    :param image_path: Path to the image file.
    :return: Base64-encoded string of the image.
    """
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

class GamepadController(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()

        # Initialize communication signals
        self.comm = Communicate()
        self.comm.display_message.connect(self.display_message)
        self.comm.display_error.connect(self.display_error)

        self.mouse = MouseController()
        self.keyboard = KeyboardController()

        pygame.init()
        pygame.joystick.init()
        self.joystick = None

        # Mouse movement parameters
        self.deadzone = 0.2           # Joystick deadzone to prevent drift
        self.mouse_sensitivity = 15   # Adjust for natural movement
        self.max_mouse_speed = 25     # Cap the maximum mouse movement speed

        self.timer = QTimer()
        self.timer.timeout.connect(self.map_gamepad)
        self.running = False

        # Threading event to handle safety stop
        self.stop_event = threading.Event()

        # Start the keyboard listener for safety stop
        self.keyboard_listener = Listener(on_press=self.on_key_press)
        self.keyboard_listener.start()

    def initUI(self):
        self.setWindowTitle('Gamepad Mouse and Keyboard Controller')
        layout = QVBoxLayout()

        # Start and Stop buttons
        button_layout = QHBoxLayout()
        self.start_button = QPushButton('Start Mapping', self)
        self.start_button.clicked.connect(self.start_mapping)
        button_layout.addWidget(self.start_button)

        self.stop_button = QPushButton('Stop Mapping', self)
        self.stop_button.clicked.connect(self.stop_mapping)
        button_layout.addWidget(self.stop_button)

        layout.addLayout(button_layout)

        # Prompt input
        prompt_label = QLabel("Enter your command:")
        layout.addWidget(prompt_label)

        prompt_layout = QHBoxLayout()
        self.prompt_input = QLineEdit(self)
        self.prompt_input.setPlaceholderText("Type your request here...")
        prompt_layout.addWidget(self.prompt_input)

        self.send_button = QPushButton('Send', self)
        self.send_button.clicked.connect(self.send_prompt)
        prompt_layout.addWidget(self.send_button)

        layout.addLayout(prompt_layout)

        # Response display
        response_label = QLabel("ChatGPT Response:")
        layout.addWidget(response_label)

        self.response_display = QTextEdit(self)
        self.response_display.setReadOnly(True)
        layout.addWidget(self.response_display)

        self.setLayout(layout)
        self.show()

    def start_mapping(self):
        if not self.running:
            if pygame.joystick.get_count() == 0:
                self.comm.display_message.emit("No gamepad detected.")
                return

            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            gamepad_name = self.joystick.get_name()
            self.comm.display_message.emit(f"Connected to gamepad: {gamepad_name}")

            self.running = True
            self.timer.start(16)  # Approximately 60 times per second
            self.comm.display_message.emit("Mapping started.")

    def stop_mapping(self):
        if self.running:
            self.timer.stop()
            self.running = False
            self.comm.display_message.emit("Mapping stopped.")

    def map_gamepad(self):
        for event in pygame.event.get():
            if event.type == pygame.JOYBUTTONDOWN:
                self.handle_button_press(event.button)
            elif event.type == pygame.JOYBUTTONUP:
                self.handle_button_release(event.button)
            elif event.type == pygame.JOYHATMOTION:
                self.handle_hat_motion(event.hat, event.value)

        self.handle_axis_motion()

    def handle_button_press(self, button):
        self.comm.display_message.emit(f"Button pressed: {button}")
        # Map gamepad buttons to actions
        if button == 0:  # A button -> Mouse left click
            self.mouse.press(Button.left)
        elif button == 1:  # B button -> Mouse right click
            self.mouse.press(Button.right)
        elif button == 2:  # X button
            self.keyboard.press('f')
        elif button == 3:  # Y button
            self.keyboard.press('q')
        elif button == 4:  # Left Bumper
            self.keyboard.press(Key.shift)
        elif button == 5:  # Right Bumper
            self.keyboard.press(Key.ctrl)
        elif button == 6:  # Back button
            self.keyboard.press(Key.esc)
        elif button == 7:  # Start button
            self.keyboard.press(Key.enter)
        elif button == 8:  # Left stick click
            self.keyboard.press('c')  # Example mapping
        elif button == 9:  # Right stick click
            self.keyboard.press('v')  # Example mapping
        # Add more mappings as needed

    def handle_button_release(self, button):
        self.comm.display_message.emit(f"Button released: {button}")
        # Release the actions
        if button == 0:
            self.mouse.release(Button.left)
        elif button == 1:
            self.mouse.release(Button.right)
        elif button == 2:
            self.keyboard.release('f')
        elif button == 3:
            self.keyboard.release('q')
        elif button == 4:
            self.keyboard.release(Key.shift)
        elif button == 5:
            self.keyboard.release(Key.ctrl)
        elif button == 6:
            self.keyboard.release(Key.esc)
        elif button == 7:
            self.keyboard.release(Key.enter)
        elif button == 8:
            self.keyboard.release('c')
        elif button == 9:
            self.keyboard.release('v')
        # Add more mappings as needed

    def handle_axis_motion(self):
        # Get the joystick axes for left stick
        axis_x = self.joystick.get_axis(0)  # Left stick horizontal
        axis_y = self.joystick.get_axis(1)  # Left stick vertical

        # Apply deadzone
        if abs(axis_x) < self.deadzone:
            axis_x = 0
        if abs(axis_y) < self.deadzone:
            axis_y = 0

        # Calculate mouse movement
        dx = axis_x * self.mouse_sensitivity
        dy = -axis_y * self.mouse_sensitivity  # Invert axis_y to fix up/down inversion

        # Cap the mouse speed
        dx = max(min(dx, self.max_mouse_speed), -self.max_mouse_speed)
        dy = max(min(dy, self.max_mouse_speed), -self.max_mouse_speed)

        # Move the mouse if there is significant movement
        if dx != 0 or dy != 0:
            self.mouse.move(dx, dy)

    def handle_hat_motion(self, hat, value):
        self.comm.display_message.emit(f"Hat {hat} moved to {value}")
        # Map D-Pad directions to keyboard keys
        if value == (0, 1):  # Up
            self.keyboard.press('w')
        elif value == (0, -1):  # Down
            self.keyboard.press('s')
        elif value == (-1, 0):  # Left
            self.keyboard.press('a')
        elif value == (1, 0):  # Right
            self.keyboard.press('d')
        elif value == (0, 0):  # Center (release)
            self.keyboard.release('w')
            self.keyboard.release('a')
            self.keyboard.release('s')
            self.keyboard.release('d')

    def send_prompt(self):
        prompt = self.prompt_input.text().strip()
        if prompt:
            self.comm.display_message.emit(f"User Prompt: {prompt}")
            threading.Thread(target=self.process_prompt, args=(prompt,), daemon=True).start()
            self.prompt_input.clear()

    def process_prompt(self, prompt):
        try:
            # Check if stop_event is set before starting
            if self.stop_event.is_set():
                self.comm.display_message.emit("Process stopped by user.")
                return

            # Step 1: Capture screenshot
            screenshot_path = self.capture_screenshot()

            # Step 2: Encode screenshot in base64
            screenshot_b64 = encode_image(screenshot_path)

            # Step 3: Send prompt and screenshot to ChatGPT API
            actions = self.send_to_chatgpt(prompt, screenshot_b64)

            # Optional: Remove the temporary screenshot file
            if os.path.exists(screenshot_path):
                os.remove(screenshot_path)

            # Step 4: Execute actions
            if actions:
                for action in actions:
                    if self.stop_event.is_set():
                        self.comm.display_message.emit("Process stopped by user.")
                        break

                    self.execute_action(action)
                    time.sleep(0.5)  # Small delay between actions
            else:
                self.comm.display_message.emit("No actions received from ChatGPT.")

        except Exception as e:
            self.comm.display_error.emit(f"Error processing prompt: {e}")

    def capture_screenshot(self):
        """
        Captures the entire screen and saves it temporarily.

        :return: Path to the temporary screenshot file.
        """
        # Capture the entire screen
        screenshot = ImageGrab.grab()

        # Save screenshot temporarily without resizing
        temp_image_path = "temp_screenshot.jpg"
        screenshot.save(temp_image_path, format="JPEG", quality=95)  # Higher quality for clarity

        return temp_image_path


    def send_to_chatgpt(self, prompt, screenshot_b64):
        """
        Sends the user prompt and Base64-encoded image to ChatGPT and retrieves actions.

        :param prompt: User's textual prompt.
        :param screenshot_b64: Base64-encoded string of the screenshot.
        :return: List of actions or None if failed.
        """
        try:
            # Prepare the messages with refined prompt constraints
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"Based on this image, {prompt} "
                        "Output a list of valid JSON actions to complete the given task. "
                        "Each action should be a JSON object with an 'action' key specifying the type of action "
                        "and additional keys as needed. "
                        "Map the 'a' and 'b' buttons to left and right mouse clicks respectively. "
                        "Do not include any explanations, comments, or code blocks. "
                        "Provide only the JSON array without any surrounding text, markdown, or formatting. "
                        "For example, respond like this:\n"
                        "[\n"
                        "    {\n"
                        "        \"action\": \"move_mouse\",\n"
                        "        \"x\": 100,\n"
                        "        \"y\": 250\n"
                        "    },\n"
                        "    {\n"
                        "        \"action\": \"click\",\n"
                        "        \"button\": \"a\"\n"
                        "    }\n"
                        "]\n",
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{screenshot_b64}",
                                "detail": "high"  # Set detail level as needed: 'low', 'high', or 'auto'
                            },
                        },
                    ],
                }
            ]

            # Make the API call using the correct model name
            response = client.chat.completions.create(
                model="gpt-4o",  # Use your specified model name
                messages=messages,
                max_tokens=300
            )

            # Extract the assistant's reply
            assistant_reply = response.choices[0].message.content.strip()
            self.comm.display_message.emit(f"ChatGPT Response: {assistant_reply}")

            # Remove code block markers if present (handles ```json or ```python or any other)
            if assistant_reply.startswith("```") and assistant_reply.endswith("```"):
                # Find the first newline after ```
                first_newline = assistant_reply.find("\n")
                if first_newline != -1:
                    assistant_reply = assistant_reply[first_newline+1:-3].strip()
                else:
                    assistant_reply = assistant_reply[3:-3].strip()

            # Additionally, remove any remaining backticks or markdown formatting
            assistant_reply = assistant_reply.replace("```json", "").replace("```python", "").replace("```", "").strip()

            # Parse JSON from the assistant's reply
            try:
                actions = json.loads(assistant_reply)
                if isinstance(actions, list):
                    return actions
                elif isinstance(actions, dict) and "actions" in actions and isinstance(actions["actions"], list):
                    return actions["actions"]
                else:
                    self.comm.display_error.emit("Expected a list of actions from ChatGPT.")
                    return None
            except json.JSONDecodeError:
                self.comm.display_error.emit("Failed to parse JSON from ChatGPT response.")
                return None

        
        except Exception as e:
            self.comm.display_error.emit(f"Error: {e}")
            return None

    def execute_action(self, action):
        """
        Executes an action based on the action dictionary.
        Supported actions: move_mouse, move, click, keypress, scroll
        """
        action_type = action.get("action")
        if action_type == "move_mouse":
            position = action.get("position", {})
            x = position.get("x", 0)
            y = position.get("y", 0)
            # Validate coordinates
            screen_width, screen_height = self.get_screen_resolution()
            x = max(0, min(x, screen_width - 1))
            y = max(0, min(y, screen_height - 1))
            self.mouse.position = (x, y)
            self.comm.display_message.emit(f"Mouse moved to ({x}, {y})")
        elif action_type == "move":
            dx = action.get("x", 0)
            dy = action.get("y", 0)
            self.mouse.move(dx, dy)
            self.comm.display_message.emit(f"Mouse moved by ({dx}, {dy})")
        elif action_type == "click":
            button = action.get("button", "left")
            if button == "a":
                self.mouse.click(Button.left, 1)
                self.comm.display_message.emit("Mouse left click")
            elif button == "b":
                self.mouse.click(Button.right, 1)
                self.comm.display_message.emit("Mouse right click")
        elif action_type == "keypress":
            key = action.get("key")
            if key:
                if len(key) == 1:
                    self.keyboard.press(key)
                    self.keyboard.release(key)
                    self.comm.display_message.emit(f"Key '{key}' pressed and released")
                else:
                    # Handle special keys
                    try:
                        special_key = getattr(Key, key.lower())
                        self.keyboard.press(special_key)
                        self.keyboard.release(special_key)
                        self.comm.display_message.emit(f"Special Key '{key}' pressed and released")
                    except AttributeError:
                        self.comm.display_error.emit(f"Unknown key: {key}")
        elif action_type == "scroll":
            dx = action.get("dx", 0)
            dy = action.get("dy", 0)
            self.mouse.scroll(dx, dy)
            self.comm.display_message.emit(f"Mouse scrolled by ({dx}, {dy})")
        # Add more action types as needed

    def on_key_press(self, key):
        try:
            if key.char == '\\':
                self.comm.display_message.emit("Safety stop activated.")
                self.stop_event.set()
                self.stop_mapping()
        except AttributeError:
            pass  # Handle special keys if necessary

    def closeEvent(self, event):
        self.stop_mapping()
        self.stop_event.set()
        pygame.quit()
        self.keyboard_listener.stop()
        event.accept()

    def display_message(self, message):
        logger.info(message)
        self.response_display.append(message)

    def display_error(self, error_message):
        logger.error(error_message)
        self.response_display.append(f"Error: {error_message}")

    def get_screen_resolution(self):
        # Get screen resolution using pygame
        display_info = pygame.display.Info()
        return display_info.current_w, display_info.current_h

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = GamepadController()
    sys.exit(app.exec_())
