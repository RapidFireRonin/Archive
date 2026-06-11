# automation.py

import sys
import os
import random
import json
import traceback
import pandas as pd

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QGroupBox, QGridLayout,
    QLabel, QLineEdit, QPushButton, QCheckBox,
    QHBoxLayout, QMessageBox, QSpinBox, QComboBox,
    QFileDialog, QInputDialog, QTextEdit
)
from PyQt5.QtCore import Qt, QObject, pyqtSignal, QThread
from lxml import html
from urllib.parse import urljoin
import requests

# Import your ask_deepseek function from DEEPSEEK_API.py
from DEEPSEEK_API import ask_deepseek

# Import spider/scheduling logic from your spider_scheduling.py
from spider_scheduling import (
    get_robots_txt,
    spider_scrape,
    ScrapeScheduler,
    WorkflowManager,
    export_results_to_excel,
    export_results_to_sqlserver
)

# Attempt to import Playwright + Stealth
try:
    from playwright.sync_api import sync_playwright
    from playwright_stealth import stealth_sync
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

# List of common User-Agent strings
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    " AppleWebKit/537.36 (KHTML, like Gecko) Chrome/60.0.3112.113 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    " AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_13_6)"
    " AppleWebKit/605.1.15 (KHTML, like Gecko) Version/11.1.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:52.0)"
    " Gecko/20100101 Firefox/52.0",
]

# List of proxies (if you need them)
PROXIES = [
    # Example: "http://proxy1.example.com:8080",
]

# ===============================================================
# AUTOMATION WORKER CLASS
# ===============================================================
class AutomationWorker(QObject):
    """
    Worker class to perform automation scraping in a background thread.
    """
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, url, options):
        super().__init__()
        self.url = url
        self.options = options

    def run(self):
        print("[INFO] AutomationWorker thread started.")
        print(f"[INFO] URL to scrape: {self.url}")
        print(f"[INFO] Options: {self.options}")

        try:
            headers = self.get_headers()
            proxies = self.get_proxies()

            # Decide if we use dynamic content
            if self.options.get("Load Dynamic Content") and PLAYWRIGHT_AVAILABLE:
                print("[DEBUG] 'Load Dynamic Content' is selected and Playwright is available.")
                html_content = self.fetch_with_playwright(self.url, headers, proxies)
            else:
                print("[DEBUG] Using Requests for static content.")
                html_content = self.fetch_with_requests(self.url, headers, proxies)

            print("[INFO] Content fetched successfully. Parsing HTML...")
            tree = html.fromstring(html_content)

            result = {}

            # ================== BASIC EXTRACTION ==================
            if self.options.get("Links"):
                print("[DEBUG] Extracting links...")
                result["Links"] = self.extract_links(tree)

            if self.options.get("Text Content"):
                print("[DEBUG] Extracting text content...")
                result["Text Content"] = self.extract_text_content(tree)

            if self.options.get("Images"):
                print("[DEBUG] Extracting images...")
                result["Images"] = self.extract_images(tree)

            if self.options.get("Titles"):
                print("[DEBUG] Extracting titles...")
                result["Titles"] = self.extract_titles(tree)

            if self.options.get("Headings"):
                print("[DEBUG] Extracting headings...")
                result["Headings"] = self.extract_headings(tree)

            if self.options.get("Tables"):
                print("[DEBUG] Extracting tables...")
                result["Tables"] = self.extract_tables(tree)

            # ================== ADVANCED EXTRACTION ==================
            advanced_options = self.options.get("Advanced Options", {})
            if advanced_options:
                print("[DEBUG] Extracting advanced options content...")
                result["Advanced Extraction"] = self.extract_advanced(tree, advanced_options)

            # ================== SPECIFIC DATA EXTRACTION ==================
            specific_options = self.options.get("Specific Data Extraction", {})
            if specific_options:
                print("[DEBUG] Extracting specific data...")
                result["Specific Data"] = self.extract_specific_data(tree, specific_options)

            # ================== CLEAN AND FORMAT RESULT ==================
            formatted_result = self.format_result(result)

            if not formatted_result.strip():
                formatted_result = "No data extracted. Please select at least one option."

            print("[INFO] Automation Extraction completed. Emitting results.")
            self.finished.emit(formatted_result)

        except Exception as e:
            trace = traceback.format_exc()
            err_msg = f"An error occurred in AutomationWorker: {str(e)}\n{trace}"
            print("[ERROR]", err_msg)
            self.error.emit(err_msg)

    def get_headers(self):
        ua = random.choice(USER_AGENTS)
        print(f"[DEBUG] Chosen User-Agent: {ua}")
        return {
            "User-Agent": ua,
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Referer": self.url,
        }

    def get_proxies(self):
        if PROXIES:
            proxy = random.choice(PROXIES)
            print("[DEBUG] Using proxy:", proxy)
            return {"http": proxy, "https": proxy}
        return None

    def fetch_with_requests(self, url, headers, proxies):
        print("[INFO] Using Requests to fetch content in AutomationWorker.")
        sess = requests.Session()
        sess.headers.update(headers)
        if proxies:
            sess.proxies.update(proxies)

        r = sess.get(url, timeout=15)
        r.raise_for_status()
        return r.text

    def fetch_with_playwright(self, url, headers, proxies):
        print("[INFO] Using Playwright+Stealth to fetch content in AutomationWorker.")
        with sync_playwright() as p:
            launch_args = {
                "headless": True,
                "args": [
                    "--disable-blink-features=AutomationControlled",
                    "--disable-gpu",
                    "--no-sandbox"
                ]
            }
            browser = p.chromium.launch(**launch_args)
            context_args = {
                "user_agent": headers.get("User-Agent"),
                "extra_http_headers": {
                    "Accept-Language": headers.get("Accept-Language"),
                    "Accept": headers.get("Accept"),
                    "Referer": headers.get("Referer"),
                }
            }
            if proxies:
                context_args["proxy"] = {"server": proxies["http"]}

            context = browser.new_context(**context_args)
            page = context.new_page()
            stealth_sync(page)

            page.goto(url, timeout=30000, wait_until="domcontentloaded")
            content = page.content()
            browser.close()
            return content

    # ================== EXTRACTION FUNCTIONS ==================
    def extract_links(self, tree):
        links = tree.xpath('//a[@href]')
        extracted_links = []
        for link in links:
            href = link.get('href')
            abs_url = urljoin(self.url, href)
            text = link.text_content().strip()
            extracted_links.append({"Text": text, "URL": abs_url})
        return extracted_links

    def extract_text_content(self, tree):
        paragraphs = tree.xpath('//p')
        extracted_text = []
        for p in paragraphs:
            txt = p.text_content().strip()
            if txt:
                extracted_text.append(txt)
        return extracted_text

    def extract_images(self, tree):
        imgs = tree.xpath('//img[@src]')
        extracted_images = []
        for img in imgs:
            src = urljoin(self.url, img.get('src'))
            alt = img.get('alt', '').strip()
            extracted_images.append({"Alt Text": alt, "URL": src})
        return extracted_images

    def extract_titles(self, tree):
        titles = tree.xpath('//title/text()')
        extracted_titles = [t.strip() for t in titles if t.strip()]
        return extracted_titles

    def extract_headings(self, tree):
        extracted_headings = {}
        for level in range(1, 7):
            headings = tree.xpath(f'//h{level}/text()')
            clean_headings = [h.strip() for h in headings if h.strip()]
            if clean_headings:
                extracted_headings[f"H{level}"] = clean_headings
        return extracted_headings

    def extract_tables(self, tree):
        tables = tree.xpath('//table')
        extracted_tables = []
        for table in tables:
            table_html = html.tostring(table, pretty_print=True).decode()
            try:
                df_list = pd.read_html(table_html)
                for df in df_list:
                    extracted_tables.append(df.to_dict(orient='records'))
            except ValueError as ve:
                print(f"[WARNING] pandas.read_html failed: {ve}")
                extracted_tables.append({"Table HTML": table_html})
            except Exception as e:
                print(f"[ERROR] Unexpected error during table extraction: {e}")
                extracted_tables.append({"Error": str(e), "Table HTML": table_html})
        return extracted_tables

    def extract_advanced(self, tree, adv_opts):
        advanced_data = {}
        for label, xp in adv_opts.items():
            print("[DEBUG] Extracting advanced item:", label, "XPath:", xp)
            items = tree.xpath(xp)
            if not items:
                advanced_data[label] = "No matching elements found."
                continue
            extracted_items = []
            for elem in items:
                if isinstance(elem, html.HtmlElement):
                    extracted_items.append(elem.text_content().strip())
                else:
                    extracted_items.append(str(elem).strip())
            advanced_data[label] = extracted_items
        return advanced_data

    def extract_specific_data(self, tree, specific_opts):
        """
        Extract specific valuable data, such as leaderboard tables.
        Customize extraction logic based on the target site's structure.
        """
        specific_data = {}
        for label, xp in specific_opts.items():
            print("[DEBUG] Extracting specific data:", label, "XPath:", xp)
            items = tree.xpath(xp)
            if not items:
                specific_data[label] = "No matching elements found."
                continue
            extracted_items = []
            for elem in items:
                if isinstance(elem, html.HtmlElement):
                    # Attempt to parse table using pandas
                    table_html = html.tostring(elem, pretty_print=True).decode()
                    try:
                        df_list = pd.read_html(table_html)
                        for df in df_list:
                            extracted_items.append(df.to_dict(orient='records'))
                    except ValueError as ve:
                        print(f"[WARNING] pandas.read_html failed for {label}: {ve}")
                        extracted_items.append(elem.text_content().strip())
                    except Exception as e:
                        print(f"[ERROR] Unexpected error during specific data extraction for {label}: {e}")
                        extracted_items.append({"Error": str(e), "Content": elem.text_content().strip()})
                else:
                    extracted_items.append(str(elem).strip())
            specific_data[label] = extracted_items
        return specific_data

    # ================== FORMAT RESULT ==================
    def format_result(self, data_dict):
        """
        Formats the result dictionary into a readable string.
        You can customize this to export to JSON or other formats as needed.
        """
        formatted = json.dumps(data_dict, indent=4, ensure_ascii=False)
        return formatted

    # ===============================================================
    # AUTOMATION WINDOW CLASS
    # ===============================================================
class AutomationWindow(QDialog):
    """
    A separate window for scheduling/spider UI.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Automation & Scheduling")
        self.setGeometry(200, 200, 800, 600)
        self.parent = parent

        self.scheduler = ScrapeScheduler()
        self.workflow_manager = WorkflowManager()
        self.workflow_manager.load_workflows()

        self.setup_ui()

        # Initialize a list to keep references to threads
        self.threads = []

    def setup_ui(self):
        layout = QVBoxLayout()

        # Group for spider
        spider_group = QGroupBox("Spider / Internal Link Crawler")
        spider_layout = QGridLayout()

        label_url = QLabel("Spider Start URL:")
        self.spider_url_input = QLineEdit()
        self.spider_url_input.setPlaceholderText("https://example.com")

        label_depth = QLabel("Max Depth:")
        self.depth_spinbox = QSpinBox()
        self.depth_spinbox.setRange(1, 10)
        self.depth_spinbox.setValue(2)

        label_strategy = QLabel("Search Strategy:")
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["DFS", "BFS"])

        self.spider_button = QPushButton("Run Spider Now")
        self.spider_button.clicked.connect(self.run_spider_now)

        label_interval = QLabel("Schedule Interval (minutes):")
        self.interval_spinbox = QSpinBox()
        self.interval_spinbox.setRange(1, 1440)
        self.interval_spinbox.setValue(60)

        self.schedule_button = QPushButton("Schedule Spider")
        self.schedule_button.clicked.connect(self.schedule_spider)

        row = 0
        spider_layout.addWidget(label_url, row, 0)
        spider_layout.addWidget(self.spider_url_input, row, 1, 1, 2)
        row += 1
        spider_layout.addWidget(label_depth, row, 0)
        spider_layout.addWidget(self.depth_spinbox, row, 1)
        row += 1
        spider_layout.addWidget(label_strategy, row, 0)
        spider_layout.addWidget(self.strategy_combo, row, 1)
        row += 1
        spider_layout.addWidget(label_interval, row, 0)
        spider_layout.addWidget(self.interval_spinbox, row, 1)
        row += 1
        spider_layout.addWidget(self.spider_button, row, 0)
        spider_layout.addWidget(self.schedule_button, row, 1)

        spider_group.setLayout(spider_layout)
        layout.addWidget(spider_group)

        # Group for robots.txt
        robots_group = QGroupBox("Check Robots.txt Gracefully")
        robots_layout = QHBoxLayout()

        self.robots_url_input = QLineEdit()
        self.robots_url_input.setPlaceholderText("https://example.com")

        self.robots_check_button = QPushButton("Check Robots.txt")
        self.robots_check_button.clicked.connect(self.check_robots)

        robots_layout.addWidget(self.robots_url_input)
        robots_layout.addWidget(self.robots_check_button)
        robots_group.setLayout(robots_layout)
        layout.addWidget(robots_group)

        # Scheduler controls
        if self.scheduler:
            start_stop_group = QGroupBox("Scheduler Controls")
            s_layout = QHBoxLayout()
            self.start_sched_button = QPushButton("Start Scheduler")
            self.start_sched_button.clicked.connect(self.start_scheduler)
            self.stop_sched_button = QPushButton("Stop Scheduler")
            self.stop_sched_button.clicked.connect(self.stop_scheduler)

            s_layout.addWidget(self.start_sched_button)
            s_layout.addWidget(self.stop_sched_button)
            start_stop_group.setLayout(s_layout)
            layout.addWidget(start_stop_group)
        else:
            info_lbl = QLabel("Scheduler not available. Please ensure spider_scheduling.py is correctly configured.")
            info_lbl.setWordWrap(True)
            layout.addWidget(info_lbl)

        # Workflow Management
        workflow_group = QGroupBox("Workflow Management")
        workflow_layout = QHBoxLayout()

        self.save_workflow_button = QPushButton("Save Current Task as Workflow")
        self.save_workflow_button.clicked.connect(self.save_workflow)

        self.load_workflow_button = QPushButton("Load Workflow")
        self.load_workflow_button.clicked.connect(self.load_workflow)

        workflow_layout.addWidget(self.save_workflow_button)
        workflow_layout.addWidget(self.load_workflow_button)
        workflow_group.setLayout(workflow_layout)
        layout.addWidget(workflow_group)

        # Export Results
        export_group = QGroupBox("Export Options")
        export_layout = QHBoxLayout()

        self.export_excel_button = QPushButton("Export to Excel")
        self.export_excel_button.clicked.connect(self.export_to_excel)

        self.export_sql_button = QPushButton("Export to SQL Server")
        self.export_sql_button.clicked.connect(self.export_to_sqlserver)

        export_layout.addWidget(self.export_excel_button)
        export_layout.addWidget(self.export_sql_button)
        export_group.setLayout(export_layout)
        layout.addWidget(export_group)

        self.setLayout(layout)

    def run_spider_now(self):
        url = self.spider_url_input.text().strip()
        depth = self.depth_spinbox.value()
        strategy = self.strategy_combo.currentText().lower()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL.")
            return

        options = {
            "Links": True,
            "Text Content": True,
            "Images": True,
            "Titles": True,
            "Headings": True,
            "Tables": True,
            "Load Dynamic Content": False,  # Adjust as needed
            "Search Strategy": strategy,
            "Max Depth": depth,
            "Advanced Options": {},
            "Specific Data Extraction": {}
        }

        # Example: Specific Data Extraction for Dota 2 Leaderboard
        specific_dict = {
            "Dota2 Leaderboard": "//table[contains(@class, 'leaderboard')]"  # Placeholder XPath
        }
        options["Specific Data Extraction"] = specific_dict

        # Check if user selected anything
        basic_selected = any(options.get(k, False) for k in ["Links","Text Content","Images","Titles","Headings","Tables"])
        advanced_selected = len(options.get("Advanced Options", {})) > 0
        specific_selected = len(options.get("Specific Data Extraction", {})) > 0

        if not basic_selected and not advanced_selected and not specific_selected:
            QMessageBox.warning(self, "Input Error", "Please select at least one extraction option.")
            return

        self.spider_button.setEnabled(False)
        QMessageBox.information(self, "Scraping Started", f"Scraping started for {url}. Please check the export options after completion.")

        # Run scraping in a separate thread
        thread = QThread()
        worker = AutomationWorker(url, options)
        worker.moveToThread(thread)

        # Connect signals
        thread.started.connect(worker.run)
        worker.finished.connect(self.handle_scraping_result)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        worker.error.connect(self.handle_scraping_error)
        worker.error.connect(thread.quit)
        worker.error.connect(worker.deleteLater)

        # Keep a reference to the thread to prevent garbage collection
        self.threads.append(thread)

        thread.start()

    def handle_scraping_result(self, result):
        print("[INFO] Automation Scraping finished. Displaying result...")
        QMessageBox.information(self, "Scraping Completed", "Scraping completed successfully. Please use the export options to save your data.")
        self.spider_button.setEnabled(True)
        # Display the result in a separate dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("Scraping Results")
        dialog.resize(800, 600)
        layout = QVBoxLayout()
        txt = QTextEdit()
        txt.setReadOnly(True)
        txt.setText(result)
        layout.addWidget(txt)
        dialog.setLayout(layout)
        dialog.exec_()

    def handle_scraping_error(self, error_message):
        QMessageBox.critical(self, "Error", error_message)
        self.spider_button.setEnabled(True)

    def schedule_spider(self):
        url = self.spider_url_input.text().strip()
        depth = self.depth_spinbox.value()
        strategy = self.strategy_combo.currentText().lower()
        interval = self.interval_spinbox.value()

        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL.")
            return

        options = {
            "Links": True,
            "Text Content": True,
            "Images": True,
            "Titles": True,
            "Headings": True,
            "Tables": True,
            "Load Dynamic Content": False,  # Adjust as needed
            "Search Strategy": strategy,
            "Max Depth": depth,
            "Advanced Options": {},
            "Specific Data Extraction": {}
        }

        # Example: Specific Data Extraction for Dota 2 Leaderboard
        specific_dict = {
            "Dota2 Leaderboard": "//table[contains(@class, 'leaderboard')]"  # Placeholder XPath
        }
        options["Specific Data Extraction"] = specific_dict

        self.scheduler.schedule_spider(url, options, run_interval_minutes=interval)
        QMessageBox.information(self, "Spider Scheduled",
                                f"Spider for {url} scheduled every {interval} minutes.")

    def start_scheduler(self):
        self.scheduler.start()
        QMessageBox.information(self, "Scheduler", "Scheduler started in background.")

    def stop_scheduler(self):
        self.scheduler.stop()
        QMessageBox.information(self, "Scheduler", "Scheduler stopped.")

    def save_workflow(self):
        """
        Saves the current spider configuration as a workflow.
        """
        url = self.spider_url_input.text().strip()
        depth = self.depth_spinbox.value()
        strategy = self.strategy_combo.currentText().lower()
        interval = self.interval_spinbox.value()

        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL to save as workflow.")
            return

        workflow_name, ok = QInputDialog.getText(self, "Save Workflow", "Enter workflow name:")
        if ok and workflow_name:
            workflow = {
                "name": workflow_name,
                "url": url,
                "depth": depth,
                "strategy": strategy,
                "interval": interval
            }
            self.workflow_manager.add_workflow(workflow)
            self.workflow_manager.save_workflows()
            QMessageBox.information(self, "Workflow Saved", f"Workflow '{workflow_name}' saved successfully.")

    def load_workflow(self):
        """
        Loads a saved workflow and populates the fields.
        """
        workflows = self.workflow_manager.get_workflows()
        if not workflows:
            QMessageBox.information(self, "No Workflows", "No workflows available to load.")
            return

        workflow_names = [wf.get("name", "Unnamed") for wf in workflows]
        selected_name, ok = QInputDialog.getItem(self, "Load Workflow", "Select a workflow to load:", workflow_names, 0, False)
        if ok and selected_name:
            selected_workflow = next((wf for wf in workflows if wf.get("name") == selected_name), None)
            if selected_workflow:
                self.spider_url_input.setText(selected_workflow.get("url", ""))
                self.depth_spinbox.setValue(selected_workflow.get("depth", 2))
                strategy = selected_workflow.get("strategy", "dfs").upper()
                index = self.strategy_combo.findText(strategy)
                if index != -1:
                    self.strategy_combo.setCurrentIndex(index)
                self.interval_spinbox.setValue(selected_workflow.get("interval", 60))
                QMessageBox.information(self, "Workflow Loaded", f"Workflow '{selected_name}' loaded successfully.")

    def export_to_excel(self):
        """
        Exports the latest scraping results to Excel.
        """
        # Prompt user to select the file to export
        filename, _ = QFileDialog.getSaveFileName(self, "Export to Excel", "", "Excel Files (*.xlsx)")
        if filename:
            # Implement actual export logic here
            # Assuming you have access to the latest_results stored somewhere
            # For example, you might store the latest results in a shared variable or pass them via signals
            # Here, we'll assume a simple implementation using spider_scrape function
            url = self.url_input.text().strip()
            if not url:
                QMessageBox.warning(self, "Export Error", "No URL specified for scraping.")
                return

            try:
                # Perform scraping using spider_scrape from spider_scheduling.py
                results = spider_scrape(url, self.get_default_options())
                export_results_to_excel(results, filename)
                QMessageBox.information(self, "Export to Excel", f"Results exported successfully to {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Export Failed", f"Failed to export to Excel:\n{str(e)}")

    def export_to_sqlserver(self):
        """
        Exports the latest scraping results to SQL Server.
        """
        # Prompt user for connection details
        connection_string, ok = QInputDialog.getText(self, "SQL Server Connection", 
                                                    "Enter SQL Server connection string:")
        if ok and connection_string:
            table_name, ok = QInputDialog.getText(self, "Table Name", "Enter target table name:")
            if ok and table_name:
                # Implement actual export logic here
                # Assuming you have access to the latest_results stored somewhere
                url = self.spider_url_input.text().strip()
                if not url:
                    QMessageBox.warning(self, "Export Error", "No URL specified for scraping.")
                    return

                try:
                    # Perform scraping using spider_scrape from spider_scheduling.py
                    results = spider_scrape(url, self.get_default_options())
                    export_results_to_sqlserver(results, connection_string, table_name)
                    QMessageBox.information(self, "Export to SQL Server", f"Results exported successfully to table '{table_name}'")
                except Exception as e:
                    QMessageBox.critical(self, "Export Failed", f"Failed to export to SQL Server:\n{str(e)}")

    def get_default_options(self):
        """
        Returns the default scraping options. Modify as needed.
        """
        return {
            "Links": True,
            "Text Content": True,
            "Images": True,
            "Titles": True,
            "Headings": True,
            "Tables": True,
            "Load Dynamic Content": False,
            "Advanced Options": {},
            "Specific Data Extraction": {
                "Dota2 Leaderboard": "//table[contains(@class, 'leaderboard')]"  # Placeholder XPath
            }
        }

    def analyze_parsed_data_deepseek(self):
        parsed_text = self.output_area.toPlainText().strip()
        if not parsed_text:
            QMessageBox.warning(self, "No Data", "No parsed data in the output area to analyze.")
            return

        prompt = self.deepseek_prompt_input.text().strip()
        if not prompt:
            QMessageBox.warning(self, "No Prompt", "Please enter a prompt for DeepSeek before analyzing.")
            return

        # Combine them
        combined_prompt = (
            f"Parsed page data:\n\n{parsed_text}\n\n"
            f"User prompt: {prompt}\n\n"
            "."
        )
        print("[DEBUG] Final combined prompt length:", len(combined_prompt))

        # Implement prompt chunking to keep tokens low
        try:
            analysis = self.handle_large_prompt(combined_prompt)
        except Exception as e:
            msg = f"Failed to query DeepSeek:\n{str(e)}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)
            return

        base_dir = os.path.expanduser("~/Desktop/txt_files")  # Updated to a cross-platform path
        if not os.path.exists(base_dir):
            os.makedirs(base_dir)
        fname = os.path.join(base_dir, f"deepseek_analysis_{self.deepseek_file_counter}.txt")
        self.deepseek_file_counter += 1

        try:
            with open(fname, "w", encoding="utf-8") as f:
                f.write(analysis)
            QMessageBox.information(self, "DeepSeek Analysis Saved", f"DeepSeek analysis saved to:\n{fname}")
        except Exception as e:
            msg = f"Could not save DeepSeek response:\n{e}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)

    def handle_large_prompt(self, prompt, chunk_size=3000):
        """
        Handles large prompts by chunking and aggregating responses.
        Adjust chunk_size based on your needs and DeepSeek's token limits.
        """
        # Simple chunking by characters
        def chunk_text(full_text, size):
            return [full_text[i:i+size] for i in range(0, len(full_text), size)]

        chunks = chunk_text(prompt, chunk_size)
        print(f"[DEBUG] Prompt split into {len(chunks)} chunks.")

        analysis_responses = []
        for idx, chunk in enumerate(chunks, start=1):
            sub_prompt = f"Part {idx} of the data:\n\n{chunk}\n\n."
            print(f"[DEBUG] Sending chunk {idx} to DeepSeek.")
            try:
                response_chunk = ask_deepseek(sub_prompt)
                analysis_responses.append(f"--- Part {idx} ---\n{response_chunk}\n")
            except Exception as e:
                print(f"[ERROR] Chunk {idx} failed: {e}")
                analysis_responses.append(f"--- Part {idx} ---\n[ERROR] Failed to process this chunk.\n")

        final_analysis = "\n".join(analysis_responses)
        return final_analysis

    # ===============================================================
    # CLOSE EVENT HANDLING
    # ===============================================================
    def closeEvent(self, event):
        """
        Override the closeEvent to ensure all threads are properly terminated.
        """
        print("[INFO] AutomationWindow is closing. Ensuring all threads are terminated.")
        for thread in self.threads:
            if thread.isRunning():
                thread.quit()
                thread.wait()
        event.accept()