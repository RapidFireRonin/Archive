import sys
import asyncio
import os
from base64 import b64decode
from urllib.parse import urljoin
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTextEdit, QScrollArea, QMessageBox, QSplitter, QFileDialog
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
import pandas as pd
import pyodbc


class CrawlApp(QWidget):
    def __init__(self):
        super().__init__()
        self.scraped_content = ""  # Store raw scraped content
        self.thumbnail_size = 400  # Larger thumbnails
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle('Crawl4AI Web Crawler')
        self.setGeometry(100, 100, 1200, 800)

        # Main splitter
        main_splitter = QSplitter(Qt.Horizontal)

        # Left side layout for scraped content
        left_layout = QVBoxLayout()
        self.url_label = QLabel('Enter URL:')
        left_layout.addWidget(self.url_label)

        self.url_input = QLineEdit()
        left_layout.addWidget(self.url_input)

        self.crawl_button = QPushButton('Crawl')
        self.crawl_button.clicked.connect(self.start_crawl)
        left_layout.addWidget(self.crawl_button)

        self.export_excel_button = QPushButton('Export to Excel')
        self.export_excel_button.clicked.connect(self.export_to_excel)
        self.export_excel_button.setEnabled(False)
        left_layout.addWidget(self.export_excel_button)

        self.export_sql_button = QPushButton('Export to SQL Server')
        self.export_sql_button.clicked.connect(self.export_to_sql)
        self.export_sql_button.setEnabled(False)
        left_layout.addWidget(self.export_sql_button)

        self.result_view = QTextEdit()
        self.result_view.setReadOnly(True)
        left_layout.addWidget(self.result_view)

        left_widget = QWidget()
        left_widget.setLayout(left_layout)
        main_splitter.addWidget(left_widget)

        # Right side layout for thumbnails
        right_layout = QVBoxLayout()
        self.thumbnail_scroll_area = QScrollArea()
        self.thumbnail_scroll_area.setWidgetResizable(True)
        self.thumbnail_container = QWidget()
        self.thumbnail_layout = QVBoxLayout()
        self.thumbnail_container.setLayout(self.thumbnail_layout)
        self.thumbnail_scroll_area.setWidget(self.thumbnail_container)

        right_layout.addWidget(self.thumbnail_scroll_area)
        right_widget = QWidget()
        right_widget.setLayout(right_layout)
        main_splitter.addWidget(right_widget)

        main_splitter.setSizes([800, 400])  # Resizable sections

        # Main layout
        main_layout = QVBoxLayout()
        main_layout.addWidget(main_splitter)
        self.setLayout(main_layout)

    def start_crawl(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, 'Input Error', 'Please enter a valid URL.')
            return

        if not url.startswith(('http://', 'https://', 'file://', 'raw:')):
            url = 'http://' + url

        asyncio.run(self.perform_crawl(url))

    async def perform_crawl(self, url):
        try:
            browser_config = BrowserConfig(headless=True)
            run_config = CrawlerRunConfig(
                pdf=True,
                screenshot=True
            )

            async with AsyncWebCrawler(config=browser_config) as crawler:
                result = await crawler.arun(url=url, config=run_config)

                if result.success:
                    self.scraped_content = result.markdown or "No content extracted"
                    self.result_view.setPlainText(self.scraped_content)
                    self.save_screenshot(result.screenshot)
                    self.export_excel_button.setEnabled(True)
                    self.export_sql_button.setEnabled(True)
                else:
                    QMessageBox.warning(self, 'Crawl Error', 'Failed to crawl the website.')
        except Exception as e:
            QMessageBox.critical(self, 'Error', str(e))

    def save_screenshot(self, screenshot_data):
        if screenshot_data:
            screenshot_path = os.path.join(os.getcwd(), "screenshot.png")
            with open(screenshot_path, "wb") as f:
                f.write(b64decode(screenshot_data))
            self.add_thumbnail(screenshot_path)

    def add_thumbnail(self, image_path):
        pixmap = QPixmap(image_path).scaled(self.thumbnail_size, self.thumbnail_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        thumbnail_label = QLabel()
        thumbnail_label.setPixmap(pixmap)
        thumbnail_label.setFixedSize(self.thumbnail_size, self.thumbnail_size)
        self.thumbnail_layout.addWidget(thumbnail_label)

    def export_to_excel(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Save to Excel", "", "Excel Files (*.xlsx)")
        if file_path:
            pd.DataFrame({"Content": [self.scraped_content]}).to_excel(file_path, index=False)
            QMessageBox.information(self, 'Export Successful', f'Data exported to {file_path}')

    def export_to_sql(self):
        conn_str = "DRIVER={SQL Server};SERVER=your_server_name;DATABASE=your_database_name;UID=your_username;PWD=your_password"
        table_name = "CrawledData"
        try:
            conn = pyodbc.connect(conn_str)
            with conn.cursor() as cursor:
                cursor.execute(f"INSERT INTO {table_name} (Content) VALUES (?)", self.scraped_content)
                conn.commit()
            QMessageBox.information(self, 'Export Successful', 'Data exported to SQL Server.')
        except Exception as e:
            QMessageBox.critical(self, 'Export Failed', str(e))


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = CrawlApp()
    ex.show()
    sys.exit(app.exec_())
