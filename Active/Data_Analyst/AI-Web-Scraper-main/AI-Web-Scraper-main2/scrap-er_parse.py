# scrap-er_parse_v2.py

import sys
import os
import random
import traceback

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QCheckBox, QTextEdit, QGroupBox, QMessageBox,
    QDialog, QGridLayout, QScrollArea, QSpinBox,
    QComboBox
)
from PyQt5.QtCore import Qt, QObject, pyqtSignal, QThread
from lxml import html
from urllib.parse import urljoin, urlparse
import requests

# Import your ask_deepseek function from DEEPSEEK_API.py
from DEEPSEEK_API import ask_deepseek

# Import spider/scheduling logic from your separate file (spider_scheduling.py or spiderautomation.py)
# Ensure that file defines: get_robots_txt, spider_scrape, ScrapeScheduler, etc.
try:
    from spider_scheduling import (
        get_robots_txt,
        spider_scrape,
        ScrapeScheduler
    )
    SPIDER_MODULE_AVAILABLE = True
except ImportError:
    print("[WARN] Could not import spider_scheduling module. Spider features will be unavailable.")
    SPIDER_MODULE_AVAILABLE = False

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
# WORKER CLASS (BASIC + ADVANCED EXTRACTION)
# ===============================================================
class Worker(QObject):
    """
    Worker class to perform web scraping in a background thread.
    """
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, url, options):
        super().__init__()
        self.url = url
        self.options = options

    def run(self):
        print("[INFO] Worker thread started.")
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

            result = ""

            # ================== BASIC EXTRACTION ==================
            if self.options.get("Links"):
                print("[DEBUG] Extracting links...")
                result += self.extract_links(tree)

            if self.options.get("Text Content"):
                print("[DEBUG] Extracting text content...")
                result += self.extract_text_content(tree)

            if self.options.get("Images"):
                print("[DEBUG] Extracting images...")
                result += self.extract_images(tree)

            if self.options.get("Titles"):
                print("[DEBUG] Extracting titles...")
                result += self.extract_titles(tree)

            if self.options.get("Headings"):
                print("[DEBUG] Extracting headings...")
                result += self.extract_headings(tree)

            if self.options.get("Tables"):
                print("[DEBUG] Extracting tables...")
                result += self.extract_tables(tree)

            # ================== ADVANCED EXTRACTION ==================
            advanced_options = self.options.get("Advanced Options", {})
            if advanced_options:
                print("[DEBUG] Extracting advanced options content...")
                result += self.extract_advanced(tree, advanced_options)

            if not result.strip():
                result = "No data extracted. Please select at least one option."

            print("[INFO] Extraction completed. Emitting results.")
            self.finished.emit(result)

        except Exception as e:
            trace = traceback.format_exc()
            err_msg = f"An error occurred: {str(e)}\n{trace}"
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
        print("[INFO] Using Requests to fetch content.")
        sess = requests.Session()
        sess.headers.update(headers)
        if proxies:
            sess.proxies.update(proxies)

        print(f"[DEBUG] Sending GET request to {url}")
        r = sess.get(url, timeout=15)
        print(f"[DEBUG] Received response with status code: {r.status_code}")
        r.raise_for_status()
        return r.text

    def fetch_with_playwright(self, url, headers, proxies):
        print("[INFO] Using Playwright+Stealth to fetch content.")
        from playwright.sync_api import sync_playwright
        from playwright_stealth import stealth_sync

        with sync_playwright() as p:
            launch_args = {
                "headless": True,
                "args": [
                    "--disable-blink-features=AutomationControlled",
                    "--disable-gpu",
                    "--no-sandbox"
                ]
            }
            print("[DEBUG] Launching browser with Playwright.")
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
                print(f"[DEBUG] Setting proxy for Playwright: {proxies['http']}")

            context = browser.new_context(**context_args)
            page = context.new_page()
            stealth_sync(page)

            print(f"[DEBUG] Navigating to {url} with Playwright.")
            page.goto(url, timeout=30000, wait_until="domcontentloaded")
            content = page.content()
            print("[DEBUG] Retrieved page content via Playwright.")
            browser.close()
            return content

    # ================== BASIC EXTRACTION FUNCTIONS ==================
    def extract_links(self, tree):
        result = "=== Links ===\n"
        links = tree.xpath('//a[@href]')
        for link in links:
            href = link.get('href')
            abs_url = urljoin(self.url, href)
            text = link.text_content().strip()
            result += f"Text: {text}\nURL: {abs_url}\n\n"
        return result + "\n"

    def extract_text_content(self, tree):
        result = "=== Text Content ===\n"
        paragraphs = tree.xpath('//p')
        for p in paragraphs:
            txt = p.text_content().strip()
            if txt:
                result += txt + "\n\n"
        return result + "\n"

    def extract_images(self, tree):
        result = "=== Images ===\n"
        imgs = tree.xpath('//img[@src]')
        for img in imgs:
            src = urljoin(self.url, img.get('src'))
            alt = img.get('alt', '').strip()
            result += f"Alt Text: {alt}\nURL: {src}\n\n"
        return result + "\n"

    def extract_titles(self, tree):
        result = "=== Title ===\n"
        titles = tree.xpath('//title/text()')
        for t in titles:
            result += t.strip() + "\n\n"
        return result + "\n"

    def extract_headings(self, tree):
        result = "=== Headings ===\n"
        for level in range(1, 7):
            headings = tree.xpath(f'//h{level}/text()')
            for h in headings:
                text = h.strip()
                if text:
                    result += text + "\n"
        return result + "\n"

    def extract_tables(self, tree):
        result = "=== Tables ===\n"
        tables = tree.xpath('//table')
        for i, tab in enumerate(tables, start=1):
            table_html = html.tostring(tab, pretty_print=True).decode()
            result += f"Table {i}:\n{table_html}\n\n"
        return result + "\n"

    # ================== ADVANCED EXTRACTION ==================
    def extract_advanced(self, tree, adv_opts):
        result = "=== Advanced Extraction ===\n"
        for label, xp in adv_opts.items():
            print("[DEBUG] Extracting advanced item:", label, "XPath:", xp)
            items = tree.xpath(xp)
            result += f"\n--- {label} ---\n"
            if not items:
                result += "No matching elements found.\n"
                continue
            for elem in items:
                if isinstance(elem, html.HtmlElement):
                    txt_val = elem.text_content().strip()
                    result += txt_val + "\n"
                else:
                    result += str(elem).strip() + "\n"
        return result + "\n"


# ===============================================================
# AUTOMATION WINDOW (Same as before, but no changes needed)
# ===============================================================
class AutomationWindow(QDialog):
    """
    A separate window for scheduling/spider UI.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Automation & Scheduling")
        self.setGeometry(200, 200, 600, 400)

        self.scheduler = None
        if SPIDER_MODULE_AVAILABLE:
            self.scheduler = ScrapeScheduler()
        self.setup_ui()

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
            info_lbl = QLabel("APScheduler not installed or spider module missing. Scheduling disabled.")
            info_lbl.setWordWrap(True)
            layout.addWidget(info_lbl)

        self.setLayout(layout)

    def run_spider_now(self):
        if not SPIDER_MODULE_AVAILABLE:
            QMessageBox.warning(self, "Module Missing", "Spider module not available.")
            return
        url = self.spider_url_input.text().strip()
        depth = self.depth_spinbox.value()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL.")
            return

        print(f"[DEBUG] Running spider for URL: {url} with depth: {depth}")
        results = spider_scrape(url, depth=depth)
        msg = f"Spider results for {url} (depth={depth}):\n\n{results}"
        dialog = QDialog(self)
        dialog.setWindowTitle("Spider Results")
        d_layout = QVBoxLayout()
        text_area = QTextEdit()
        text_area.setReadOnly(True)
        text_area.setText(str(msg))
        d_layout.addWidget(text_area)
        dialog.setLayout(d_layout)
        dialog.resize(600, 400)
        dialog.exec_()

    def schedule_spider(self):
        if not self.scheduler:
            QMessageBox.warning(self, "No Scheduler", "APScheduler not available.")
            return
        url = self.spider_url_input.text().strip()
        depth = self.depth_spinbox.value()
        interval = self.interval_spinbox.value()

        print(f"[DEBUG] Scheduling spider for URL: {url} every {interval} minutes with depth: {depth}")
        self.scheduler.schedule_spider(url, depth=depth, run_interval_minutes=interval)
        QMessageBox.information(self, "Spider Scheduled",
                                f"Spider for {url} scheduled every {interval} minutes.")

    def start_scheduler(self):
        if self.scheduler:
            print("[DEBUG] Starting scheduler.")
            self.scheduler.start()
            QMessageBox.information(self, "Scheduler", "Scheduler started in background.")
        else:
            QMessageBox.warning(self, "No Scheduler", "APScheduler not available.")

    def stop_scheduler(self):
        if self.scheduler:
            print("[DEBUG] Stopping scheduler.")
            self.scheduler.stop()
            QMessageBox.information(self, "Scheduler", "Scheduler stopped.")
        else:
            QMessageBox.warning(self, "No Scheduler", "APScheduler not available.")

    def check_robots(self):
        if not SPIDER_MODULE_AVAILABLE:
            QMessageBox.warning(self, "Module Missing", "Spider module not available.")
            return
        url = self.robots_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "No URL", "Please enter a valid URL.")
            return

        try:
            print(f"[DEBUG] Fetching robots.txt for URL: {url}")
            content = get_robots_txt(url, use_stealth=True)
            if not content.strip():
                QMessageBox.information(self, "Robots.txt",
                                        "No valid robots.txt found or request blocked.")
                return

            # If we got something, analyze with DeepSeek
            print("[INFO] Analyzing robots.txt with DeepSeek...")
            prompt = (
                "Analyze the following robots.txt file. In a table, identify allowed vs disallowed scraping, "
                "and provide a summary at the end.\n\n" + content
            )
            print("[DEBUG] Sending prompt to DeepSeek.")
            analysis = ask_deepseek(prompt)

            # Show it
            dialog = QDialog(self)
            dialog.setWindowTitle("Robots.txt + DeepSeek Analysis")
            dialog.resize(800, 600)

            layout = QVBoxLayout()
            txt = QTextEdit()
            txt.setReadOnly(True)
            combined = (
                "===== Robots.txt Content =====\n"
                + content
                + "\n\n===== DeepSeek Analysis =====\n"
                + analysis
            )
            txt.setText(combined)
            layout.addWidget(txt)
            dialog.setLayout(layout)
            dialog.exec_()

        except Exception as e:
            msg = f"Failed to fetch or analyze robots.txt:\n{str(e)}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)


# ===============================================================
# MAIN WINDOW: includes big advanced extraction categories
# ===============================================================
class MainWindow(QMainWindow):
    """
    Main application window with big advanced extraction
    options + automation button + graceful robots.txt handling.
    """

    def __init__(self):
        super().__init__()
        print("[INFO] Initializing MainWindow...")
        self.setWindowTitle("Advanced Web Scraper with Full Advanced Extraction + Automation")
        self.setGeometry(100, 100, 1200, 800)
        self.deepseek_file_counter = 1
        self.setup_ui()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()

        # URL row
        url_layout = QHBoxLayout()
        url_label = QLabel("URL:")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter the URL to scrape")
        url_layout.addWidget(url_label)
        url_layout.addWidget(self.url_input)

        self.robots_button = QPushButton("Robots.txt")
        self.robots_button.clicked.connect(self.fetch_robots_txt)
        url_layout.addWidget(self.robots_button)

        self.advanced_button = QPushButton("Advanced")
        self.advanced_button.setCheckable(True)
        self.advanced_button.clicked.connect(self.toggle_advanced_options)
        url_layout.addWidget(self.advanced_button)
        main_layout.addLayout(url_layout)

        # Basic extraction
        options_group = QGroupBox("Select Elements to Extract (Basic)")
        options_layout = QVBoxLayout()

        self.checkboxes = {
            "Links": QCheckBox("Links"),
            "Text Content": QCheckBox("Text Content"),
            "Images": QCheckBox("Images"),
            "Titles": QCheckBox("Titles"),
            "Headings": QCheckBox("Headings"),
            "Tables": QCheckBox("Tables")
        }

        for cb in self.checkboxes.values():
            cb.setChecked(False)
            options_layout.addWidget(cb)

        options_group.setLayout(options_layout)
        main_layout.addWidget(options_group)

        # Fetch & Parse
        self.fetch_button = QPushButton("Fetch and Parse")
        self.fetch_button.clicked.connect(self.start_scraping)
        main_layout.addWidget(self.fetch_button)

        # Output + Analyze
        output_analysis_layout = QHBoxLayout()
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        self.output_area.setMinimumHeight(300)
        output_analysis_layout.addWidget(self.output_area)

        # Container for user prompt
        right_side_layout = QVBoxLayout()
        prompt_label = QLabel("DeepSeek Prompt for Parsed Data:")
        self.deepseek_prompt_input = QLineEdit()
        self.deepseek_prompt_input.setPlaceholderText("Enter your question or instructions here...")

        self.analyze_output_button = QPushButton("Analyze Output with DeepSeek")
        self.analyze_output_button.clicked.connect(self.analyze_parsed_data_deepseek)

        right_side_layout.addWidget(prompt_label)
        right_side_layout.addWidget(self.deepseek_prompt_input)
        right_side_layout.addWidget(self.analyze_output_button)
        right_side_layout.addStretch()

        output_analysis_layout.addLayout(right_side_layout)
        main_layout.addLayout(output_analysis_layout)

        # Advanced group (hidden)
        self.advanced_options_group = QGroupBox("Advanced Options")
        self.advanced_options_group.setVisible(False)
        adv_layout = QVBoxLayout()

        self.dynamic_content_cb = QCheckBox("Load Dynamic Content (Playwright + Stealth)")
        adv_layout.addWidget(self.dynamic_content_cb)

        explanation_label = QLabel(
            "Selecting 'Load Dynamic Content' uses a headless browser to handle JavaScript. "
            "If not checked, static requests are used."
        )
        explanation_label.setWordWrap(True)
        adv_layout.addWidget(explanation_label)

        # ========== Reintroduced Advanced Categories ==========
        # We'll make a scroll area for them.
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        adv_container = QWidget()
        adv_container_layout = QVBoxLayout(adv_container)

        # Contact Info
        contact_box = QGroupBox("Contact Info")
        contact_layout = QVBoxLayout()
        self.adv_contact_info = {
            "Email Addresses (mailto)": {
                "desc": "Links with mailto:",
                "xpath": "//a[contains(@href,'mailto:')]"
            },
            "Phone Numbers (tel:)": {
                "desc": "Links with tel:",
                "xpath": "//a[contains(@href,'tel:')]"
            },
            "Physical Address": {
                "desc": "<address> or .contact class",
                "xpath": "//address | //div[contains(@class,'contact') and contains(text(),'Address')]"
            },
        }
        self.adv_contact_checkboxes = {}
        for label, info in self.adv_contact_info.items():
            cb = QCheckBox(label)
            self.adv_contact_checkboxes[label] = cb
            desc_label = QLabel(info["desc"])
            desc_label.setWordWrap(True)

            contact_layout.addWidget(cb)
            contact_layout.addWidget(desc_label)

        contact_box.setLayout(contact_layout)
        adv_container_layout.addWidget(contact_box)

        # Social/E-commerce
        social_box = QGroupBox("Social / E-commerce")
        social_layout = QVBoxLayout()
        self.adv_social_info = {
            "E-commerce Product Price": {
                "desc": "Price from a span/div containing 'price'",
                "xpath": "//span[contains(@class,'price')] | //div[contains(@class,'price')]"
            },
            "Add to Cart Buttons": {
                "desc": "Buttons containing 'Add to Cart'",
                "xpath": "//button[contains(text(),'Add to Cart')]"
            },
            "Review Block": {
                "desc": "Any div with 'review' in class",
                "xpath": "//div[contains(@class, 'review')]"
            },
            "Social Media Links": {
                "desc": "Links referencing fb, twitter, etc.",
                "xpath": "//a[contains(@href,'facebook')] | //a[contains(@href,'twitter')] | //a[contains(@href,'instagram')]"
            },
            "Breadcrumb Links": {
                "desc": "Typical e-commerce breadcrumb nav",
                "xpath": "//nav[@aria-label='breadcrumb']//a | //div[contains(@class,'breadcrumb')]//a"
            },
        }
        self.adv_social_checkboxes = {}
        for label, info in self.adv_social_info.items():
            cb = QCheckBox(label)
            self.adv_social_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            social_layout.addWidget(cb)
            social_layout.addWidget(d_lbl)

        social_box.setLayout(social_layout)
        adv_container_layout.addWidget(social_box)

        # Metadata / SEO
        meta_box = QGroupBox("Metadata / SEO")
        meta_layout = QVBoxLayout()
        self.adv_meta_info = {
            "JSON-LD Structured Data": {
                "desc": "script type='application/ld+json'",
                "xpath": "//script[@type='application/ld+json']"
            },
            "Meta OG:Title": {
                "desc": "content from <meta property='og:title'>",
                "xpath": "//meta[@property='og:title']/@content"
            },
            "OpenGraph Image (OG:image)": {
                "desc": "content from <meta property='og:image'>",
                "xpath": "//meta[@property='og:image']/@content"
            },
            "Meta Description": {
                "desc": "content from <meta name='description'>",
                "xpath": "//meta[@name='description']/@content"
            },
            "Canonical Link": {
                "desc": "<link rel='canonical'> href",
                "xpath": "//link[@rel='canonical']/@href"
            },
            "Page Language (html lang)": {
                "desc": "lang attribute from <html>",
                "xpath": "//html/@lang"
            }
        }
        self.adv_meta_checkboxes = {}
        for label, info in self.adv_meta_info.items():
            cb = QCheckBox(label)
            self.adv_meta_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            meta_layout.addWidget(cb)
            meta_layout.addWidget(d_lbl)

        meta_box.setLayout(meta_layout)
        adv_container_layout.addWidget(meta_box)

        # Other
        other_box = QGroupBox("Other / Misc")
        other_layout = QVBoxLayout()
        self.adv_other_info = {
            "Cookie Consent Banner": {
                "desc": "class/id containing 'cookie-consent'",
                "xpath": "//*[contains(@class,'cookie-consent') or contains(@id,'cookie-consent')]"
            },
            "Important Disclaimers": {
                "desc": "'disclaimer' in class/id",
                "xpath": "//*[contains(@class,'disclaimer') or contains(@id,'disclaimer')]"
            },
            "Scripts with src": {
                "desc": "<script> tags with src",
                "xpath": "//script[@src]"
            },
            "Company Name in Footer": {
                "desc": "Search <footer> for text containing '©', 'Inc.', or 'LLC'",
                "xpath": "//footer//*[contains(text(),'©') or contains(text(),'Inc.') or contains(text(),'LLC')]"
            }
        }
        self.adv_other_checkboxes = {}
        for label, info in self.adv_other_info.items():
            cb = QCheckBox(label)
            self.adv_other_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            other_layout.addWidget(cb)
            other_layout.addWidget(d_lbl)

        other_box.setLayout(other_layout)
        adv_container_layout.addWidget(other_box)

        adv_container_layout.addStretch()
        scroll_area.setWidget(adv_container)
        adv_layout.addWidget(scroll_area)

        # ========== Automation Button ========== 
        self.automation_button = QPushButton("Automation")
        self.automation_button.clicked.connect(self.open_automation_ui)
        adv_layout.addWidget(self.automation_button)

        self.advanced_options_group.setLayout(adv_layout)
        main_layout.addWidget(self.advanced_options_group)

        central_widget.setLayout(main_layout)

    # Toggling advanced
    def toggle_advanced_options(self, checked):
        print("[INFO] Advanced toggled:", "ON" if checked else "OFF")
        self.advanced_options_group.setVisible(checked)

    # Opening the automation UI
    def open_automation_ui(self):
        if not SPIDER_MODULE_AVAILABLE:
            QMessageBox.warning(self, "Spider Module Missing", 
                                "spider_scheduling.py not found. Automation features unavailable.")
            return
        dialog = AutomationWindow(self)
        dialog.exec_()

    # ============== ROBOTS.TXT Handling ==============
    def fetch_robots_txt(self):
        """
        We'll call get_robots_txt from spider_scheduling to do a stealth fetch
        or fallback to requests, then feed to DeepSeek if found.
        """
        if not SPIDER_MODULE_AVAILABLE:
            QMessageBox.warning(self, "Spider Module Missing", 
                                "Could not import spider_scheduling. No robots.txt function available.")
            return

        url = self.robots_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "No URL", "Please enter a valid URL.")
            return

        try:
            print(f"[DEBUG] Fetching robots.txt for URL: {url}")
            content = get_robots_txt(url, use_stealth=True)
            if not content.strip():
                QMessageBox.information(self, "Robots.txt",
                                        "No valid robots.txt found or request blocked.")
                return

            # If we got something, analyze with DeepSeek
            print("[INFO] Analyzing robots.txt with DeepSeek...")
            prompt = (
                "Analyze the following robots.txt file. In a table, identify allowed vs disallowed scraping, "
                "and provide a summary at the end.\n\n" + content
            )
            print("[DEBUG] Sending prompt to DeepSeek.")
            analysis = ask_deepseek(prompt)

            # Show it
            dialog = QDialog(self)
            dialog.setWindowTitle("Robots.txt + DeepSeek Analysis")
            dialog.resize(800, 600)

            layout = QVBoxLayout()
            txt = QTextEdit()
            txt.setReadOnly(True)
            combined = (
                "===== Robots.txt Content =====\n"
                + content
                + "\n\n===== DeepSeek Analysis =====\n"
                + analysis
            )
            txt.setText(combined)
            layout.addWidget(txt)
            dialog.setLayout(layout)
            dialog.exec_()

        except Exception as e:
            msg = f"Failed to fetch or analyze robots.txt:\n{str(e)}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)

    # ============== START SCRAPING ==============
    def start_scraping(self):
        """
        Gathers user selections from both Basic and Advanced, spawns a Worker.
        """
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL.")
            return

        # Basic checks
        options = {key: cb.isChecked() for key, cb in self.checkboxes.items()}
        # Dynamic
        options["Load Dynamic Content"] = self.dynamic_content_cb.isChecked()

        # Gather advanced from each category
        advanced_dict = {}
        # Contact Info
        for label, cb in self.adv_contact_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_contact_info[label]["xpath"]
                advanced_dict[label] = xp

        # Social/E-commerce
        for label, cb in self.adv_social_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_social_info[label]["xpath"]
                advanced_dict[label] = xp

        # Metadata/SEO
        for label, cb in self.adv_meta_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_meta_info[label]["xpath"]
                advanced_dict[label] = xp

        # Other
        for label, cb in self.adv_other_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_other_info[label]["xpath"]
                advanced_dict[label] = xp

        options["Advanced Options"] = advanced_dict

        # Check if user selected anything
        basic_selected = any(options.get(k, False) for k in ["Links","Text Content","Images","Titles","Headings","Tables"])
        advanced_selected = len(advanced_dict) > 0

        if not basic_selected and not advanced_selected:
            QMessageBox.warning(self, "Input Error", "Please select at least one extraction option.")
            return

        print("[DEBUG] Starting scraping process.")
        self.fetch_button.setEnabled(False)
        self.output_area.clear()
        self.output_area.append("Fetching and parsing... Please wait.\n")

        self.thread = QThread()
        self.worker = Worker(url, options)
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.display_result)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.error.connect(self.display_error)
        self.worker.error.connect(self.thread.quit)
        self.worker.error.connect(self.worker.deleteLater)

        self.thread.start()

    def display_result(self, result):
        print("[INFO] Scraping finished. Displaying result...")
        self.output_area.clear()
        self.output_area.append(result)
        self.fetch_button.setEnabled(True)

    def display_error(self, error_message):
        QMessageBox.critical(self, "Error", error_message)
        self.output_area.clear()
        self.output_area.append(error_message)
        self.fetch_button.setEnabled(True)

    # ============== DEEPSEEK ANALYSIS FOR PARSED DATA ==============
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
            "Please provide a helpful answer based on that data."
        )
        print("[DEBUG] Final combined prompt length:", len(combined_prompt))

        # Directly send the combined prompt without chunking
        try:
            print("[DEBUG] Sending combined prompt to DeepSeek.")
            analysis = ask_deepseek(combined_prompt)
        except Exception as e:
            msg = f"Failed to query DeepSeek:\n{str(e)}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)
            return

        base_dir = r"C:\Users\Garrett\Desktop\txt files"
        if not os.path.exists(base_dir):
            os.makedirs(base_dir)
            print(f"[DEBUG] Created directory: {base_dir}")
        fname = os.path.join(base_dir, f"deepseek_analysis_{self.deepseek_file_counter}.txt")
        self.deepseek_file_counter += 1

        try:
            print(f"[DEBUG] Saving analysis to {fname}")
            with open(fname, "w", encoding="utf-8") as f:
                f.write(analysis)
            QMessageBox.information(self, "DeepSeek Analysis Saved", f"DeepSeek analysis saved to:\n{fname}")
        except Exception as e:
            msg = f"Could not save DeepSeek response:\n{e}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)


# ===============================================================
# MAIN WINDOW: includes big advanced extraction categories
# ===============================================================
class MainWindow(QMainWindow):
    """
    Main application window with big advanced extraction
    options + automation button + graceful robots.txt handling.
    """

    def __init__(self):
        super().__init__()
        print("[INFO] Initializing MainWindow...")
        self.setWindowTitle("Advanced Web Scraper with Full Advanced Extraction + Automation")
        self.setGeometry(100, 100, 1200, 800)
        self.deepseek_file_counter = 1
        self.setup_ui()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()

        # URL row
        url_layout = QHBoxLayout()
        url_label = QLabel("URL:")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter the URL to scrape")
        url_layout.addWidget(url_label)
        url_layout.addWidget(self.url_input)

        self.robots_button = QPushButton("Robots.txt")
        self.robots_button.clicked.connect(self.fetch_robots_txt)
        url_layout.addWidget(self.robots_button)

        self.advanced_button = QPushButton("Advanced")
        self.advanced_button.setCheckable(True)
        self.advanced_button.clicked.connect(self.toggle_advanced_options)
        url_layout.addWidget(self.advanced_button)
        main_layout.addLayout(url_layout)

        # Basic extraction
        options_group = QGroupBox("Select Elements to Extract (Basic)")
        options_layout = QVBoxLayout()

        self.checkboxes = {
            "Links": QCheckBox("Links"),
            "Text Content": QCheckBox("Text Content"),
            "Images": QCheckBox("Images"),
            "Titles": QCheckBox("Titles"),
            "Headings": QCheckBox("Headings"),
            "Tables": QCheckBox("Tables")
        }

        for cb in self.checkboxes.values():
            cb.setChecked(False)
            options_layout.addWidget(cb)

        options_group.setLayout(options_layout)
        main_layout.addWidget(options_group)

        # Fetch & Parse
        self.fetch_button = QPushButton("Fetch and Parse")
        self.fetch_button.clicked.connect(self.start_scraping)
        main_layout.addWidget(self.fetch_button)

        # Output + Analyze
        output_analysis_layout = QHBoxLayout()
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        self.output_area.setMinimumHeight(300)
        output_analysis_layout.addWidget(self.output_area)

        # Container for user prompt
        right_side_layout = QVBoxLayout()
        prompt_label = QLabel("DeepSeek Prompt for Parsed Data:")
        self.deepseek_prompt_input = QLineEdit()
        self.deepseek_prompt_input.setPlaceholderText("Enter your question or instructions here...")

        self.analyze_output_button = QPushButton("Analyze Output with DeepSeek")
        self.analyze_output_button.clicked.connect(self.analyze_parsed_data_deepseek)

        right_side_layout.addWidget(prompt_label)
        right_side_layout.addWidget(self.deepseek_prompt_input)
        right_side_layout.addWidget(self.analyze_output_button)
        right_side_layout.addStretch()

        output_analysis_layout.addLayout(right_side_layout)
        main_layout.addLayout(output_analysis_layout)

        # Advanced group (hidden)
        self.advanced_options_group = QGroupBox("Advanced Options")
        self.advanced_options_group.setVisible(False)
        adv_layout = QVBoxLayout()

        self.dynamic_content_cb = QCheckBox("Load Dynamic Content (Playwright + Stealth)")
        adv_layout.addWidget(self.dynamic_content_cb)

        explanation_label = QLabel(
            "Selecting 'Load Dynamic Content' uses a headless browser to handle JavaScript. "
            "If not checked, static requests are used."
        )
        explanation_label.setWordWrap(True)
        adv_layout.addWidget(explanation_label)

        # ========== Reintroduced Advanced Categories ==========
        # We'll make a scroll area for them.
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        adv_container = QWidget()
        adv_container_layout = QVBoxLayout(adv_container)

        # Contact Info
        contact_box = QGroupBox("Contact Info")
        contact_layout = QVBoxLayout()
        self.adv_contact_info = {
            "Email Addresses (mailto)": {
                "desc": "Links with mailto:",
                "xpath": "//a[contains(@href,'mailto:')]"
            },
            "Phone Numbers (tel:)": {
                "desc": "Links with tel:",
                "xpath": "//a[contains(@href,'tel:')]"
            },
            "Physical Address": {
                "desc": "<address> or .contact class",
                "xpath": "//address | //div[contains(@class,'contact') and contains(text(),'Address')]"
            },
        }
        self.adv_contact_checkboxes = {}
        for label, info in self.adv_contact_info.items():
            cb = QCheckBox(label)
            self.adv_contact_checkboxes[label] = cb
            desc_label = QLabel(info["desc"])
            desc_label.setWordWrap(True)

            contact_layout.addWidget(cb)
            contact_layout.addWidget(desc_label)

        contact_box.setLayout(contact_layout)
        adv_container_layout.addWidget(contact_box)

        # Social/E-commerce
        social_box = QGroupBox("Social / E-commerce")
        social_layout = QVBoxLayout()
        self.adv_social_info = {
            "E-commerce Product Price": {
                "desc": "Price from a span/div containing 'price'",
                "xpath": "//span[contains(@class,'price')] | //div[contains(@class,'price')]"
            },
            "Add to Cart Buttons": {
                "desc": "Buttons containing 'Add to Cart'",
                "xpath": "//button[contains(text(),'Add to Cart')]"
            },
            "Review Block": {
                "desc": "Any div with 'review' in class",
                "xpath": "//div[contains(@class, 'review')]"
            },
            "Social Media Links": {
                "desc": "Links referencing fb, twitter, etc.",
                "xpath": "//a[contains(@href,'facebook')] | //a[contains(@href,'twitter')] | //a[contains(@href,'instagram')]"
            },
            "Breadcrumb Links": {
                "desc": "Typical e-commerce breadcrumb nav",
                "xpath": "//nav[@aria-label='breadcrumb']//a | //div[contains(@class,'breadcrumb')]//a"
            },
        }
        self.adv_social_checkboxes = {}
        for label, info in self.adv_social_info.items():
            cb = QCheckBox(label)
            self.adv_social_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            social_layout.addWidget(cb)
            social_layout.addWidget(d_lbl)

        social_box.setLayout(social_layout)
        adv_container_layout.addWidget(social_box)

        # Metadata / SEO
        meta_box = QGroupBox("Metadata / SEO")
        meta_layout = QVBoxLayout()
        self.adv_meta_info = {
            "JSON-LD Structured Data": {
                "desc": "script type='application/ld+json'",
                "xpath": "//script[@type='application/ld+json']"
            },
            "Meta OG:Title": {
                "desc": "content from <meta property='og:title'>",
                "xpath": "//meta[@property='og:title']/@content"
            },
            "OpenGraph Image (OG:image)": {
                "desc": "content from <meta property='og:image'>",
                "xpath": "//meta[@property='og:image']/@content"
            },
            "Meta Description": {
                "desc": "content from <meta name='description'>",
                "xpath": "//meta[@name='description']/@content"
            },
            "Canonical Link": {
                "desc": "<link rel='canonical'> href",
                "xpath": "//link[@rel='canonical']/@href"
            },
            "Page Language (html lang)": {
                "desc": "lang attribute from <html>",
                "xpath": "//html/@lang"
            }
        }
        self.adv_meta_checkboxes = {}
        for label, info in self.adv_meta_info.items():
            cb = QCheckBox(label)
            self.adv_meta_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            meta_layout.addWidget(cb)
            meta_layout.addWidget(d_lbl)

        meta_box.setLayout(meta_layout)
        adv_container_layout.addWidget(meta_box)

        # Other
        other_box = QGroupBox("Other / Misc")
        other_layout = QVBoxLayout()
        self.adv_other_info = {
            "Cookie Consent Banner": {
                "desc": "class/id containing 'cookie-consent'",
                "xpath": "//*[contains(@class,'cookie-consent') or contains(@id,'cookie-consent')]"
            },
            "Important Disclaimers": {
                "desc": "'disclaimer' in class/id",
                "xpath": "//*[contains(@class,'disclaimer') or contains(@id,'disclaimer')]"
            },
            "Scripts with src": {
                "desc": "<script> tags with src",
                "xpath": "//script[@src]"
            },
            "Company Name in Footer": {
                "desc": "Search <footer> for text containing '©', 'Inc.', or 'LLC'",
                "xpath": "//footer//*[contains(text(),'©') or contains(text(),'Inc.') or contains(text(),'LLC')]"
            }
        }
        self.adv_other_checkboxes = {}
        for label, info in self.adv_other_info.items():
            cb = QCheckBox(label)
            self.adv_other_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            other_layout.addWidget(cb)
            other_layout.addWidget(d_lbl)

        other_box.setLayout(other_layout)
        adv_container_layout.addWidget(other_box)

        adv_container_layout.addStretch()
        scroll_area.setWidget(adv_container)
        adv_layout.addWidget(scroll_area)

        # ========== Automation Button ========== 
        self.automation_button = QPushButton("Automation")
        self.automation_button.clicked.connect(self.open_automation_ui)
        adv_layout.addWidget(self.automation_button)

        self.advanced_options_group.setLayout(adv_layout)
        main_layout.addWidget(self.advanced_options_group)

        central_widget.setLayout(main_layout)

    # Toggling advanced
    def toggle_advanced_options(self, checked):
        print("[INFO] Advanced toggled:", "ON" if checked else "OFF")
        self.advanced_options_group.setVisible(checked)

    # Opening the automation UI
    def open_automation_ui(self):
        if not SPIDER_MODULE_AVAILABLE:
            QMessageBox.warning(self, "Spider Module Missing", 
                                "spider_scheduling.py not found. Automation features unavailable.")
            return
        dialog = AutomationWindow(self)
        dialog.exec_()

    # ============== ROBOTS.TXT Handling ==============
    def fetch_robots_txt(self):
        """
        We'll call get_robots_txt from spider_scheduling to do a stealth fetch
        or fallback to requests, then feed to DeepSeek if found.
        """
        if not SPIDER_MODULE_AVAILABLE:
            QMessageBox.warning(self, "Spider Module Missing", 
                                "Could not import spider_scheduling. No robots.txt function available.")
            return

        url = self.robots_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "No URL", "Please enter a valid URL.")
            return

        try:
            print(f"[DEBUG] Fetching robots.txt for URL: {url}")
            content = get_robots_txt(url, use_stealth=True)
            if not content.strip():
                QMessageBox.information(self, "Robots.txt",
                                        "No valid robots.txt found or request blocked.")
                return

            # If we got something, analyze with DeepSeek
            print("[INFO] Analyzing robots.txt with DeepSeek...")
            prompt = (
                "Analyze the following robots.txt file. In a table, identify allowed vs disallowed scraping, "
                "and provide a summary at the end.\n\n" + content
            )
            print("[DEBUG] Sending prompt to DeepSeek.")
            analysis = ask_deepseek(prompt)

            # Show it
            dialog = QDialog(self)
            dialog.setWindowTitle("Robots.txt + DeepSeek Analysis")
            dialog.resize(800, 600)

            layout = QVBoxLayout()
            txt = QTextEdit()
            txt.setReadOnly(True)
            combined = (
                "===== Robots.txt Content =====\n"
                + content
                + "\n\n===== DeepSeek Analysis =====\n"
                + analysis
            )
            txt.setText(combined)
            layout.addWidget(txt)
            dialog.setLayout(layout)
            dialog.exec_()

        except Exception as e:
            msg = f"Failed to fetch or analyze robots.txt:\n{str(e)}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)

    # ============== START SCRAPING ==============
    def start_scraping(self):
        """
        Gathers user selections from both Basic and Advanced, spawns a Worker.
        """
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL.")
            return

        # Basic checks
        options = {key: cb.isChecked() for key, cb in self.checkboxes.items()}
        # Dynamic
        options["Load Dynamic Content"] = self.dynamic_content_cb.isChecked()

        # Gather advanced from each category
        advanced_dict = {}
        # Contact Info
        for label, cb in self.adv_contact_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_contact_info[label]["xpath"]
                advanced_dict[label] = xp

        # Social/E-commerce
        for label, cb in self.adv_social_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_social_info[label]["xpath"]
                advanced_dict[label] = xp

        # Metadata/SEO
        for label, cb in self.adv_meta_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_meta_info[label]["xpath"]
                advanced_dict[label] = xp

        # Other
        for label, cb in self.adv_other_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_other_info[label]["xpath"]
                advanced_dict[label] = xp

        options["Advanced Options"] = advanced_dict

        # Check if user selected anything
        basic_selected = any(options.get(k, False) for k in ["Links","Text Content","Images","Titles","Headings","Tables"])
        advanced_selected = len(advanced_dict) > 0

        if not basic_selected and not advanced_selected:
            QMessageBox.warning(self, "Input Error", "Please select at least one extraction option.")
            return

        print("[DEBUG] Starting scraping process.")
        self.fetch_button.setEnabled(False)
        self.output_area.clear()
        self.output_area.append("Fetching and parsing... Please wait.\n")

        self.thread = QThread()
        self.worker = Worker(url, options)
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.display_result)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.error.connect(self.display_error)
        self.worker.error.connect(self.thread.quit)
        self.worker.error.connect(self.worker.deleteLater)

        self.thread.start()

    def display_result(self, result):
        print("[INFO] Scraping finished. Displaying result...")
        self.output_area.clear()
        self.output_area.append(result)
        self.fetch_button.setEnabled(True)

    def display_error(self, error_message):
        QMessageBox.critical(self, "Error", error_message)
        self.output_area.clear()
        self.output_area.append(error_message)
        self.fetch_button.setEnabled(True)

    # ============== DEEPSEEK ANALYSIS FOR PARSED DATA ==============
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
            "Please provide a helpful answer based on that data."
        )
        print("[DEBUG] Final combined prompt length:", len(combined_prompt))

        # Directly send the combined prompt without chunking
        try:
            print("[DEBUG] Sending combined prompt to DeepSeek.")
            analysis = ask_deepseek(combined_prompt)
        except Exception as e:
            msg = f"Failed to query DeepSeek:\n{str(e)}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)
            return

        base_dir = r"C:\Users\Garrett\Desktop\txt files"
        if not os.path.exists(base_dir):
            os.makedirs(base_dir)
            print(f"[DEBUG] Created directory: {base_dir}")
        fname = os.path.join(base_dir, f"deepseek_analysis_{self.deepseek_file_counter}.txt")
        self.deepseek_file_counter += 1

        try:
            print(f"[DEBUG] Saving analysis to {fname}")
            with open(fname, "w", encoding="utf-8") as f:
                f.write(analysis)
            QMessageBox.information(self, "DeepSeek Analysis Saved", f"DeepSeek analysis saved to:\n{fname}")
        except Exception as e:
            msg = f"Could not save DeepSeek response:\n{e}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)


# ===============================================================
# MAIN WINDOW: includes big advanced extraction categories
# ===============================================================
class MainWindow(QMainWindow):
    """
    Main application window with big advanced extraction
    options + automation button + graceful robots.txt handling.
    """

    def __init__(self):
        super().__init__()
        print("[INFO] Initializing MainWindow...")
        self.setWindowTitle("Advanced Web Scraper with Full Advanced Extraction + Automation")
        self.setGeometry(100, 100, 1200, 800)
        self.deepseek_file_counter = 1
        self.setup_ui()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()

        # URL row
        url_layout = QHBoxLayout()
        url_label = QLabel("URL:")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Enter the URL to scrape")
        url_layout.addWidget(url_label)
        url_layout.addWidget(self.url_input)

        self.robots_button = QPushButton("Robots.txt")
        self.robots_button.clicked.connect(self.fetch_robots_txt)
        url_layout.addWidget(self.robots_button)

        self.advanced_button = QPushButton("Advanced")
        self.advanced_button.setCheckable(True)
        self.advanced_button.clicked.connect(self.toggle_advanced_options)
        url_layout.addWidget(self.advanced_button)
        main_layout.addLayout(url_layout)

        # Basic extraction
        options_group = QGroupBox("Select Elements to Extract (Basic)")
        options_layout = QVBoxLayout()

        self.checkboxes = {
            "Links": QCheckBox("Links"),
            "Text Content": QCheckBox("Text Content"),
            "Images": QCheckBox("Images"),
            "Titles": QCheckBox("Titles"),
            "Headings": QCheckBox("Headings"),
            "Tables": QCheckBox("Tables")
        }

        for cb in self.checkboxes.values():
            cb.setChecked(False)
            options_layout.addWidget(cb)

        options_group.setLayout(options_layout)
        main_layout.addWidget(options_group)

        # Fetch & Parse
        self.fetch_button = QPushButton("Fetch and Parse")
        self.fetch_button.clicked.connect(self.start_scraping)
        main_layout.addWidget(self.fetch_button)

        # Output + Analyze
        output_analysis_layout = QHBoxLayout()
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        self.output_area.setMinimumHeight(300)
        output_analysis_layout.addWidget(self.output_area)

        # Container for user prompt
        right_side_layout = QVBoxLayout()
        prompt_label = QLabel("DeepSeek Prompt for Parsed Data:")
        self.deepseek_prompt_input = QLineEdit()
        self.deepseek_prompt_input.setPlaceholderText("Enter your question or instructions here...")

        self.analyze_output_button = QPushButton("Analyze Output with DeepSeek")
        self.analyze_output_button.clicked.connect(self.analyze_parsed_data_deepseek)

        right_side_layout.addWidget(prompt_label)
        right_side_layout.addWidget(self.deepseek_prompt_input)
        right_side_layout.addWidget(self.analyze_output_button)
        right_side_layout.addStretch()

        output_analysis_layout.addLayout(right_side_layout)
        main_layout.addLayout(output_analysis_layout)

        # Advanced group (hidden)
        self.advanced_options_group = QGroupBox("Advanced Options")
        self.advanced_options_group.setVisible(False)
        adv_layout = QVBoxLayout()

        self.dynamic_content_cb = QCheckBox("Load Dynamic Content (Playwright + Stealth)")
        adv_layout.addWidget(self.dynamic_content_cb)

        explanation_label = QLabel(
            "Selecting 'Load Dynamic Content' uses a headless browser to handle JavaScript. "
            "If not checked, static requests are used."
        )
        explanation_label.setWordWrap(True)
        adv_layout.addWidget(explanation_label)

        # ========== Reintroduced Advanced Categories ==========
        # We'll make a scroll area for them.
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        adv_container = QWidget()
        adv_container_layout = QVBoxLayout(adv_container)

        # Contact Info
        contact_box = QGroupBox("Contact Info")
        contact_layout = QVBoxLayout()
        self.adv_contact_info = {
            "Email Addresses (mailto)": {
                "desc": "Links with mailto:",
                "xpath": "//a[contains(@href,'mailto:')]"
            },
            "Phone Numbers (tel:)": {
                "desc": "Links with tel:",
                "xpath": "//a[contains(@href,'tel:')]"
            },
            "Physical Address": {
                "desc": "<address> or .contact class",
                "xpath": "//address | //div[contains(@class,'contact') and contains(text(),'Address')]"
            },
        }
        self.adv_contact_checkboxes = {}
        for label, info in self.adv_contact_info.items():
            cb = QCheckBox(label)
            self.adv_contact_checkboxes[label] = cb
            desc_label = QLabel(info["desc"])
            desc_label.setWordWrap(True)

            contact_layout.addWidget(cb)
            contact_layout.addWidget(desc_label)

        contact_box.setLayout(contact_layout)
        adv_container_layout.addWidget(contact_box)

        # Social/E-commerce
        social_box = QGroupBox("Social / E-commerce")
        social_layout = QVBoxLayout()
        self.adv_social_info = {
            "E-commerce Product Price": {
                "desc": "Price from a span/div containing 'price'",
                "xpath": "//span[contains(@class,'price')] | //div[contains(@class,'price')]"
            },
            "Add to Cart Buttons": {
                "desc": "Buttons containing 'Add to Cart'",
                "xpath": "//button[contains(text(),'Add to Cart')]"
            },
            "Review Block": {
                "desc": "Any div with 'review' in class",
                "xpath": "//div[contains(@class, 'review')]"
            },
            "Social Media Links": {
                "desc": "Links referencing fb, twitter, etc.",
                "xpath": "//a[contains(@href,'facebook')] | //a[contains(@href,'twitter')] | //a[contains(@href,'instagram')]"
            },
            "Breadcrumb Links": {
                "desc": "Typical e-commerce breadcrumb nav",
                "xpath": "//nav[@aria-label='breadcrumb']//a | //div[contains(@class,'breadcrumb')]//a"
            },
        }
        self.adv_social_checkboxes = {}
        for label, info in self.adv_social_info.items():
            cb = QCheckBox(label)
            self.adv_social_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            social_layout.addWidget(cb)
            social_layout.addWidget(d_lbl)

        social_box.setLayout(social_layout)
        adv_container_layout.addWidget(social_box)

        # Metadata / SEO
        meta_box = QGroupBox("Metadata / SEO")
        meta_layout = QVBoxLayout()
        self.adv_meta_info = {
            "JSON-LD Structured Data": {
                "desc": "script type='application/ld+json'",
                "xpath": "//script[@type='application/ld+json']"
            },
            "Meta OG:Title": {
                "desc": "content from <meta property='og:title'>",
                "xpath": "//meta[@property='og:title']/@content"
            },
            "OpenGraph Image (OG:image)": {
                "desc": "content from <meta property='og:image'>",
                "xpath": "//meta[@property='og:image']/@content"
            },
            "Meta Description": {
                "desc": "content from <meta name='description'>",
                "xpath": "//meta[@name='description']/@content"
            },
            "Canonical Link": {
                "desc": "<link rel='canonical'> href",
                "xpath": "//link[@rel='canonical']/@href"
            },
            "Page Language (html lang)": {
                "desc": "lang attribute from <html>",
                "xpath": "//html/@lang"
            }
        }
        self.adv_meta_checkboxes = {}
        for label, info in self.adv_meta_info.items():
            cb = QCheckBox(label)
            self.adv_meta_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            meta_layout.addWidget(cb)
            meta_layout.addWidget(d_lbl)

        meta_box.setLayout(meta_layout)
        adv_container_layout.addWidget(meta_box)

        # Other
        other_box = QGroupBox("Other / Misc")
        other_layout = QVBoxLayout()
        self.adv_other_info = {
            "Cookie Consent Banner": {
                "desc": "class/id containing 'cookie-consent'",
                "xpath": "//*[contains(@class,'cookie-consent') or contains(@id,'cookie-consent')]"
            },
            "Important Disclaimers": {
                "desc": "'disclaimer' in class/id",
                "xpath": "//*[contains(@class,'disclaimer') or contains(@id,'disclaimer')]"
            },
            "Scripts with src": {
                "desc": "<script> tags with src",
                "xpath": "//script[@src]"
            },
            "Company Name in Footer": {
                "desc": "Search <footer> for text containing '©', 'Inc.', or 'LLC'",
                "xpath": "//footer//*[contains(text(),'©') or contains(text(),'Inc.') or contains(text(),'LLC')]"
            }
        }
        self.adv_other_checkboxes = {}
        for label, info in self.adv_other_info.items():
            cb = QCheckBox(label)
            self.adv_other_checkboxes[label] = cb
            d_lbl = QLabel(info["desc"])
            d_lbl.setWordWrap(True)

            other_layout.addWidget(cb)
            other_layout.addWidget(d_lbl)

        other_box.setLayout(other_layout)
        adv_container_layout.addWidget(other_box)

        adv_container_layout.addStretch()
        scroll_area.setWidget(adv_container)
        adv_layout.addWidget(scroll_area)

        # ========== Automation Button ========== 
        self.automation_button = QPushButton("Automation")
        self.automation_button.clicked.connect(self.open_automation_ui)
        adv_layout.addWidget(self.automation_button)

        self.advanced_options_group.setLayout(adv_layout)
        main_layout.addWidget(self.advanced_options_group)

        central_widget.setLayout(main_layout)

    # Toggling advanced
    def toggle_advanced_options(self, checked):
        print("[INFO] Advanced toggled:", "ON" if checked else "OFF")
        self.advanced_options_group.setVisible(checked)

    # Opening the automation UI
    def open_automation_ui(self):
        if not SPIDER_MODULE_AVAILABLE:
            QMessageBox.warning(self, "Spider Module Missing", 
                                "spider_scheduling.py not found. Automation features unavailable.")
            return
        dialog = AutomationWindow(self)
        dialog.exec_()

    # ============== ROBOTS.TXT Handling ==============
    def fetch_robots_txt(self):
        """
        We'll call get_robots_txt from spider_scheduling to do a stealth fetch
        or fallback to requests, then feed to DeepSeek if found.
        """
        if not SPIDER_MODULE_AVAILABLE:
            QMessageBox.warning(self, "Spider Module Missing", 
                                "Could not import spider_scheduling. No robots.txt function available.")
            return

        url = self.robots_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "No URL", "Please enter a valid URL.")
            return

        try:
            print(f"[DEBUG] Fetching robots.txt for URL: {url}")
            content = get_robots_txt(url, use_stealth=True)
            if not content.strip():
                QMessageBox.information(self, "Robots.txt",
                                        "No valid robots.txt found or request blocked.")
                return

            # If we got something, analyze with DeepSeek
            print("[INFO] Analyzing robots.txt with DeepSeek...")
            prompt = (
                "Analyze the following robots.txt file. In a table, identify allowed vs disallowed scraping, "
                "and provide a summary at the end.\n\n" + content
            )
            print("[DEBUG] Sending prompt to DeepSeek.")
            analysis = ask_deepseek(prompt)

            # Show it
            dialog = QDialog(self)
            dialog.setWindowTitle("Robots.txt + DeepSeek Analysis")
            dialog.resize(800, 600)

            layout = QVBoxLayout()
            txt = QTextEdit()
            txt.setReadOnly(True)
            combined = (
                "===== Robots.txt Content =====\n"
                + content
                + "\n\n===== DeepSeek Analysis =====\n"
                + analysis
            )
            txt.setText(combined)
            layout.addWidget(txt)
            dialog.setLayout(layout)
            dialog.exec_()

        except Exception as e:
            msg = f"Failed to fetch or analyze robots.txt:\n{str(e)}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)

    # ============== START SCRAPING ==============
    def start_scraping(self):
        """
        Gathers user selections from both Basic and Advanced, spawns a Worker.
        """
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL.")
            return

        # Basic checks
        options = {key: cb.isChecked() for key, cb in self.checkboxes.items()}
        # Dynamic
        options["Load Dynamic Content"] = self.dynamic_content_cb.isChecked()

        # Gather advanced from each category
        advanced_dict = {}
        # Contact Info
        for label, cb in self.adv_contact_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_contact_info[label]["xpath"]
                advanced_dict[label] = xp

        # Social/E-commerce
        for label, cb in self.adv_social_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_social_info[label]["xpath"]
                advanced_dict[label] = xp

        # Metadata/SEO
        for label, cb in self.adv_meta_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_meta_info[label]["xpath"]
                advanced_dict[label] = xp

        # Other
        for label, cb in self.adv_other_checkboxes.items():
            if cb.isChecked():
                xp = self.adv_other_info[label]["xpath"]
                advanced_dict[label] = xp

        options["Advanced Options"] = advanced_dict

        # Check if user selected anything
        basic_selected = any(options.get(k, False) for k in ["Links","Text Content","Images","Titles","Headings","Tables"])
        advanced_selected = len(advanced_dict) > 0

        if not basic_selected and not advanced_selected:
            QMessageBox.warning(self, "Input Error", "Please select at least one extraction option.")
            return

        print("[DEBUG] Starting scraping process.")
        self.fetch_button.setEnabled(False)
        self.output_area.clear()
        self.output_area.append("Fetching and parsing... Please wait.\n")

        self.thread = QThread()
        self.worker = Worker(url, options)
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.display_result)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.error.connect(self.display_error)
        self.worker.error.connect(self.thread.quit)
        self.worker.error.connect(self.worker.deleteLater)

        self.thread.start()

    def display_result(self, result):
        print("[INFO] Scraping finished. Displaying result...")
        self.output_area.clear()
        self.output_area.append(result)
        self.fetch_button.setEnabled(True)

    def display_error(self, error_message):
        QMessageBox.critical(self, "Error", error_message)
        self.output_area.clear()
        self.output_area.append(error_message)
        self.fetch_button.setEnabled(True)

    # ============== DEEPSEEK ANALYSIS FOR PARSED DATA ==============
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
            "Please provide a helpful answer based on that data."
        )
        print("[DEBUG] Final combined prompt length:", len(combined_prompt))

        # Directly send the combined prompt without chunking
        try:
            print("[DEBUG] Sending combined prompt to DeepSeek.")
            analysis = ask_deepseek(combined_prompt)
        except Exception as e:
            msg = f"Failed to query DeepSeek:\n{str(e)}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)
            return

        base_dir = r"C:\Users\Garrett\Desktop\txt files"
        if not os.path.exists(base_dir):
            os.makedirs(base_dir)
            print(f"[DEBUG] Created directory: {base_dir}")
        fname = os.path.join(base_dir, f"deepseek_analysis_{self.deepseek_file_counter}.txt")
        self.deepseek_file_counter += 1

        try:
            print(f"[DEBUG] Saving analysis to {fname}")
            with open(fname, "w", encoding="utf-8") as f:
                f.write(analysis)
            QMessageBox.information(self, "DeepSeek Analysis Saved", f"DeepSeek analysis saved to:\n{fname}")
        except Exception as e:
            msg = f"Could not save DeepSeek response:\n{e}"
            print("[ERROR]", msg)
            QMessageBox.critical(self, "Error", msg)


# ===============================================================
# MAIN
# ===============================================================
def main():
    print("[INFO] Starting Application...")
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()

    if not PLAYWRIGHT_AVAILABLE:
        msg = (
            "Playwright and/or playwright-stealth not installed.\n"
            "Please install them if you want dynamic content or stealth-based robots.txt.\n\n"
            "  pip install playwright\n  playwright install\n  pip install playwright-stealth"
        )
        QMessageBox.warning(window, "Playwright Not Installed", msg)
        print("[WARN]", msg)

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()