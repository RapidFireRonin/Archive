import sys
import os
import time
import json
import re
import tempfile
from os.path import join as pjoin

import cv2
import numpy as np
import mss
import pyautogui

from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QLabel, QLineEdit, QMessageBox, QComboBox
)
from PyQt5.QtGui import QPixmap, QImage
from PyQt5.QtCore import Qt

# Import your detection modules (they remain unchanged)
import detect_text.text_detection as text
import detect_compo.ip_region_proposal as ip
import detect_merge.merge as merge

from litellm import completion

def resize_height_by_longest_edge(img, resize_length=800):
    """Calculate the resized height based on the longest edge of the image."""
    height, width = img.shape[:2]
    return resize_length if height > width else int(resize_length * (height / width))

def extract_response_text(response_obj):
    """
    Extracts the message text from the LLM response.
    Supports responses with a 'choices' attribute containing a 'message' field,
    or falls back to converting the response to a string.
    """
    try:
        if hasattr(response_obj, "choices") and response_obj.choices:
            msg = response_obj.choices[0].message
            if hasattr(msg, "content") and msg.content:
                return msg.content
        return str(response_obj)
    except Exception:
        return str(response_obj)

def parse_json_response(response_str):
    """
    Try to parse the response string as JSON.
    If it doesn't start with '{', attempt to extract a JSON substring using regex.
    """
    response_str = response_str.strip()
    if not response_str:
        raise ValueError("Empty response string received from LLM.")
    if not response_str.startswith("{"):
        match = re.search(r"({.*})", response_str, re.DOTALL)
        if match:
            response_str = match.group(1)
        else:
            raise ValueError("No JSON object found in the response.")
    return json.loads(response_str)

class ScreenshotApp(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        # Using an output folder only for detection modules that require it.
        self.output_root = 'data/output'
        os.makedirs(self.output_root, exist_ok=True)
        self.screenshot_path = None
        self.detection_name = None

    def initUI(self):
        self.setWindowTitle("Interactive UI Workflow with LLM")
        self.layout = QVBoxLayout(self)

        # Dropdown for model selection
        self.model_dropdown = QComboBox(self)
        self.model_dropdown.addItem("openai/o3-mini")
        self.model_dropdown.addItem("groq/llama3-8b-8192")
        self.model_dropdown.addItem("claude-3-haiku-20240307")
        self.model_dropdown.addItem("claude-3-5-sonnet-20240620")
        self.layout.addWidget(QLabel("Select LLM Model:", self))
        self.layout.addWidget(self.model_dropdown)

        # Button to capture screenshot & process
        self.btn_capture = QPushButton("Capture Screenshot & Process", self)
        self.btn_capture.clicked.connect(self.capture_screenshot)
        self.layout.addWidget(self.btn_capture)

        # Input field for overall goal
        self.input_goal = QLineEdit(self)
        self.input_goal.setPlaceholderText("Enter your overall goal (e.g., 'Create a folder')")
        self.layout.addWidget(self.input_goal)

        # Button to start interactive workflow
        self.btn_start = QPushButton("Start Interactive Workflow", self)
        self.btn_start.clicked.connect(self.interactive_workflow)
        self.layout.addWidget(self.btn_start)

        # Button for a one-shot LLM decision & click (single step)
        self.btn_click = QPushButton("LLM Decide & Click (Single Step)", self)
        self.btn_click.clicked.connect(self.llm_decide_and_click)
        self.layout.addWidget(self.btn_click)

        # Label to display the processed image
        self.label_image = QLabel("Screenshot and processed image will appear here", self)
        self.label_image.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.label_image)

        self.resize(800, 600)

    def capture_screenshot(self):
        """
        Capture full screen using mss, write to a temporary file,
        and run the detection pipeline. The temporary file is removed after processing.
        """
        with mss.mss() as sct:
            monitor = sct.monitors[1]  # primary monitor
            screenshot = sct.grab(monitor)
            img = np.array(screenshot)
            img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        
        # Use a temporary file for the screenshot
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp_file:
            temp_path = tmp_file.name
            cv2.imwrite(temp_path, img)
        
        self.screenshot_path = temp_path
        self.run_detection_pipeline(self.screenshot_path)
        
        # Remove temporary screenshot file after processing
        try:
            os.remove(temp_path)
        except Exception as e:
            print(f"Warning: Unable to remove temporary file: {e}")

    def run_detection_pipeline(self, image_path):
        """Run OCR, component detection, and merge; then display the processed image."""
        key_params = {
            'min-grad': 10,
            'ffl-block': 5,
            'min-ele-area': 50,
            'merge-contained-ele': True,
            'merge-line-to-paragraph': False,
            'remove-bar': True
        }
        img = cv2.imread(image_path)
        if img is None:
            self.label_image.setText("Error: Unable to load the screenshot.")
            return

        resized_height = resize_height_by_longest_edge(img, resize_length=800)

        # Run OCR (Text Detection)
        ocr_output_dir = pjoin(self.output_root, 'ocr')
        os.makedirs(ocr_output_dir, exist_ok=True)
        text.text_detection(image_path, self.output_root, show=False, method='google')

        # Run Component Detection
        ip_output_dir = pjoin(self.output_root, 'ip')
        os.makedirs(ip_output_dir, exist_ok=True)
        classifier = None
        ip.compo_detection(image_path, self.output_root, key_params,
                           classifier=classifier, resize_by_height=resized_height, show=False)

        # Merge Detection Output
        merge_output_dir = pjoin(self.output_root, 'merge')
        os.makedirs(merge_output_dir, exist_ok=True)
        self.detection_name = os.path.splitext(os.path.basename(image_path))[0]
        compo_path = pjoin(self.output_root, 'ip', f"{self.detection_name}.json")
        ocr_path = pjoin(self.output_root, 'ocr', f"{self.detection_name}.json")
        merge.merge(image_path, compo_path, ocr_path, merge_output_dir,
                    is_remove_bar=key_params['remove-bar'],
                    is_paragraph=key_params['merge-line-to-paragraph'],
                    show=False)
        time.sleep(1)
        final_image_path = pjoin(self.output_root, 'merge', f"{self.detection_name}.png")
        if not os.path.exists(final_image_path):
            final_image_path = pjoin(self.output_root, 'merge', f"{self.detection_name}.jpg")
        if os.path.exists(final_image_path):
            final_img = cv2.imread(final_image_path)
            final_img = cv2.cvtColor(final_img, cv2.COLOR_BGR2RGB)
            height, width, channel = final_img.shape
            bytesPerLine = 3 * width
            qImg = QImage(final_img.data, width, height, bytesPerLine, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qImg)
            self.label_image.setPixmap(pixmap.scaled(self.label_image.size(), Qt.KeepAspectRatio))
        else:
            self.label_image.setText("Processed image not found.")

    def llm_decide_and_click(self):
        """
        Single-step: Use litellm with the selected LLM model to decide the next UI action,
        then perform the click.
        """
        instruction = self.input_goal.text().strip()
        if not instruction:
            QMessageBox.warning(self, "Input Required", "Please enter your overall goal.")
            return

        ocr_json_path = pjoin(self.output_root, 'ocr', f"{self.detection_name}.json")
        if not os.path.exists(ocr_json_path):
            QMessageBox.warning(self, "Data Missing", "OCR detection data not found.")
            return

        with open(ocr_json_path, 'r') as f:
            data = json.load(f)
        texts = data.get("texts", [])
        prompt = (
            "You are an assistant that decides the next UI action to achieve the following goal: "
            f"'{instruction}'.\n"
            "Below is a JSON array of detected UI elements, each with a 'content' field (OCR text) and "
            "bounding box coordinates with keys 'column_min', 'row_min', 'column_max', 'row_max':\n\n"
            f"{json.dumps(texts, indent=2)}\n\n"
            "Return a JSON object with exactly the keys 'left', 'top', 'right', 'bottom' for the bounding box, "
            "and optionally 'click_type' ('left' or 'right', defaulting to left)."
        )
        messages = [{"role": "user", "content": prompt}]
        model_name = self.model_dropdown.currentText()
        try:
            response_obj = completion(model=model_name, messages=messages)
            response_str = extract_response_text(response_obj).strip()
            if not response_str:
                raise ValueError("Empty message content received from LLM.")
            bbox = parse_json_response(response_str)
        except Exception as e:
            QMessageBox.critical(self, "LLM Error", f"Error during LLM call or response parsing: {e}")
            return

        left = bbox.get("left")
        top = bbox.get("top")
        right = bbox.get("right")
        bottom = bbox.get("bottom")
        click_type = bbox.get("click_type", "left").lower()
        if None in (left, top, right, bottom):
            QMessageBox.critical(self, "LLM Error", "Incomplete bounding box data from LLM.")
            return

        x_center = (left + right) // 2
        y_center = (top + bottom) // 2
        print(f"Executing {click_type} click at: ({x_center}, {y_center})")
        pyautogui.moveTo(x_center, y_center, duration=0.5)
        if click_type == "right":
            pyautogui.rightClick()
        else:
            pyautogui.click()

    def interactive_workflow(self):
        """
        Run an interactive workflow in which the LLM guides each step.
        At each iteration:
          1. Capture a new screenshot and update detection data.
          2. Prompt the LLM (with the overall goal and current OCR JSON) for the next UI action.
          3. Execute the action.
          4. Continue until the LLM returns an action of "complete".
        """
        goal = self.input_goal.text().strip()
        if not goal:
            QMessageBox.warning(self, "Input Required", "Please enter your overall goal.")
            return

        continue_workflow = True
        iteration = 1
        while continue_workflow:
            print(f"\n--- Interactive Step {iteration} ---")
            self.capture_screenshot()
            ocr_json_path = pjoin(self.output_root, 'ocr', f"{self.detection_name}.json")
            if not os.path.exists(ocr_json_path):
                QMessageBox.warning(self, "Data Missing", "OCR detection data not found.")
                break
            with open(ocr_json_path, 'r') as f:
                data = json.load(f)
            texts = data.get("texts", [])

            prompt = (
                "You are an assistant that guides a UI automation task step-by-step. "
                f"The overall goal is: '{goal}'.\n"
                "Below is the current OCR detection data as a JSON array of UI elements, "
                "each with a 'content' field and bounding box coordinates ('column_min', 'row_min', 'column_max', 'row_max'):\n\n"
                f"{json.dumps(texts, indent=2)}\n\n"
                "Assume you will be completing the full goal and plan accordingly. Intelligently provide the next UI action as a JSON object. The JSON object must have a key 'action' with value "
                "'click' (for clicking) or 'complete' (if the task is finished). If the action is 'click', also provide "
                "the keys 'left', 'top', 'right', 'bottom' for the bounding box of the target UI element and optionally "
                "'click_type' ('left' or 'right', default is left).\n"
                "For example, a valid response for a click action would be:\n"
                '{"action": "click", "left": 100, "top": 200, "right": 150, "bottom": 250, "click_type": "right"}\n'
                "If the task is complete, respond with:\n"
                '{"action": "complete"}'
            )
            messages = [{"role": "user", "content": prompt}]
            model_name = self.model_dropdown.currentText()
            try:
                response_obj = completion(model=model_name, messages=messages)
                response_str = extract_response_text(response_obj).strip()
                if not response_str:
                    raise ValueError("Empty message content received from LLM.")
                action_cmd = parse_json_response(response_str)
                print("LLM response:", action_cmd)
            except Exception as e:
                QMessageBox.critical(self, "LLM Error", f"Error during LLM call or response parsing: {e}")
                break

            if action_cmd.get("action") == "complete":
                QMessageBox.information(self, "Workflow Complete", "The interactive workflow is complete.")
                continue_workflow = False
            elif action_cmd.get("action") == "click":
                left = action_cmd.get("left")
                top = action_cmd.get("top")
                right = action_cmd.get("right")
                bottom = action_cmd.get("bottom")
                click_type = action_cmd.get("click_type", "left").lower()
                if None in (left, top, right, bottom):
                    QMessageBox.critical(self, "LLM Error", "Incomplete bounding box data from LLM.")
                    break
                x_center = (left + right) // 2
                y_center = (top + bottom) // 2
                print(f"Step {iteration}: Executing {click_type} click at ({x_center}, {y_center})")
                pyautogui.moveTo(x_center, y_center, duration=0.5)
                if click_type == "right":
                    pyautogui.rightClick()
                else:
                    pyautogui.click()
                time.sleep(0.001)
            else:
                QMessageBox.critical(self, "LLM Error", "Unrecognized action from LLM.")
                break

            iteration += 1

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ScreenshotApp()
    window.show()
    sys.exit(app.exec_())
