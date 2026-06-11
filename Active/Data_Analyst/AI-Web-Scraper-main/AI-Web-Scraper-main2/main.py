#!/usr/bin/env python3
"""
Advanced Web Scraper with GUI, Export Options, and DeepSeek Integration.

Features:
1. Fetch and parse single-page or multiple pages (BFS/DFS).
2. Extract various elements using XPath.
3. Export results to Excel, SQL Server, and MySQL.
4. Manual and auto-export options.
5. Pre-select export locations and configurations.
6. Analyze robots.txt and scraped data with DeepSeek.
7. Graceful data validation and auto-adjustment for exports.
"""

import sys
import os
import json
import random
import traceback
import pandas as pd
import requests
from lxml import html
from urllib.parse import urljoin, urlparse
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QCheckBox, QTextEdit, QGroupBox,
    QMessageBox, QDialog, QFormLayout, QFileDialog, QInputDialog, QScrollArea, QComboBox
)
from PyQt5.QtCore import Qt

# Attempt to import Playwright and Stealth
try:
    from playwright.sync_api import sync_playwright
    from playwright_stealth import stealth_sync
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("[WARN] Playwright or playwright-stealth not installed; dynamic content not available.")

# Attempt to import database connectors
try:
    import pyodbc
    PYODBC_AVAILABLE = True
except ImportError:
    PYODBC_AVAILABLE = False
    print("[WARN] pyodbc not installed; SQL Server export unavailable.")

try:
    import pymysql
    PYMYSQ_AVAILABLE = True
except ImportError:
    PYMYSQ_AVAILABLE = False
    print("[WARN] pymysql not installed; MySQL export unavailable.")

# Attempt to import openpyxl for Excel export
try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False
    print("[WARN] openpyxl not installed; Excel export unavailable.")

# Import DeepSeek API
try:
    from DEEPSEEK_API import ask_deepseek
except ImportError as e:
    print("[ERROR] Could not import ask_deepseek from DEEPSEEK_API.py:", e)
    sys.exit(1)

from sqlalchemy import create_engine

# Configuration file path
CONFIG_FILE = 'config.json'

def load_config():
    """Load configuration from a JSON file."""
    if not os.path.exists(CONFIG_FILE):
        return {}
    with open(CONFIG_FILE, 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def save_config(config):
    """Save configuration to a JSON file."""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

class ConfigDialog(QDialog):
    """Dialog to configure database connections."""
    def __init__(self, parent=None, db_type=None):
        super().__init__(parent)
        self.db_type = db_type
        self.setWindowTitle(f"{db_type} Configuration")
        self.layout = QFormLayout(self)

        self.host_input = QLineEdit(self)
        self.port_input = QLineEdit(self)
        self.user_input = QLineEdit(self)
        self.password_input = QLineEdit(self)
        self.password_input.setEchoMode(QLineEdit.Password)
        self.database_input = QLineEdit(self)

        self.layout.addRow("Host:", self.host_input)
        self.layout.addRow("Port:", self.port_input)
        self.layout.addRow("Username:", self.user_input)
        self.layout.addRow("Password:", self.password_input)
        self.layout.addRow("Database/Table Name:", self.database_input)

        self.button_box = QHBoxLayout()
        self.save_button = QPushButton("Save")
        self.cancel_button = QPushButton("Cancel")
        self.button_box.addWidget(self.save_button)
        self.button_box.addWidget(self.cancel_button)
        self.layout.addRow(self.button_box)

        self.save_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

    def get_data(self):
        """Retrieve data from input fields."""
        return {
            'host': self.host_input.text(),
            'port': self.port_input.text(),
            'user': self.user_input.text(),
            'password': self.password_input.text(),
            'database': self.database_input.text()
        }

    def set_data(self, data):
        """Set data to input fields."""
        self.host_input.setText(data.get('host', ''))
        self.port_input.setText(data.get('port', ''))
        self.user_input.setText(data.get('user', ''))
        self.password_input.setText(data.get('password', ''))
        self.database_input.setText(data.get('database', ''))

def fetch_with_requests(url: str, user_agent: str, timeout=15) -> str:
    """Fetch page using requests."""
    headers = {
        "User-Agent": user_agent,
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Referer": url
    }
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        return resp.text
    except requests.exceptions.RequestException as e:
        raise Exception(f"Requests error: {e}")

def fetch_with_playwright(url: str, user_agent: str, timeout=60000, retries=3, backoff_factor=2) -> str:
    """Fetch page using Playwright with stealth and retry mechanism."""
    if not PLAYWRIGHT_AVAILABLE:
        raise Exception("Playwright not available.")
    attempt = 0
    while attempt < retries:
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent=user_agent,
                    extra_http_headers={
                        "Accept-Language": "en-US,en;q=0.9",
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                        "Referer": url
                    }
                )
                page = context.new_page()
                stealth_sync(page)
                page.goto(url, timeout=timeout, wait_until="networkidle")
                content = page.content()
                browser.close()
                return content
        except Exception as e:
            attempt += 1
            print(f"[WARN] Playwright fetch attempt {attempt} failed: {e}")
            if attempt < retries:
                sleep_time = backoff_factor ** attempt
                print(f"[INFO] Retrying in {sleep_time} seconds...")
                import time
                time.sleep(sleep_time)
            else:
                raise Exception(f"Playwright failed after {retries} attempts: {e}")

def fetch_page_html(url: str, use_dynamic: bool=False) -> str:
    """Fetch page HTML using either requests or Playwright."""
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        " AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.85 Safari/537.36",
        "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:88.0)"
        " Gecko/20100101 Firefox/88.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
        " AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0.3 Safari/605.1.15",
    ]
    ua = random.choice(USER_AGENTS)
    if use_dynamic:
        return fetch_with_playwright(url, ua)
    else:
        return fetch_with_requests(url, ua)

def get_robots_txt(url: str, use_dynamic: bool=False) -> str:
    """Fetch robots.txt from the given URL."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    try:
        return fetch_page_html(robots_url, use_dynamic)
    except Exception as e:
        return f"Error fetching robots.txt: {e}"

def export_results_to_excel(results: list, filename: str):
    """Export scraped results to Excel."""
    if not OPENPYXL_AVAILABLE:
        raise Exception("openpyxl is not installed.")
    try:
        df = pd.DataFrame(results)
        df.to_excel(filename, index=False)
    except Exception as e:
        raise Exception(f"Excel export failed: {e}")

def export_results_to_sqlserver(results: list, connection_info: dict, table_name="ScrapeResults"):
    """Export scraped results to SQL Server."""
    if not PYODBC_AVAILABLE:
        raise Exception("pyodbc is not installed.")
    try:
        conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};" \
                   f"SERVER={connection_info['host']},{connection_info['port']};" \
                   f"DATABASE={connection_info['database']};" \
                   f"UID={connection_info['user']};PWD={connection_info['password']}"
        with pyodbc.connect(conn_str) as conn:
            cursor = conn.cursor()
            # Create table if not exists
            create_table_sql = f"""
            IF OBJECT_ID('{table_name}', 'U') IS NULL
            BEGIN
                CREATE TABLE {table_name} (
                    Id INT IDENTITY(1,1) PRIMARY KEY,
                    SourceURL NVARCHAR(2048),
                    Text NVARCHAR(MAX),
                    ExtractedURL NVARCHAR(2048)
                )
            END
            """
            cursor.execute(create_table_sql)
            conn.commit()
            # Insert data
            insert_sql = f"INSERT INTO {table_name} (SourceURL, Text, ExtractedURL) VALUES (?, ?, ?)"
            data = []
            for item in results:
                source_url = item.get("Source URL", "")
                text = item.get("Text", "")
                url = item.get("URL", "")
                data.append((source_url, text, url))
            cursor.executemany(insert_sql, data)
            conn.commit()
    except Exception as e:
        raise Exception(f"SQL Server export failed: {e}")

def export_results_to_mysql(results: list, connection_info: dict, table_name="ScrapeResults"):
    """Export scraped results to MySQL."""
    if not PYMYSQ_AVAILABLE:
        raise Exception("pymysql is not installed.")
    try:
        conn_str = f"mysql+pymysql://{connection_info['user']}:{connection_info['password']}@" \
                   f"{connection_info['host']}:{connection_info['port']}/{connection_info['database']}"
        engine = create_engine(conn_str)
        df = pd.DataFrame(results)
        df.to_sql(table_name, engine, if_exists='append', index=False)
    except Exception as e:
        raise Exception(f"MySQL export failed: {e}")

class AutomationWindow(QDialog):
    """Window for BFS/DFS-based automation."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Automation & Scheduling (BFS/DFS)")
        self.setGeometry(200, 200, 800, 600)
        self.spider_results = []
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        # Spider Configuration
        spider_grp = QGroupBox("Spider Configuration")
        spider_layout = QFormLayout()

        self.spider_url_input = QLineEdit("https://example.com")
        self.spider_depth_input = QLineEdit("1")  # Depth as string for simplicity
        self.spider_dynamic_cb = QCheckBox("Load Dynamic Content (Playwright)")

        spider_layout.addRow("Start URL:", self.spider_url_input)
        spider_layout.addRow("Max Depth:", self.spider_depth_input)
        spider_layout.addRow(self.spider_dynamic_cb)

        spider_grp.setLayout(spider_layout)
        layout.addWidget(spider_grp)

        # Spider Control Buttons
        btn_layout = QHBoxLayout()
        self.run_spider_btn = QPushButton("Run Spider")
        self.run_spider_btn.clicked.connect(self.run_spider)
        btn_layout.addWidget(self.run_spider_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # Export Buttons
        export_grp = QGroupBox("Export Results")
        export_layout = QHBoxLayout()
        self.export_excel_btn = QPushButton("Export to Excel")
        self.export_sql_btn = QPushButton("Export to SQL Server")
        self.export_mysql_btn = QPushButton("Export to MySQL")
        export_layout.addWidget(self.export_excel_btn)
        export_layout.addWidget(self.export_sql_btn)
        export_layout.addWidget(self.export_mysql_btn)
        export_grp.setLayout(export_layout)
        layout.addWidget(export_grp)

        # Results Display
        self.results_display = QTextEdit()
        self.results_display.setReadOnly(True)
        layout.addWidget(self.results_display)

        self.setLayout(layout)

        # Connect Export Buttons
        self.export_excel_btn.clicked.connect(self.export_to_excel)
        self.export_sql_btn.clicked.connect(self.export_to_sqlserver)
        self.export_mysql_btn.clicked.connect(self.export_to_mysql)

    def run_spider(self):
        """Run the spider with given configurations."""
        url = self.spider_url_input.text().strip()
        depth = self.spider_depth_input.text().strip()
        use_dynamic = self.spider_dynamic_cb.isChecked()

        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid Start URL.")
            return
        try:
            depth = int(depth)
            if depth < 1:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Max Depth must be a positive integer.")
            return

        try:
            self.results_display.clear()
            self.results_display.append(f"Fetching and parsing {url} with depth {depth}...\n")
            spider_results = spider_scrape(url, depth=depth, use_dynamic=use_dynamic)
            self.spider_results = self.flatten_spider_results(spider_results)
            self.results_display.append("Spider Results:\n")
            self.results_display.append(json.dumps(spider_results, indent=2))
            QMessageBox.information(self, "Spider Run", "Spider has finished running.")
        except Exception as e:
            QMessageBox.critical(self, "Spider Error", str(e))

    def flatten_spider_results(self, spider_results: dict) -> list:
        """
        Flatten spider results into a list of dictionaries suitable for export.
        Each dictionary represents a single data point.
        """
        flattened = []
        for source_url, items in spider_results.items():
            if not items:
                flattened.append({"Source URL": source_url, "Text": "", "URL": ""})
            else:
                if isinstance(items, str):
                    # Single string item
                    flattened.append({"Source URL": source_url, "Text": items, "URL": ""})
                elif isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict):
                            text = item.get("Text", "")
                            url = item.get("URL", "")
                            flattened.append({"Source URL": source_url, "Text": text, "URL": url})
                        else:
                            # If item is not a dict, treat it as a URL without text
                            flattened.append({"Source URL": source_url, "Text": "", "URL": item})
                else:
                    # Unexpected format
                    flattened.append({"Source URL": source_url, "Text": str(items), "URL": ""})
        return flattened

    def export_to_excel(self):
        """Export spider results to Excel."""
        if not self.spider_results:
            QMessageBox.warning(self, "No Data", "No spider results to export.")
            return
        try:
            # Ask for file location
            path, _ = QFileDialog.getSaveFileName(self, "Export to Excel", "", "Excel Files (*.xlsx)")
            if path:
                export_results_to_excel(self.spider_results, path)
                QMessageBox.information(self, "Export Success", f"Data exported to Excel at {path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def export_to_sqlserver(self):
        """Export spider results to SQL Server."""
        if not self.spider_results:
            QMessageBox.warning(self, "No Data", "No spider results to export.")
            return
        config = load_config()
        if 'sql_server' not in config:
            QMessageBox.warning(self, "Config Missing", "SQL Server is not configured.")
            return
        try:
            table_name = config.get('sql_server_default_table', "ScrapeResults")
            export_results_to_sqlserver(self.spider_results, config['sql_server'], table_name)
            QMessageBox.information(self, "Export Success", "Data synced with SQL Server successfully.")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def export_to_mysql(self):
        """Export spider results to MySQL."""
        if not self.spider_results:
            QMessageBox.warning(self, "No Data", "No spider results to export.")
            return
        config = load_config()
        if 'mysql' not in config:
            QMessageBox.warning(self, "Config Missing", "MySQL is not configured.")
            return
        try:
            table_name = config.get('mysql_default_table', "ScrapeResults")
            export_results_to_mysql(self.spider_results, config['mysql'], table_name)
            QMessageBox.information(self, "Export Success", "Data synced with MySQL successfully.")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

class MainWindow(QMainWindow):
    """Main application window."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Advanced Web Scraper")
        self.setGeometry(100, 100, 1600, 1000)
        self.config = load_config()
        self.parsed_data = {}
        self.deepseek_data = []  # To store DeepSeek processed data as a list of dicts
        self.deepseek_file_counter = 1
        self.setup_ui()

    def setup_ui(self):
        """Set up the main UI components."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # URL Input and Controls
        url_layout = QHBoxLayout()
        lbl_url = QLabel("URL:")
        self.url_input = QLineEdit("https://www.homesuitestays.com/")
        self.url_input.setMinimumWidth(800)
        self.check_robots_btn = QPushButton("Check Robots.txt")
        self.check_robots_btn.clicked.connect(self.check_robots_txt)
        self.raw_data_cb = QCheckBox("RAW DATA (dump entire HTML)")
        url_layout.addWidget(lbl_url)
        url_layout.addWidget(self.url_input)
        url_layout.addWidget(self.check_robots_btn)
        url_layout.addStretch()
        url_layout.addWidget(self.raw_data_cb)
        main_layout.addLayout(url_layout)

        # Extraction Options
        extraction_grp = QGroupBox("Extraction Options")
        extraction_layout = QVBoxLayout()

        # Basic Extraction
        basic_grp = QGroupBox("Basic Elements")
        basic_layout = QHBoxLayout()
        self.extract_links_cb = QCheckBox("Links")
        self.extract_text_cb = QCheckBox("Text Content")
        self.extract_images_cb = QCheckBox("Images")
        self.extract_titles_cb = QCheckBox("Titles")
        self.extract_headings_cb = QCheckBox("Headings")
        self.extract_tables_cb = QCheckBox("Tables")
        basic_layout.addWidget(self.extract_links_cb)
        basic_layout.addWidget(self.extract_text_cb)
        basic_layout.addWidget(self.extract_images_cb)
        basic_layout.addWidget(self.extract_titles_cb)
        basic_layout.addWidget(self.extract_headings_cb)
        basic_layout.addWidget(self.extract_tables_cb)
        basic_grp.setLayout(basic_layout)
        extraction_layout.addWidget(basic_grp)

        # Advanced Extraction (Scroll Area)
        advanced_grp = QGroupBox("Advanced Elements")
        advanced_layout = QVBoxLayout()

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        advanced_container = QWidget()
        advanced_container_layout = QVBoxLayout(advanced_container)

        # Define advanced XPaths here
        self.advanced_xpaths = {
            "Email Addresses": "//a[contains(translate(@href,'MAILTO','mailto'),'mailto:')]",
            "Phone Numbers": "//a[contains(translate(@href,'TEL','tel'),'tel:')]",
            "Names (generic)": "//span[contains(@class,'name')] | //div[contains(@class,'name')]",
            "Social Media Handles": "//a[contains(@href,'twitter.com') or contains(@href,'facebook.com') or contains(@href,'instagram.com') or contains(@href,'linkedin.com')]",
            "Company Name Blocks": "//div[contains(@class,'company-name') or contains(@id,'company-name')]",
            "Office Addresses": "//address | //div[contains(@class,'office-loc')]",
            "Registered Agents": "//span[contains(text(),'Registered Agent')]/following-sibling::*",
            "License / Permit Mentions": "//*[contains(text(),'License') or contains(text(),'Permit')]",
            "Footer Disclaimers": "//*[@id='footer']//*[contains(text(),'Disclaimer') or contains(text(),'Terms')]",
            "Privacy Policy Link": "//a[contains(translate(@href,'PRIVACY','privacy'),'privacy')]",
            "Cookie Consent Banners": "//*[contains(@class,'cookie-consent') or contains(@id,'cookie-consent')]",
            "Copyright Notice": "//footer//*[contains(text(),'©') or contains(text(),'Inc.') or contains(text(),'LLC')]",
            "Product Price Elements": "//span[contains(@class,'price')] | //div[contains(@class,'price')]",
            "Add to Cart Buttons": "//button[contains(translate(.,'ADD TO CART','add to cart'),'add to cart')]",
            "Breadcrumb Navigation": "//nav[@aria-label='breadcrumb'] | //div[contains(@class,'breadcrumb')]",
            "Product Reviews": "//div[contains(@class,'review') or contains(@id,'review')]",
            "In-Stock Indicators": "//*[contains(text(),'In Stock') or contains(text(),'Available')]",
            "JSON-LD Scripts": "//script[@type='application/ld+json']",
            "Meta Description": "//meta[@name='description']/@content",
            "OpenGraph Title": "//meta[@property='og:title']/@content",
            "OpenGraph Image": "//meta[@property='og:image']/@content",
            "Canonical Link": "//link[@rel='canonical']/@href",
            "HTML lang attribute": "//html/@lang",
            "All <script> tags": "//script",
            "All <iframe> tags": "//iframe",
            "All Comments": "//comment()",
            "H1 + Next Paragraph": "//h1/following-sibling::p[1]",
            "Images without alt": "//img[not(@alt) or @alt='']",
            # Advanced Table Extraction
            "All <table> Elements": "//table",
            "Table Headers (th)": "//table//th",
            "Table Rows (tr)": "//table//tr",
            "Table Cells (td)": "//table//td",
            "Tables with class 'data-table'": "//table[contains(@class,'data-table')]",
            "Table Captions": "//table//caption",
            "Table Footers (tfoot)": "//table//tfoot",
            "Table Body (tbody)": "//table//tbody",
            "Tables with ID 'leaderboard-table'": "//table[@id='leaderboard-table']",
            "Tables with specific data attributes": "//table[@data-type='leaderboard']",
        }

        self.advanced_checkboxes = {}
        for label in self.advanced_xpaths:
            cb = QCheckBox(label)
            self.advanced_checkboxes[label] = cb
            advanced_container_layout.addWidget(cb)

        advanced_container_layout.addStretch()
        scroll_area.setWidget(advanced_container)
        advanced_layout.addWidget(scroll_area)
        advanced_grp.setLayout(advanced_layout)
        extraction_layout.addWidget(advanced_grp)

        extraction_grp.setLayout(extraction_layout)
        main_layout.addWidget(extraction_grp)

        # Dynamic content checkbox
        self.dynamic_cb = QCheckBox("Load Dynamic Content (Playwright)")
        main_layout.addWidget(self.dynamic_cb)

        # Output Format Selection
        fmt_layout = QHBoxLayout()
        fmt_label = QLabel("Output Format:")
        self.format_combo = QComboBox()
        self.format_combo.addItems(["JSON", "Plain Text", "Comma-Separated"])
        fmt_layout.addWidget(fmt_label)
        fmt_layout.addWidget(self.format_combo)
        fmt_layout.addStretch()
        main_layout.addLayout(fmt_layout)

        # Export Options
        export_grp = QGroupBox("Export Options")
        export_layout = QVBoxLayout()

        # Auto Export Checkboxes
        auto_export_layout = QHBoxLayout()
        self.auto_export_excel_cb = QCheckBox("Auto Export to Excel")
        self.auto_export_sql_cb = QCheckBox("Auto Sync with SQL Server")
        self.auto_export_mysql_cb = QCheckBox("Auto Sync with MySQL")
        auto_export_layout.addWidget(self.auto_export_excel_cb)
        auto_export_layout.addWidget(self.auto_export_sql_cb)
        auto_export_layout.addWidget(self.auto_export_mysql_cb)
        auto_export_layout.addStretch()
        export_layout.addLayout(auto_export_layout)

        # Manual Export Buttons
        manual_export_layout = QHBoxLayout()
        self.manual_export_excel_btn = QPushButton("Manual Export to Excel")
        self.manual_export_sql_btn = QPushButton("Manual Sync with SQL Server")
        self.manual_export_mysql_btn = QPushButton("Manual Sync with MySQL")
        manual_export_layout.addWidget(self.manual_export_excel_btn)
        manual_export_layout.addWidget(self.manual_export_sql_btn)
        manual_export_layout.addWidget(self.manual_export_mysql_btn)
        manual_export_layout.addStretch()
        export_layout.addLayout(manual_export_layout)

        # Pre-set Export Paths
        preset_export_layout = QHBoxLayout()
        self.set_excel_path_btn = QPushButton("Set Excel Export Path")
        self.set_sql_table_btn = QPushButton("Set SQL Server Table Name")
        self.set_mysql_table_btn = QPushButton("Set MySQL Table Name")
        preset_export_layout.addWidget(self.set_excel_path_btn)
        preset_export_layout.addWidget(self.set_sql_table_btn)
        preset_export_layout.addWidget(self.set_mysql_table_btn)
        preset_export_layout.addStretch()
        export_layout.addLayout(preset_export_layout)

        export_grp.setLayout(export_layout)
        main_layout.addWidget(export_grp)

        # Configure Buttons for SQL Server and MySQL
        config_grp = QGroupBox("Database Configuration")
        config_layout = QHBoxLayout()
        self.configure_sql_btn = QPushButton("Configure SQL Server")
        self.configure_mysql_btn = QPushButton("Configure MySQL")
        config_layout.addWidget(self.configure_sql_btn)
        config_layout.addWidget(self.configure_mysql_btn)
        config_layout.addStretch()
        config_grp.setLayout(config_layout)
        main_layout.addWidget(config_grp)

        # Fetch Button
        fetch_btn_layout = QHBoxLayout()
        self.fetch_button = QPushButton("Fetch & Parse")
        self.fetch_button.clicked.connect(self.fetch_and_parse)
        fetch_btn_layout.addWidget(self.fetch_button)
        fetch_btn_layout.addStretch()
        main_layout.addLayout(fetch_btn_layout)

        # Output Area
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        self.output_area.setMinimumHeight(300)
        main_layout.addWidget(self.output_area)

        # DeepSeek Analysis
        deepseek_layout = QHBoxLayout()
        self.deepseek_input = QLineEdit()
        self.deepseek_input.setPlaceholderText("Enter prompt for DeepSeek analysis...")
        self.deepseek_btn = QPushButton("Analyze with DeepSeek")
        self.deepseek_btn.clicked.connect(self.analyze_with_deepseek)
        deepseek_layout.addWidget(self.deepseek_input)
        deepseek_layout.addWidget(self.deepseek_btn)
        main_layout.addLayout(deepseek_layout)

        # Automation Button
        automation_layout = QHBoxLayout()
        self.open_automation_btn = QPushButton("Open Automation (BFS/DFS)")
        self.open_automation_btn.clicked.connect(self.open_automation_window)
        automation_layout.addWidget(self.open_automation_btn)
        automation_layout.addStretch()
        main_layout.addLayout(automation_layout)

        # Connect Configure Buttons
        self.configure_sql_btn.clicked.connect(self.configure_sql_server)
        self.configure_mysql_btn.clicked.connect(self.configure_mysql)

        # Connect Set Export Path Buttons
        self.set_excel_path_btn.clicked.connect(self.set_excel_export_path)
        self.set_sql_table_btn.clicked.connect(self.set_sql_export_table)
        self.set_mysql_table_btn.clicked.connect(self.set_mysql_export_table)

        # Connect Manual Export Buttons
        self.manual_export_excel_btn.clicked.connect(self.manual_export_excel)
        self.manual_export_sql_btn.clicked.connect(self.manual_export_sql)
        self.manual_export_mysql_btn.clicked.connect(self.manual_export_mysql)

    def configure_sql_server(self):
        """Open configuration dialog for SQL Server."""
        dialog = ConfigDialog(self, db_type="SQL Server")
        if 'sql_server' in self.config:
            dialog.set_data(self.config['sql_server'])
        if dialog.exec_() == QDialog.Accepted:
            self.config['sql_server'] = dialog.get_data()
            save_config(self.config)
            QMessageBox.information(self, "Success", "SQL Server configuration saved.")

    def configure_mysql(self):
        """Open configuration dialog for MySQL."""
        dialog = ConfigDialog(self, db_type="MySQL")
        if 'mysql' in self.config:
            dialog.set_data(self.config['mysql'])
        if dialog.exec_() == QDialog.Accepted:
            self.config['mysql'] = dialog.get_data()
            save_config(self.config)
            QMessageBox.information(self, "Success", "MySQL configuration saved.")

    def set_excel_export_path(self):
        """Set default Excel export path."""
        path, _ = QFileDialog.getSaveFileName(self, "Select Excel Export Location", "", "Excel Files (*.xlsx)")
        if path:
            self.config['excel_export_path'] = path
            save_config(self.config)
            QMessageBox.information(self, "Success", f"Excel export path set to:\n{path}")

    def set_sql_export_table(self):
        """Set default SQL Server table name."""
        table_name, ok = QInputDialog.getText(self, "Set SQL Server Table Name", "Enter default table name:")
        if ok and table_name:
            self.config['sql_server_default_table'] = table_name
            save_config(self.config)
            QMessageBox.information(self, "Success", f"SQL Server table name set to:\n{table_name}")

    def set_mysql_export_table(self):
        """Set default MySQL table name."""
        table_name, ok = QInputDialog.getText(self, "Set MySQL Table Name", "Enter default table name:")
        if ok and table_name:
            self.config['mysql_default_table'] = table_name
            save_config(self.config)
            QMessageBox.information(self, "Success", f"MySQL table name set to:\n{table_name}")

    def fetch_and_parse(self):
        """Fetch the URL and parse based on selected options."""
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL.")
            return

        use_dynamic = self.dynamic_cb.isChecked()
        self.output_area.clear()
        self.output_area.append(f"Fetching URL: {url}\nDynamic Content: {use_dynamic}\n")

        try:
            page_html = fetch_page_html(url, use_dynamic=use_dynamic)
            self.output_area.append("Page fetched successfully. Parsing...\n")
            parsed_data = self.parse_html(url, page_html)
            self.parsed_data = parsed_data  # Store for manual exports
            formatted_output = self.format_output(parsed_data)
            self.output_area.append(formatted_output)
            self.output_area.append("\nParsing completed.\n")

            # Handle Auto Export
            self.handle_auto_export(parsed_data)

        except Exception as e:
            tb = traceback.format_exc()
            self.output_area.append(f"Error: {e}\n{tb}")
            QMessageBox.critical(self, "Fetch & Parse Error", f"An error occurred:\n{e}")

    def parse_html(self, url: str, html_str: str) -> dict:
        """Parse HTML content based on selected extraction options."""
        dom = html.fromstring(html_str)
        result_dict = {}

        # RAW DATA
        if self.raw_data_cb.isChecked():
            result_dict["RAW_DATA"] = html_str

        # Basic Extraction
        if self.extract_links_cb.isChecked():
            links = dom.xpath('//a[@href]')
            link_data = []
            for link in links:
                href = link.get('href')
                text = link.text_content().strip()
                link_data.append({"Text": text, "URL": urljoin(url, href)})
            result_dict["Links"] = link_data

        if self.extract_text_cb.isChecked():
            paras = dom.xpath('//p')
            text_content = [p.text_content().strip() for p in paras if p.text_content().strip()]
            result_dict["Text Content"] = text_content

        if self.extract_images_cb.isChecked():
            imgs = dom.xpath('//img[@src]')
            images = []
            for img in imgs:
                src = img.get('src')
                alt = img.get('alt', '')
                full_src = urljoin(url, src)
                images.append({"Alt": alt, "Src": full_src})
            result_dict["Images"] = images

        if self.extract_titles_cb.isChecked():
            titles = dom.xpath('//title/text()')
            titles_cleaned = [t.strip() for t in titles if t.strip()]
            result_dict["Titles"] = titles_cleaned

        if self.extract_headings_cb.isChecked():
            headings = {}
            for lvl in range(1, 7):
                found = dom.xpath(f'//h{lvl}/text()')
                found_cleaned = [h.strip() for h in found if h.strip()]
                if found_cleaned:
                    headings[f"H{lvl}"] = found_cleaned
            result_dict["Headings"] = headings

        if self.extract_tables_cb.isChecked():
            tables = dom.xpath('//table')
            table_list = []
            for table in tables:
                raw_html = html.tostring(table, pretty_print=True).decode()
                try:
                    dfs = pd.read_html(raw_html)
                    for df in dfs:
                        table_list.append(df.to_dict(orient='records'))
                except Exception as e:
                    table_list.append({"raw_table_html": raw_html})
            result_dict["Tables"] = table_list

        # Advanced Extraction
        advanced_extractions = {}
        for label, xpath in self.advanced_xpaths.items():
            cb = self.advanced_checkboxes.get(label)
            if cb and cb.isChecked():
                found = dom.xpath(xpath)
                extracted = self.convert_to_strings(found)
                advanced_extractions[label] = extracted
        if advanced_extractions:
            result_dict["Advanced Elements"] = advanced_extractions

        return result_dict

    def convert_to_strings(self, elements):
        """Convert list of elements to list of strings."""
        strings = []
        for el in elements:
            if isinstance(el, html.HtmlElement):
                strings.append(el.text_content().strip())
            else:
                strings.append(str(el).strip())
        return strings

    def format_output(self, data: dict) -> str:
        """Format the parsed data based on selected output format."""
        fmt = self.format_combo.currentText()
        if fmt == "JSON":
            return json.dumps(data, indent=2, ensure_ascii=False)
        elif fmt == "Plain Text":
            return self.dict_to_plain_text(data)
        elif fmt == "Comma-Separated":
            return self.dict_to_csv(data)
        else:
            return "Unsupported format selected."

    def dict_to_plain_text(self, data, indent=0) -> str:
        """Convert dictionary to plain text with indentation."""
        lines = []
        for key, value in data.items():
            lines.append("  " * indent + f"{key}:")
            if isinstance(value, dict):
                lines.append(self.dict_to_plain_text(value, indent + 1))
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        lines.append("  " * (indent + 1) + "- ")
                        lines.append(self.dict_to_plain_text(item, indent + 2))
                    else:
                        lines.append("  " * (indent + 1) + f"- {item}")
            else:
                lines.append("  " * (indent + 1) + str(value))
        return "\n".join(lines)

    def dict_to_csv(self, data: dict) -> str:
        """Convert dictionary to comma-separated values."""
        flat_list = []
        self.flatten_dict(data, flat_list)
        return ",".join(flat_list)

    def flatten_dict(self, data, flat_list):
        """Recursively flatten dictionary for CSV."""
        if isinstance(data, dict):
            for key, value in data.items():
                flat_list.append(str(key))
                self.flatten_dict(value, flat_list)
        elif isinstance(data, list):
            for item in data:
                self.flatten_dict(item, flat_list)
        else:
            flat_list.append(str(data))

    def handle_auto_export(self, data: dict):
        """Handle auto-export based on selected checkboxes."""
        if not data:
            return

        # Convert data to a flat list suitable for exporting
        flat_data = self.convert_to_exportable_list(data)

        # Auto Export to Excel
        if self.auto_export_excel_cb.isChecked():
            try:
                if 'excel_export_path' in self.config:
                    path = self.config['excel_export_path']
                    # Check if directory exists
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                else:
                    path, _ = QFileDialog.getSaveFileName(self, "Select Excel Export Location", "", "Excel Files (*.xlsx)")
                    if not path:
                        raise Exception("No path selected for Excel export.")
                    self.config['excel_export_path'] = path
                    save_config(self.config)
                export_results_to_excel(flat_data, path)
                self.output_area.append(f"\nAuto Exported to Excel at {path}")
            except Exception as e:
                self.output_area.append(f"\nAuto Export to Excel failed: {e}")

        # Auto Sync with SQL Server
        if self.auto_export_sql_cb.isChecked():
            if 'sql_server' in self.config:
                try:
                    table_name = self.config.get('sql_server_default_table', "ScrapeResults")
                    export_results_to_sqlserver(flat_data, self.config['sql_server'], table_name)
                    self.output_area.append("\nAuto Synced with SQL Server.")
                except Exception as e:
                    self.output_area.append(f"\nAuto Sync with SQL Server failed: {e}")
            else:
                self.output_area.append("\nSQL Server configuration missing. Auto Sync skipped.")

        # Auto Sync with MySQL
        if self.auto_export_mysql_cb.isChecked():
            if 'mysql' in self.config:
                try:
                    table_name = self.config.get('mysql_default_table', "ScrapeResults")
                    export_results_to_mysql(flat_data, self.config['mysql'], table_name)
                    self.output_area.append("\nAuto Synced with MySQL.")
                except Exception as e:
                    self.output_area.append(f"\nAuto Sync with MySQL failed: {e}")
            else:
                self.output_area.append("\nMySQL configuration missing. Auto Sync skipped.")

    def convert_to_exportable_list(self, data: dict) -> list:
        """
        Convert parsed data into a flat list of dictionaries suitable for exporting.
        Each dictionary represents a single row in the export.
        """
        exportable = []

        # Handle RAW_DATA if present
        if "RAW_DATA" in data:
            exportable.append({"Category": "RAW_DATA", "Content": data["RAW_DATA"], "URL": ""})

        # Handle Links
        if "Links" in data:
            for link in data["Links"]:
                exportable.append({
                    "Category": "Link",
                    "Text": link.get("Text", ""),
                    "URL": link.get("URL", "")
                })

        # Handle Text Content
        if "Text Content" in data:
            for text in data["Text Content"]:
                exportable.append({
                    "Category": "Text Content",
                    "Text": text,
                    "URL": ""
                })

        # Handle Images
        if "Images" in data:
            for img in data["Images"]:
                exportable.append({
                    "Category": "Image",
                    "Text": img.get("Alt", ""),
                    "URL": img.get("Src", "")
                })

        # Handle Titles
        if "Titles" in data:
            for title in data["Titles"]:
                exportable.append({
                    "Category": "Title",
                    "Text": title,
                    "URL": ""
                })

        # Handle Headings
        if "Headings" in data:
            for heading_level, headings in data["Headings"].items():
                for heading in headings:
                    exportable.append({
                        "Category": f"{heading_level}",
                        "Text": heading,
                        "URL": ""
                    })

        # Handle Tables
        if "Tables" in data:
            for table in data["Tables"]:
                if isinstance(table, list):
                    for row in table:
                        # Convert each row dict to a string representation
                        row_str = ", ".join([f"{k}: {v}" for k, v in row.items()])
                        exportable.append({
                            "Category": "Table Row",
                            "Text": row_str,
                            "URL": ""
                        })
                elif isinstance(table, dict):
                    # If table data is a dict (e.g., raw HTML)
                    raw_html = table.get("raw_table_html", "")
                    exportable.append({
                        "Category": "Raw Table HTML",
                        "Text": raw_html,
                        "URL": ""
                    })

        # Handle Advanced Elements
        if "Advanced Elements" in data:
            for category, items in data["Advanced Elements"].items():
                for item in items:
                    exportable.append({
                        "Category": category,
                        "Text": item,
                        "URL": ""
                    })

        return exportable

    def manual_export_excel(self):
        """Manually export processed DeepSeek data to Excel."""
        if not self.deepseek_data:
            QMessageBox.warning(self, "No Data", "No DeepSeek analysis data available to export.")
            return
        try:
            if 'excel_export_path' in self.config:
                path = self.config['excel_export_path']
                if os.path.exists(path):
                    reply = QMessageBox.question(
                        self, 'Overwrite Confirmation',
                        f"The file {path} already exists. Do you want to overwrite it?",
                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No
                    )
                    if reply == QMessageBox.No:
                        path, _ = QFileDialog.getSaveFileName(self, "Select Excel Export Location", "", "Excel Files (*.xlsx)")
                        if not path:
                            return
                        self.config['excel_export_path'] = path
                        save_config(self.config)
            else:
                path, _ = QFileDialog.getSaveFileName(self, "Export to Excel", "", "Excel Files (*.xlsx)")
                if not path:
                    return
                self.config['excel_export_path'] = path
                save_config(self.config)

            # Validate and adjust data before exporting
            validated_data = self.validate_and_adjust_data(self.deepseek_data)
            export_results_to_excel(validated_data, path)
            self.output_area.append(f"\nManually Exported DeepSeek Data to Excel at {path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def manual_export_sql(self):
        """Manually sync processed DeepSeek data with SQL Server."""
        if not self.deepseek_data:
            QMessageBox.warning(self, "No Data", "No DeepSeek analysis data available to export.")
            return
        if 'sql_server' not in self.config:
            QMessageBox.warning(self, "Config Missing", "SQL Server is not configured.")
            return
        try:
            table_name = self.config.get('sql_server_default_table', "ScrapeResults")
            # Validate and adjust data before exporting
            validated_data = self.validate_and_adjust_data(self.deepseek_data)
            export_results_to_sqlserver(validated_data, self.config['sql_server'], table_name)
            self.output_area.append("\nManually Synced DeepSeek Data with SQL Server.")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def manual_export_mysql(self):
        """Manually sync processed DeepSeek data with MySQL."""
        if not self.deepseek_data:
            QMessageBox.warning(self, "No Data", "No DeepSeek analysis data available to export.")
            return
        if 'mysql' not in self.config:
            QMessageBox.warning(self, "Config Missing", "MySQL is not configured.")
            return
        try:
            table_name = self.config.get('mysql_default_table', "ScrapeResults")
            # Validate and adjust data before exporting
            validated_data = self.validate_and_adjust_data(self.deepseek_data)
            export_results_to_mysql(validated_data, self.config['mysql'], table_name)
            self.output_area.append("\nManually Synced DeepSeek Data with MySQL.")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))

    def validate_and_adjust_data(self, data: list) -> list:
        """
        Validate and adjust DeepSeek data to ensure it's in the correct format for export.
        - Ensure each item is a dictionary with appropriate keys.
        """
        validated = []
        for item in data:
            if not isinstance(item, dict):
                validated.append({"Category": "Unknown", "Text": str(item), "URL": ""})
                continue
            # Ensure required keys are present
            category = item.get("Category", "General")
            text = item.get("Text", "")
            url = item.get("URL", "")
            validated.append({
                "Category": category,
                "Text": text,
                "URL": url
            })
        return validated

    def check_robots_txt(self):
        """Fetch and analyze robots.txt."""
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a valid URL.")
            return
        try:
            robots_txt = get_robots_txt(url, use_dynamic=self.dynamic_cb.isChecked())
            if not robots_txt:
                self.output_area.append("No robots.txt found or could not fetch.")
                return
            self.output_area.append("==== robots.txt ====\n" + robots_txt)
            # Analyze with DeepSeek
            prompt = (
                "Analyze the following robots.txt file. Provide allowed vs disallowed scraping, "
                "and a summary at the end.\n\n" + robots_txt
            )
            analysis = ask_deepseek(prompt)
            self.output_area.append("\n==== DeepSeek Analysis ====\n" + analysis)
            # Store analysis for potential export
            self.deepseek_data = self.process_deepseek_response(analysis)
        except Exception as e:
            tb = traceback.format_exc()
            self.output_area.append(f"Error fetching robots.txt: {e}\n{tb}")
            QMessageBox.critical(self, "Robots.txt Error", f"An error occurred:\n{e}")

    def analyze_with_deepseek(self):
        """Analyze parsed data with DeepSeek."""
        if not self.parsed_data:
            QMessageBox.warning(self, "No Data", "No parsed data available for analysis.")
            return
        prompt = self.deepseek_input.text().strip()
        if not prompt:
            QMessageBox.warning(self, "Input Error", "Please enter a prompt for DeepSeek analysis.")
            return
        combined_prompt = f"Extracted data:\n{json.dumps(self.parsed_data, indent=2)}\n\nUser prompt:\n{prompt}"
        try:
            analysis = ask_deepseek(combined_prompt)
            self.output_area.append("\n==== DeepSeek Analysis ====\n" + analysis)
            # Process and store DeepSeek data
            self.deepseek_data = self.process_deepseek_response(analysis)
            # Save analysis to file
            base_dir = r"C:\Users\Garrett\Desktop\txt files"
            os.makedirs(base_dir, exist_ok=True)
            filename = os.path.join(base_dir, f"deepseek_analysis_{self.deepseek_file_counter}.txt")
            with open(filename, "w", encoding="utf-8") as f:
                f.write(analysis)
            self.deepseek_file_counter += 1
            QMessageBox.information(self, "DeepSeek Analysis", f"Analysis saved to {filename}")
        except Exception as e:
            tb = traceback.format_exc()
            self.output_area.append(f"DeepSeek analysis failed: {e}\n{tb}")
            QMessageBox.critical(self, "DeepSeek Error", f"An error occurred:\n{e}")

    def process_deepseek_response(self, response: str) -> list:
        """
        Process DeepSeek response.
        - Attempt to parse as JSON.
        - If parsing fails, attempt to extract structured data from plain text.
        - Returns a list of dictionaries suitable for export.
        """
        processed = []
        try:
            parsed = json.loads(response)
            if isinstance(parsed, list):
                # Assuming each item is a dict
                for item in parsed:
                    if isinstance(item, dict):
                        processed.append(item)
                    else:
                        processed.append({"Category": "Processed Data", "Text": str(item), "URL": ""})
            elif isinstance(parsed, dict):
                # Convert dict to list of dicts
                for key, value in parsed.items():
                    if isinstance(value, list):
                        for val in value:
                            if isinstance(val, dict):
                                processed.append(val)
                            else:
                                processed.append({"Category": key, "Text": str(val), "URL": ""})
                    else:
                        processed.append({"Category": key, "Text": str(value), "URL": ""})
            else:
                # Other types
                processed.append({"Category": "Processed Data", "Text": str(parsed), "URL": ""})
        except json.JSONDecodeError:
            # If not JSON, attempt to parse structured plain text
            # This is highly dependent on DeepSeek's response format
            # For the purpose of this example, treat the entire response as a single text entry
            processed.append({"Category": "Processed Data", "Text": response, "URL": ""})
        return processed

    def open_automation_window(self):
        """Open the automation window for BFS/DFS."""
        automation_window = AutomationWindow(self)
        automation_window.exec_()

def spider_scrape(start_url: str, depth: int=1, use_dynamic: bool=False) -> dict:
    """
    Perform BFS-based web scraping up to a specified depth.
    Returns a dictionary mapping URLs to lists of extracted links.
    """
    visited = set()
    queue = [(start_url, 0)]
    results = {}

    while queue:
        current_url, current_depth = queue.pop(0)
        if current_url in visited or current_depth > depth:
            continue
        visited.add(current_url)
        try:
            page_html = fetch_page_html(current_url, use_dynamic=use_dynamic)
            dom = html.fromstring(page_html)
            links = dom.xpath('//a[@href]')
            extracted_links = []
            for link in links:
                href = link.get('href')
                full_url = urljoin(current_url, href)
                parsed_full = urlparse(full_url)
                parsed_start = urlparse(start_url)
                if parsed_full.netloc == parsed_start.netloc:
                    extracted_links.append(full_url)
                    if full_url not in visited:
                        queue.append((full_url, current_depth + 1))
            results[current_url] = extracted_links
        except Exception as e:
            results[current_url] = f"Error: {e}"
    return results

def main():
    """Main function to run the application."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()

    if not PLAYWRIGHT_AVAILABLE:
        QMessageBox.information(
            window,
            "Playwright Not Installed",
            "Playwright or playwright-stealth is not installed. Dynamic content loading is unavailable."
        )

    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
