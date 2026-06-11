#!/usr/bin/env python
"""
Windows 11 UI Automation using YOLO (via inference-sdk), OCR, mss, PyAutoGUI, and a PyQt5 UI.

Requirements:
    pip install PyQt5 mss pyautogui opencv-python pillow numpy pytesseract transformers torch inference-sdk supervision

Also install Tesseract OCR on Windows (e.g., from https://github.com/UB-Mannheim/tesseract/wiki)
and adjust the pytesseract.pytesseract.tesseract_cmd path if necessary.

Ensure your ROBOFLOW_API_KEY environment variable is set.
"""

import os
import sys
import tempfile
import numpy as np
import pyautogui
import mss
import cv2
import pytesseract
from PIL import Image
from PyQt5 import QtWidgets, QtCore

# Import InferenceHTTPClient from inference-sdk and Supervision for YOLO inference
from inference_sdk import InferenceHTTPClient
import supervision as sv

# -------------------------
# Global configuration
# -------------------------
DEFAULT_CONFIDENCE_THRESHOLD = 0.80  # Default detection confidence threshold (80%)
TARGET_DESCRIPTION_DEFAULT = "your target text"  # Default target text to look for; change as needed

# Set path to Tesseract executable (update to your installation path)
pytesseract.pytesseract.tesseract_cmd = r"C:\Users\Garrett\Desktop\HIERARCHY\Projects\Essential Programs\tesseract\tesseract.exe"

# Ensure PyAutoGUI failsafe is enabled
pyautogui.FAILSAFE = True  
pyautogui.PAUSE = 0.5  # Pause between actions

# -------------------------
# Worker Thread for UI Automation
# -------------------------
class AutomationWorker(QtCore.QThread):
    result_signal = QtCore.pyqtSignal(object)  # Emits found coordinates or None
    log_signal = QtCore.pyqtSignal(str)          # Emits log messages

    def __init__(self, target_text, client, confidence_threshold, debug=False, parent=None):
        super().__init__(parent)
        self.target_text = target_text.lower()  # Use lower-case for comparison
        self.client = client
        self.confidence_threshold = confidence_threshold
        self.debug = debug

    def run(self):
        # Step 1: Capture full-screen image using mss
        self.log_signal.emit("Capturing full screen...")
        with mss.mss() as sct:
            monitor = sct.monitors[1]  # primary monitor
            sct_img = sct.grab(monitor)
            full_img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        self.log_signal.emit(f"Captured image size: {full_img.size}")

        # Save the image to a temporary file for inference
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            temp_img_path = tmp.name
            full_img.save(temp_img_path)
        self.log_signal.emit(f"Saved temporary image for inference: {temp_img_path}")

        # Step 2: Run YOLO inference using inference-sdk
        self.log_signal.emit("Running YOLO inference...")
        try:
            raw_result = self.client.infer(temp_img_path, model_id="ui-component/2")
            self.log_signal.emit("Raw inference output: " + str(raw_result))
            preds = raw_result.get("predictions", [])
        except Exception as e:
            self.log_signal.emit(f"YOLO inference error: {str(e)}")
            os.remove(temp_img_path)
            self.result_signal.emit(None)
            return

        os.remove(temp_img_path)  # Clean up temporary image

        # Process predictions from YOLO and convert each into a bounding box (xyxy format)
        boxes = []
        confidences = []
        class_ids = []
        class_names = []
        if preds:
            for pred in preds:
                x_center = pred["x"]
                y_center = pred["y"]
                width = pred["width"]
                height = pred["height"]
                x_min = x_center - width / 2
                y_min = y_center - height / 2
                x_max = x_center + width / 2
                y_max = y_center + height / 2
                boxes.append([x_min, y_min, x_max, y_max])
                confidences.append(pred["confidence"])
                class_ids.append(pred["class_id"])
                class_names.append(pred["class"].lower())
            boxes = np.array(boxes)
            confidences = np.array(confidences)
            class_ids = np.array(class_ids)
        else:
            self.log_signal.emit("No predictions returned by YOLO.")

        detections = sv.Detections(
            xyxy=boxes,
            confidence=confidences,
            class_id=class_ids
        )
        self.log_signal.emit(f"Total detections: {len(detections.xyxy)}")

        # Optionally annotate detections for debugging.
        if self.debug:
            annotated_img = np.array(full_img)
            box_annotator = sv.BoxAnnotator()
            annotated_img = box_annotator.annotate(scene=annotated_img, detections=detections)
            for i, box in enumerate(detections.xyxy):
                label = class_names[i] if i < len(class_names) else ""
                cv2.putText(annotated_img, label, (int(box[0]), int(box[1] - 5)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.imshow("Annotated Detections", annotated_img)
            cv2.waitKey(0)
            cv2.destroyWindow("Annotated Detections")

        # Step 3: Try to find a matching candidate by running OCR on each detected region.
        target_coords = None
        best_candidate = None
        best_conf = -1.0

        for i, box in enumerate(detections.xyxy):
            detected_conf = detections.confidence[i]
            # Update best candidate regardless of OCR match (if needed later)
            if detected_conf > best_conf:
                best_conf = detected_conf
                best_candidate = (
                    int((box[0] + box[2]) / 2),
                    int((box[1] + box[3]) / 2)
                )
            # Consider only detections with high enough confidence
            if detected_conf >= self.confidence_threshold:
                # Crop the candidate region from the full image
                region = full_img.crop((int(box[0]), int(box[1]), int(box[2]), int(box[3])))
                ocr_text = pytesseract.image_to_string(region).strip().lower()
                self.log_signal.emit(f"OCR on candidate {i} returned: '{ocr_text}'")
                if self.target_text in ocr_text:
                    target_coords = (
                        int((box[0] + box[2]) / 2),
                        int((box[1] + box[3]) / 2)
                    )
                    self.log_signal.emit(f"Match found in candidate {i} with OCR: '{ocr_text}'")
                    break

        # Step 4: Fallback: if no candidate region matched via OCR, run full-screen OCR.
        if target_coords is None:
            self.log_signal.emit("No candidate matched via region OCR. Running full-screen OCR fallback...")
            img_np = np.array(full_img)
            img_bgr = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
            data = pytesseract.image_to_data(img_bgr, output_type=pytesseract.Output.DICT)
            n_boxes = len(data['text'])
            for i in range(n_boxes):
                detected = data['text'][i].strip().lower()
                try:
                    conf = float(data['conf'][i])
                except:
                    conf = 0
                if conf > 0 and self.target_text in detected:
                    x = data['left'][i]
                    y = data['top'][i]
                    w = data['width'][i]
                    h = data['height'][i]
                    target_coords = (x + w // 2, y + h // 2)
                    self.log_signal.emit(f"Full-screen OCR found '{detected}' at {target_coords} with conf {conf}")
                    break

        # Final fallback: if still nothing, use the highest confidence candidate.
        if target_coords is None and best_candidate and best_conf >= self.confidence_threshold:
            self.log_signal.emit(f"Warning: No OCR match for '{self.target_text}'. Using highest confidence candidate at {best_candidate} with conf {best_conf:.2f}.")
            target_coords = best_candidate

        if target_coords:
            self.result_signal.emit(target_coords)
        else:
            self.log_signal.emit("Target element not found via any method.")
            self.result_signal.emit(None)

# -------------------------
# PyQt5 Main Window
# -------------------------
class MainWindow(QtWidgets.QWidget):
    def __init__(self, client):
        super().__init__()
        self.client = client
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("UI Automation with YOLO, OCR & PyAutoGUI")
        self.setGeometry(100, 100, 500, 400)

        # Create UI widgets
        self.target_label = QtWidgets.QLabel("Target Text (part of UI element):")
        self.target_input = QtWidgets.QLineEdit()
        self.target_input.setText(TARGET_DESCRIPTION_DEFAULT)
        self.find_click_button = QtWidgets.QPushButton("Find & Click")
        
        # Slider for adjusting confidence threshold
        self.conf_slider_label = QtWidgets.QLabel("Confidence Threshold: 80%")
        self.conf_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.conf_slider.setMinimum(0)
        self.conf_slider.setMaximum(100)
        self.conf_slider.setValue(int(DEFAULT_CONFIDENCE_THRESHOLD * 100))
        self.conf_slider.valueChanged.connect(self.update_confidence_label)

        # Checkbox for debug mode to show annotated images
        self.debug_checkbox = QtWidgets.QCheckBox("Show Annotated Image")
        self.debug_checkbox.setChecked(False)

        self.log_output = QtWidgets.QTextEdit()
        self.log_output.setReadOnly(True)

        # Layout setup
        layout = QtWidgets.QVBoxLayout()
        form_layout = QtWidgets.QHBoxLayout()
        form_layout.addWidget(self.target_label)
        form_layout.addWidget(self.target_input)
        layout.addLayout(form_layout)
        
        slider_layout = QtWidgets.QHBoxLayout()
        slider_layout.addWidget(self.conf_slider_label)
        slider_layout.addWidget(self.conf_slider)
        layout.addLayout(slider_layout)

        layout.addWidget(self.debug_checkbox)
        layout.addWidget(self.find_click_button)
        layout.addWidget(self.log_output)
        self.setLayout(layout)

        # Connect button click to automation start
        self.find_click_button.clicked.connect(self.start_automation)

    def update_confidence_label(self, value):
        self.conf_slider_label.setText(f"Confidence Threshold: {value}%")

    def log(self, message):
        self.log_output.append(message)
        print(message)

    def start_automation(self):
        target_text = self.target_input.text().strip()
        if not target_text:
            self.log("Please enter valid target text.")
            return

        conf_value = self.conf_slider.value() / 100.0  # Convert slider value to 0.0-1.0
        debug_mode = self.debug_checkbox.isChecked()
        self.log(f"Starting automation for target: '{target_text}' with threshold {conf_value:.2f} (debug={debug_mode})")
        self.find_click_button.setEnabled(False)
        self.worker = AutomationWorker(target_text, self.client, conf_value, debug=debug_mode)
        self.worker.log_signal.connect(self.log)
        self.worker.result_signal.connect(self.handle_result)
        self.worker.start()

    def handle_result(self, coords):
        if coords:
            self.log(f"Clicking at: {coords}")
            pyautogui.moveTo(coords[0], coords[1], duration=0.5)
            pyautogui.click(coords[0], coords[1])
        else:
            self.log("Target element not found.")
        self.find_click_button.setEnabled(True)

# -------------------------
# Main Entry Point
# -------------------------
def main():
    # Ensure ROBOFLOW_API_KEY environment variable is set.
    if "ROBOFLOW_API_KEY" not in os.environ:
        print("Error: ROBOFLOW_API_KEY environment variable is not set. Please set it and try again.")
        sys.exit(1)

    # Initialize InferenceHTTPClient using inference-sdk.
    api_key = os.environ.get("ROBOFLOW_API_KEY", "YOUR_API_KEY_HERE")
    print("Initializing InferenceHTTPClient...")
    client = InferenceHTTPClient(
        api_url="https://detect.roboflow.com",
        api_key=api_key
    )
    print("Inference client initialized.")

    app = QtWidgets.QApplication(sys.argv)
    main_window = MainWindow(client)
    main_window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
