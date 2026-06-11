import os
import sys
import asyncio
import json
import glob
import pandas as pd

from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QLineEdit, QTextEdit, 
    QPushButton, QWidget, QLabel, QMessageBox, QCheckBox
)

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai.extraction_strategy import LLMExtractionStrategy

def get_next_filename(prefix: str, ext: str) -> str:
    """Return the next available filename, e.g. output1.txt, output2.txt, etc."""
    existing = glob.glob(f"{prefix}*{ext}")
    numbers = []
    for fname in existing:
        try:
            num_part = fname[len(prefix):-len(ext)]
            numbers.append(int(num_part))
        except ValueError:
            continue
    next_num = max(numbers, default=0) + 1
    return f"{prefix}{next_num}{ext}"

class CrawlWorker(QThread):
    # Signal: message and scraped content
    finished = pyqtSignal(str, str)
    error = pyqtSignal(str)
    
    def __init__(self, url: str, prompt: str, schema: dict,
                 username: str, password: str, wait_js: bool,
                 use_identity: bool, user_data_dir: str):
        super().__init__()
        self.url = url
        self.prompt = prompt
        self.schema = schema  # Optional Pydantic schema as a dict
        self.username = username
        self.password = password
        self.wait_js = wait_js  # Wait for JavaScript to load (delay)
        self.use_identity = use_identity  # If True, use managed browser identity
        self.user_data_dir = user_data_dir  # Path to persistent browser profile
        
    def run(self):
        try:
            message, content = asyncio.run(self.crawl())
            self.finished.emit(message, content)
        except Exception as e:
            self.error.emit(str(e))
    
    async def crawl(self) -> (str, str):
        # Build BrowserConfig.
        if self.use_identity and self.user_data_dir:
            browser_config = BrowserConfig(
                headless=True,
                verbose=True,
                use_managed_browser=True,
                browser_type="chromium",
                user_data_dir=self.user_data_dir
            )
        else:
            browser_config = BrowserConfig(
                headless=False,
                verbose=True
            )
        
        # Build the extraction strategy if a prompt is provided.
        extraction_strategy = None
        if self.prompt:
            extraction_strategy = LLMExtractionStrategy(
                provider="openai/gpt-4o", 
                api_token=os.getenv('OPENAI_API_KEY'),
                extraction_type="schema",
                instruction=self.prompt,
                schema=self.schema if self.schema else {"type": "object", "properties": {}}
            )
        
        # If username and password are provided, prepare JS code to fill & submit the form.
        form_js = None
        if self.username and self.password:
            form_js = [
                f"document.querySelector('input[name=\"username\"]').value = '{self.username}';",
                f"document.querySelector('input[name=\"password\"]').value = '{self.password}';",
                "document.querySelector('form').submit();"
            ]
        
        # Delay before capturing HTML if waiting for JavaScript is enabled.
        delay = 3 if self.wait_js else 0

        # Build the crawler run configuration.
        run_config = CrawlerRunConfig(
            magic=True,
            word_count_threshold=1,
            extraction_strategy=extraction_strategy,
            js_code=form_js,
            cache_mode=CacheMode.BYPASS,
            delay_before_return_html=delay,
        )
        
        async with AsyncWebCrawler(config=browser_config) as crawler:
            result = await crawler.arun(
                url=self.url,
                config=run_config
            )
            # Use extracted_content if available, else fallback to cleaned_html.
            content = result.extracted_content or result.cleaned_html
            message = "Scraping complete."
            
            # Print to terminal with clear separators and flush output.
            separator = "=" * 80
            print(separator, flush=True)
            print("Scraped Data:", flush=True)
            print(content, flush=True)
            print(separator, flush=True)
            
            # Save to a dynamically named text file.
            txt_filename = get_next_filename("output", ".txt")
            with open(txt_filename, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"Scraped data saved to {txt_filename}", flush=True)
            return message, content

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Identity-Based Web Scraper")
        
        self.scraped_content = None  # To store the scraped data
        
        layout = QVBoxLayout()
        
        # URL input
        self.url_label = QLabel("Enter URL:")
        layout.addWidget(self.url_label)
        self.url_input = QLineEdit()
        layout.addWidget(self.url_input)
        
        # Prompt / Extraction Instruction
        self.prompt_label = QLabel("Enter Scraping Prompt/Instructions (for extraction):")
        layout.addWidget(self.prompt_label)
        self.prompt_input = QTextEdit()
        layout.addWidget(self.prompt_input)
        
        # Optional Pydantic Schema input (JSON format)
        self.schema_label = QLabel("Optional: Enter Pydantic Schema (JSON format)")
        layout.addWidget(self.schema_label)
        self.schema_input = QTextEdit()
        self.schema_input.setPlaceholderText(
            'e.g. {"type": "object", "properties": {"model_name": {"type": "string"}, "input_fee": {"type": "string"}, "output_fee": {"type": "string"}}}'
        )
        layout.addWidget(self.schema_input)
        
        # Username input (for form filling)
        self.username_label = QLabel("Optional: Enter Username:")
        layout.addWidget(self.username_label)
        self.username_input = QLineEdit()
        layout.addWidget(self.username_input)
        
        # Password input (for form filling)
        self.password_label = QLabel("Optional: Enter Password:")
        layout.addWidget(self.password_label)
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.password_input)
        
        # Checkbox for waiting for JavaScript to load
        self.wait_js_checkbox = QCheckBox("Wait for JavaScript to load (3 sec delay)")
        layout.addWidget(self.wait_js_checkbox)
        
        # Identity-based crawling: Checkbox and input for user-data directory
        self.identity_checkbox = QCheckBox("Use Managed Browser Identity")
        layout.addWidget(self.identity_checkbox)
        self.user_data_dir_label = QLabel("User Data Directory (persistent profile):")
        layout.addWidget(self.user_data_dir_label)
        self.user_data_dir_input = QLineEdit()
        self.user_data_dir_input.setPlaceholderText(r"C:\Users\Garrett\my_chrome_profile")
        layout.addWidget(self.user_data_dir_input)
        
        # Buttons layout
        buttons_layout = QHBoxLayout()
        self.scrape_button = QPushButton("Scrape (Output to Terminal & TXT)")
        buttons_layout.addWidget(self.scrape_button)
        self.export_button = QPushButton("Export to Excel")
        buttons_layout.addWidget(self.export_button)
        layout.addLayout(buttons_layout)
        
        # Status label
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)
        
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)
        
        # Connect signals
        self.scrape_button.clicked.connect(self.start_scrape)
        self.export_button.clicked.connect(self.export_to_excel)
    
    def start_scrape(self):
        url = self.url_input.text().strip()
        prompt = self.prompt_input.toPlainText().strip()
        schema_text = self.schema_input.toPlainText().strip()
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        wait_js = self.wait_js_checkbox.isChecked()
        use_identity = self.identity_checkbox.isChecked()
        user_data_dir = self.user_data_dir_input.text().strip()
        
        if not url:
            self.status_label.setText("Please provide a URL.")
            return
        
        # Try to load the Pydantic schema if provided.
        schema = None
        if schema_text:
            try:
                schema = json.loads(schema_text)
            except json.JSONDecodeError as e:
                QMessageBox.critical(self, "Schema Error", f"Invalid JSON in schema:\n{e}")
                return
        
        self.status_label.setText("Scraping... please wait.")
        self.scrape_button.setEnabled(False)
        self.export_button.setEnabled(False)
        
        self.worker = CrawlWorker(url, prompt, schema, username, password,
                                  wait_js, use_identity, user_data_dir)
        self.worker.finished.connect(self.on_scrape_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()
    
    def on_scrape_finished(self, message: str, content: str):
        self.scraped_content = content
        self.status_label.setText(message)
        self.scrape_button.setEnabled(True)
        self.export_button.setEnabled(True)
    
    def on_error(self, error_message: str):
        self.status_label.setText("Error: " + error_message)
        self.scrape_button.setEnabled(True)
        self.export_button.setEnabled(True)
    
    def export_to_excel(self):
        if not self.scraped_content:
            self.status_label.setText("No scraped data available. Please scrape first.")
            return
        
        try:
            # Attempt to parse as JSON for a structured DataFrame.
            try:
                data = json.loads(self.scraped_content)
                df = pd.DataFrame(data)
            except Exception:
                df = pd.DataFrame({"Extracted Content": [self.scraped_content]})
            
            excel_filename = get_next_filename("output", ".xlsx")
            df.to_excel(excel_filename, index=False)
            self.status_label.setText(f"Data exported successfully to {excel_filename}")
        except PermissionError:
            self.status_label.setText("Error: Permission denied. Please close the Excel file if it's open.")
        except Exception as e:
            self.status_label.setText("Error: " + str(e))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
