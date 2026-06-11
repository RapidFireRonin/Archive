import sys
import time
import threading

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton,
    QTextEdit, QVBoxLayout, QWidget, QHBoxLayout
)
from PyQt5.QtCore import QTimer, pyqtSignal

# Import the sync API from Playwright.
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# --- Configuration ---
# Change this URL to the desired starting location.
START_URL = "https://www.google.com"

# --- JavaScript to inject ---
# This code creates (if not already present) a global array called "recordedActions"
# and adds listeners for click, keydown (except Enter) and keyup (for Enter).
# It also disables form submission on google.com.
JS_CODE = r"""
if (!window.recordedActions) {
    window.recordedActions = [];
    function getXPath(element) {
        if (element.id) {
            return '//*[@id="' + element.id + '"]';
        }
        var parts = [];
        while (element && element.nodeType === Node.ELEMENT_NODE) {
            var nbPrevSiblings = 0;
            var hasNextSiblings = false;
            for (var sibling = element.previousSibling; sibling; sibling = sibling.previousSibling) {
                if (sibling.nodeType === Node.ELEMENT_NODE && sibling.nodeName === element.nodeName)
                    nbPrevSiblings++;
            }
            for (var sibling = element.nextSibling; sibling; sibling = sibling.nextSibling) {
                if (sibling.nodeType === Node.ELEMENT_NODE && sibling.nodeName === element.nodeName) {
                    hasNextSiblings = true;
                    break;
                }
            }
            var prefix = element.prefix ? element.prefix + ":" : "";
            var nth = (nbPrevSiblings || hasNextSiblings) ? "[" + (nbPrevSiblings+1) + "]" : "";
            parts.push(prefix + element.localName + nth);
            element = element.parentNode;
        }
        return "/" + parts.reverse().join("/");
    }
    // Disable form submission on google.com so the page doesn’t navigate.
    if (window.location.hostname.indexOf("google.com") !== -1) {
        var forms = document.getElementsByTagName("form");
        for (var i = 0; i < forms.length; i++) {
            forms[i].addEventListener('submit', function(e) { e.preventDefault(); });
        }
    }
    // Record click events.
    document.addEventListener('click', function(event) {
        var xpath = getXPath(event.target);
        window.recordedActions.push({
            type: 'click',
            xpath: xpath,
            time: Date.now()
        });
    }, true);
    // Record keydown events (except Enter).
    document.addEventListener('keydown', function(event) {
        if (event.key !== "Enter") {
            var targetXPath = getXPath(document.activeElement);
            window.recordedActions.push({
                type: 'keydown',
                key: event.key,
                code: event.code,
                target: targetXPath,
                time: Date.now()
            });
        }
    }, true);
    // Record Enter key on keyup.
    document.addEventListener('keyup', function(event) {
        if (event.key === "Enter") {
            var targetXPath = getXPath(document.activeElement);
            window.recordedActions.push({
                type: 'keyup',
                key: event.key,
                code: event.code,
                target: targetXPath,
                time: Date.now()
            });
        }
    }, true);
}
"""

# --- PyQt Application using Playwright ---
class AutomationRecorder(QMainWindow):
    # Signal for thread-safe logging.
    log_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Playwright Workflow Automation")
        self.setGeometry(100, 100, 700, 500)

        self.log_signal.connect(self.append_log)

        # Create UI elements.
        self.start_btn = QPushButton("Start Recording")
        self.stop_btn = QPushButton("Stop Recording")
        self.test_btn = QPushButton("Test Workflow")
        self.clear_btn = QPushButton("Clear Workflow")
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)

        # Layout
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addWidget(self.test_btn)
        btn_layout.addWidget(self.clear_btn)
        layout = QVBoxLayout()
        layout.addLayout(btn_layout)
        layout.addWidget(self.log_text)
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # Connect button signals.
        self.start_btn.clicked.connect(self.start_recording)
        self.stop_btn.clicked.connect(self.stop_recording)
        self.test_btn.clicked.connect(self.test_workflow)
        self.clear_btn.clicked.connect(self.clear_workflow)

        # Timer to poll recorded events.
        self.poll_timer = QTimer()
        self.poll_timer.timeout.connect(self.poll_browser_events)

        # Storage for recorded events.
        self.actions = []

        # Playwright objects for the recording session.
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

        # Starting URL.
        self.start_url = START_URL

    def append_log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")

    def log(self, message):
        self.log_signal.emit(message)

    def start_recording(self):
        """Launch a Playwright browser, navigate to the start URL, inject JS, and begin polling."""
        self.log("Starting recording...")
        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(headless=False)
            self.context = self.browser.new_context()
            self.page = self.context.new_page()
            self.page.goto(self.start_url)
            time.sleep(2)  # Allow the page to load.
            # Inject the JavaScript for recording.
            self.page.evaluate(JS_CODE)
            self.log("Injected JS for event recording.")
            # Start polling every 200 ms.
            self.poll_timer.start(200)
        except Exception as e:
            self.log(f"Error during start_recording: {e}")

    def poll_browser_events(self):
        """Poll the page for recorded events and store them locally."""
        if not self.page:
            return
        try:
            # Evaluate a self-contained function that returns the recorded actions and then resets them.
            events = self.page.evaluate("""() => {
                let actions = window.recordedActions || [];
                window.recordedActions = [];
                return actions;
            }""")
            for event in events:
                self.actions.append(event)
                if event.get("type") == "click":
                    self.log(f"Recorded click: XPath = {event.get('xpath')}")
                elif event.get("type") in ("keydown", "keyup"):
                    self.log(f"Recorded key event: {event.get('type')} key = {event.get('key')}, target = {event.get('target')}")
        except Exception as e:
            self.log(f"Error polling events: {e}")

    def stop_recording(self):
        """Stop the polling timer and shut down the recording browser."""
        self.poll_timer.stop()
        self.log("Stopped recording.")
        try:
            if self.page:
                self.page.close()
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        except Exception as e:
            self.log(f"Error during stop_recording: {e}")
        self.page = None
        self.context = None
        self.browser = None
        self.playwright = None

    def clear_workflow(self):
        self.actions = []
        self.log("Cleared recorded workflow.")

    def test_workflow(self):
        """Run playback in a separate thread to avoid blocking the UI."""
        if not self.actions:
            self.log("No actions recorded. Please record a workflow first.")
            return
        threading.Thread(target=self.run_playback, daemon=True).start()

    def run_playback(self):
        """Open a new Playwright browser and replay the recorded events sequentially."""
        self.log("Starting workflow playback...")
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False)
                context = browser.new_context()
                page = context.new_page()
                page.goto(self.start_url)
                time.sleep(2)  # Allow page to load.
                # Use the timestamp of the first event as a base.
                base_time = self.actions[0]["time"] if self.actions else time.time() * 1000
                for event in self.actions:
                    # Compute delay in seconds.
                    delay = (event["time"] - base_time) / 1000.0
                    if delay > 0:
                        time.sleep(delay)
                    base_time = event["time"]
                    if event.get("type") == "click":
                        xpath = event.get("xpath")
                        self.log(f"Playback: Clicking element with XPath: {xpath}")
                        try:
                            page.click(xpath)
                            self.log(f"Clicked element: {xpath}")
                        except PlaywrightTimeoutError as te:
                            self.log(f"Timeout clicking {xpath}: {te}")
                        except Exception as ex:
                            self.log(f"Error clicking {xpath}: {ex}")
                    elif event.get("type") in ("keydown", "keyup"):
                        key = event.get("key")
                        target_xpath = event.get("target")
                        self.log(f"Playback: Sending key: {key} to target: {target_xpath}")
                        try:
                            # Use the locator API and press the key.
                            # (For a more complete solution, you might need to map certain keys.)
                            page.locator(target_xpath).press(key)
                            self.log(f"Sent key {key} to element: {target_xpath}")
                        except Exception as ex:
                            self.log(f"Error sending key {key}: {ex}")
                self.log("Workflow playback completed.")
                browser.close()
        except Exception as e:
            self.log(f"Error during playback: {e}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AutomationRecorder()
    window.show()
    sys.exit(app.exec_())
