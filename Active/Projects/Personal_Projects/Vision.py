import os
import sys
from PyQt5 import QtWidgets, QtGui, QtCore
from PIL import ImageGrab, Image
import openai
import base64
from io import BytesIO
import requests
import pygetwindow as gw
import asyncio
import time
from pynput import mouse, keyboard
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import pyperclip
import platform
import psutil

# Ensure the OpenAI API key is set in the environment variables
api_key = os.getenv("OPENAI_API_KEY")
print(f"API Key Loaded: {api_key is not None}")

class ScreenshotApp(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.conversation_history = []
        self.screenshots = []
        self.action_log = []  # Log user actions
        self.recording_timer = QtCore.QTimer(self)
        self.recording_timer.timeout.connect(self.capture_action_screenshot)
        self.clipboard_content = pyperclip.paste()

        # Static system data
        self.system_info = self.get_system_info()

        # Initialize listeners
        self.mouse_listener = mouse.Listener(on_click=self.on_click, on_move=self.on_move)
        self.keyboard_listener = keyboard.Listener(on_press=self.on_press)

        # Initialize file system observer
        self.observer = Observer()
        self.event_handler = FileSystemEventHandler()
        self.event_handler.on_created = self.on_created
        self.event_handler.on_modified = self.on_modified
        self.event_handler.on_deleted = self.on_deleted
        self.event_handler.on_moved = self.on_moved

        self.last_mouse_position = None  # To track the last mouse position for granularity control
        self.last_mouse_movement_time = time.time()  # To track the time of the last mouse movement

    def initUI(self):
        self.setGeometry(100, 100, 600, 800)
        self.setWindowTitle('Screenshot to OpenAI Vision API')

        layout = QtWidgets.QVBoxLayout(self)

        # Create a text edit to enter the question
        self.question_input = QtWidgets.QLineEdit(self)
        self.question_input.setPlaceholderText('Enter your question about the screenshots')
        layout.addWidget(self.question_input)
        
        # Create buttons to take screenshots
        self.screenshot_area_button = QtWidgets.QPushButton('Take Screenshot of Area', self)
        self.screenshot_area_button.clicked.connect(self.select_area)
        layout.addWidget(self.screenshot_area_button)

        self.screenshot_window_button = QtWidgets.QPushButton('Take Screenshot of Window', self)
        self.screenshot_window_button.clicked.connect(self.select_window)
        layout.addWidget(self.screenshot_window_button)

        self.upload_image_button = QtWidgets.QPushButton('Upload Image', self)
        self.upload_image_button.clicked.connect(self.upload_image)
        layout.addWidget(self.upload_image_button)

        # Create a button to send the question and screenshots
        self.send_button = QtWidgets.QPushButton('Send Question', self)
        self.send_button.clicked.connect(lambda: asyncio.run(self.send_question()))
        layout.addWidget(self.send_button)

        # Create a button to start/stop recording actions
        self.record_button = QtWidgets.QPushButton('Start Recording Actions', self)
        self.record_button.clicked.connect(self.toggle_recording)
        layout.addWidget(self.record_button)

        # Create a scroll area to display saved screenshots
        self.scroll_area = QtWidgets.QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QtWidgets.QWidget()
        self.scroll_layout = QtWidgets.QVBoxLayout(self.scroll_content)
        self.scroll_area.setWidget(self.scroll_content)
        layout.addWidget(self.scroll_area)

        # Create a text area to display the output
        self.output_text = QtWidgets.QTextEdit(self)
        self.output_text.setReadOnly(True)
        layout.addWidget(self.output_text)

        self.setLayout(layout)
        self.show()
        print("UI Initialized")

        self.recording = False

    def toggle_recording(self):
        self.recording = not self.recording
        if self.recording:
            self.record_button.setText('Stop Recording Actions')
            self.action_log.clear()  # Clear previous log
            self.recording_timer.start(2000)  # Capture screenshot every 2 seconds
            self.mouse_listener.start()
            self.keyboard_listener.start()
            self.observer.schedule(self.event_handler, path=os.path.expanduser('~/Desktop'), recursive=True)
            self.observer.start()
            self.log_action(f"Recording started | {self.system_info}")
        else:
            self.record_button.setText('Start Recording Actions')
            self.recording_timer.stop()
            self.mouse_listener.stop()
            self.keyboard_listener.stop()
            self.observer.stop()
            self.generate_report()
            self.log_action("Recording stopped")
            print("Recording stopped")

    def log_action(self, action):
        if self.recording:
            self.action_log.append(action)
            print(f"Action logged: {action}")

    def capture_action_screenshot(self):
        screenshot = ImageGrab.grab()
        self.process_screenshot(screenshot, is_action=True)
        self.log_action("Periodic screenshot taken")

    def on_click(self, x, y, button, pressed):
        if pressed:
            app = QtWidgets.QApplication.instance().activeWindow()
            app_name = app.windowTitle() if app else 'Unknown'
            self.log_action(f"Mouse clicked at ({x}, {y}) with {button} in {app_name}")

    def on_move(self, x, y):
        current_time = time.time()
        if self.last_mouse_position:
            last_x, last_y = self.last_mouse_position
            if abs(x - last_x) > 50 or abs(y - last_y) > 50 or (current_time - self.last_mouse_movement_time) > 2:
                self.log_action(f"Mouse moved to ({x}, {y})")
                self.last_mouse_position = (x, y)
                self.last_mouse_movement_time = current_time
        else:
            self.log_action(f"Mouse moved to ({x}, {y})")
            self.last_mouse_position = (x, y)
            self.last_mouse_movement_time = current_time

    def on_press(self, key):
        try:
            self.log_action(f"Key pressed: {key.char}")
        except AttributeError:
            self.log_action(f"Special key pressed: {key}")

        current_clipboard_content = pyperclip.paste()
        if current_clipboard_content != self.clipboard_content:
            self.log_action(f"Clipboard content changed to: {current_clipboard_content}")
            self.clipboard_content = current_clipboard_content

    def on_created(self, event):
        self.log_action(f"File created: {event.src_path}")

    def on_modified(self, event):
        self.log_action(f"File modified: {event.src_path}")

    def on_deleted(self, event):
        self.log_action(f"File deleted: {event.src_path}")

    def on_moved(self, event):
        self.log_action(f"File moved from {event.src_path} to {event.dest_path}")

    def update_screenshot_display(self):
        # Clear the current display
        for i in reversed(range(self.scroll_layout.count())): 
            widget = self.scroll_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()
        
        # Add thumbnails and delete buttons for each screenshot
        for index, img_str in enumerate(self.screenshots):
            img_data = base64.b64decode(img_str)
            image = QtGui.QImage.fromData(img_data)
            pixmap = QtGui.QPixmap.fromImage(image)

            thumbnail = QtWidgets.QLabel(self)
            thumbnail.setPixmap(pixmap.scaled(100, 100, QtCore.Qt.KeepAspectRatio))
            self.scroll_layout.addWidget(thumbnail)

            delete_button = QtWidgets.QPushButton(f'Delete Screenshot {index + 1}', self)
            delete_button.clicked.connect(lambda _, i=index: self.delete_screenshot(i))
            self.scroll_layout.addWidget(delete_button)

    def delete_screenshot(self, index):
        del self.screenshots[index]
        self.update_screenshot_display()
        self.log_action(f"Screenshot {index + 1} deleted")
        print(f"Screenshot {index + 1} deleted")

    def select_area(self):
        self.hide()
        self.area_selector = AreaSelector(self)
        self.area_selector.show()

    def capture_area(self, x1, y1, x2, y2):
        self.show()
        # Ensure the coordinates are properly ordered
        left = min(x1, x2)
        top = min(y1, y2)
        right = max(x1, x2)
        bottom = max(y1, y2)
        screenshot = ImageGrab.grab(bbox=(left, top, right, bottom))
        print("Selected area screenshot taken")
        
        self.process_screenshot(screenshot)
        self.log_action(f"Captured area screenshot from ({left}, {top}) to ({right}, {bottom})")

    def select_window(self):
        self.hide()
        self.window_selector = WindowSelector(self)
        self.window_selector.show()

    def capture_window(self, window_title):
        self.show()
        window = gw.getWindowsWithTitle(window_title)[0]
        window.activate()  # Bring the window to the foreground
        time.sleep(0.5)  # Reduced wait time
        bbox = window.left, window.top, window.right, window.bottom
        screenshot = ImageGrab.grab(bbox=bbox)
        print("Selected window screenshot taken")
        
        self.process_screenshot(screenshot)
        self.log_action(f"Captured window screenshot of {window_title}")

    def process_screenshot(self, screenshot, is_action=False):
        screenshot = screenshot.resize((256, 256), Image.Resampling.LANCZOS)  # Further reduced size
        print("Screenshot resized to 256x256")

        buffered = BytesIO()
        screenshot.save(buffered, format="PNG", optimize=True)  # Use optimization flag
        img_str = base64.b64encode(buffered.getvalue()).decode()
        print(f"Screenshot encoded to base64: {img_str[:100]}...")

        self.screenshots.append(img_str)
        if not is_action:
            self.log_action("Manual screenshot taken")
        print(f"Total screenshots stored: {len(self.screenshots)}")
        self.update_screenshot_display()

    def upload_image(self):
        options = QtWidgets.QFileDialog.Options()
        file_path, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Upload Image", "", "Images (*.png *.jpg *.jpeg)", options=options)
        if file_path:
            with open(file_path, "rb") as image_file:
                img = Image.open(image_file)
                img = img.resize((256, 256), Image.Resampling.LANCZOS)
                buffered = BytesIO()
                img.save(buffered, format="PNG", optimize=True)
                img_str = base64.b64encode(buffered.getvalue()).decode()
                self.screenshots.append(img_str)
                self.log_action(f"Uploaded image from {file_path}")
                print(f"Image uploaded and encoded to base64: {img_str[:100]}...")
                self.update_screenshot_display()

    async def send_question(self):
        question = self.question_input.text()
        print(f"Question Entered: {question}")
        
        if not question:
            QtWidgets.QMessageBox.warning(self, 'No Question', 'Please enter a question.')
            print("Warning: No question entered")
            return

        contents = [{"type": "text", "text": question}]
        
        # Add the action report to the content
        action_report = self.generate_action_report()
        contents.append({"type": "text", "text": action_report})
        
        for img_str in self.screenshots:
            contents.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_str}", "detail": "low"}})

        self.conversation_history.append({
            "role": "user",
            "content": contents
        })
        await self.send_request()
        self.log_action(f"Sent question: {question}")

    async def send_request(self):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        payload = {
            "model": "gpt-4o",
            "messages": self.conversation_history,
            "max_tokens": 1000
        }
        print(f"Payload created: {payload}")

        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(None, lambda: requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload))
            print("API request sent")
            response_data = response.json()
            print(f"API response received: {response_data}")
            answer = response_data['choices'][0]['message']['content']
            self.output_text.append(f"User: {self.question_input.text()}\nAssistant: {answer}\n")
            
            self.conversation_history.append({
                "role": "assistant",
                "content": [
                    {"type": "text", "text": answer}
                ]
            })
        except Exception as e:
            print(f"Error: {e}")
            QtWidgets.QMessageBox.critical(self, 'Error', str(e))

    def get_system_info(self):
        screen_resolution = f"Resolution: {QtWidgets.QApplication.desktop().screenGeometry().width()}x{QtWidgets.QApplication.desktop().screenGeometry().height()}"
        os_info = f"OS: {platform.system()} {platform.release()}"
        cpu_info = f"CPU: {platform.processor()}"
        memory_info = f"Memory: {psutil.virtual_memory().total / (1024 ** 3):.2f} GB"
        return f"{screen_resolution}, {os_info}, {cpu_info}, {memory_info}"

    def generate_action_report(self):
        report_text = f"System Information: {self.system_info}\n"
        report_text += "User Actions Report:\n"
        for i, action in enumerate(self.action_log):
            report_text += f"Step {i + 1}: {action}\n"
        print("Generated action report")
        return report_text

    def generate_report(self):
        action_report = self.generate_action_report()
        self.output_text.append(action_report)
        for i, img_str in enumerate(self.screenshots):
            self.output_text.append(f"<img src='data:image/png;base64,{img_str}' />")
        print("Generated report with screenshots")

class AreaSelector(QtWidgets.QWidget):
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint)
        self.setWindowOpacity(0.3)
        self.setGeometry(QtWidgets.QApplication.desktop().geometry())
        self.begin = QtCore.QPoint()
        self.end = QtCore.QPoint()

    def paintEvent(self, event):
        qp = QtGui.QPainter(self)
        qp.setPen(QtGui.QPen(QtCore.Qt.red, 3))
        qp.setBrush(QtGui.QBrush(QtCore.Qt.transparent))
        rect = QtCore.QRect(self.begin, self.end)
        qp.drawRect(rect)

    def mousePressEvent(self, event):
        self.begin = event.pos()
        self.end = self.begin
        self.update()

    def mouseMoveEvent(self, event):
        self.end = event.pos()
        self.update()

    def mouseReleaseEvent(self, event):
        self.end = event.pos()
        self.update()
        self.parent.capture_area(self.begin.x(), self.begin.y(), self.end.x(), self.end.y())
        self.close()

class WindowSelector(QtWidgets.QWidget):
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.setWindowTitle('Select a Window')
        self.setGeometry(100, 100, 400, 300)
        
        self.window_list = QtWidgets.QListWidget(self)
        self.window_list.setGeometry(10, 10, 380, 280)
        self.window_list.itemDoubleClicked.connect(self.on_item_double_clicked)

        windows = gw.getAllTitles()
        for window in windows:
            if window:
                self.window_list.addItem(window)

    def on_item_double_clicked(self, item):
        window_title = item.text()
        self.parent.capture_window(window_title)
        self.close()

if __name__ == '__main__':
    app = QtWidgets.QApplication([])
    ex = ScreenshotApp()
    app.exec_()
    print("Application started")
