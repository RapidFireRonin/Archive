import os
import re
import json
import asyncio
import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel,
    QLineEdit, QPushButton, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, BrowserConfig, CacheMode
from crawl4ai.extraction_strategy import LLMExtractionStrategy
from typing import Dict, Any, List
import pandas as pd

def clean_html(html: str) -> str:
    """Preprocess HTML to remove unnecessary whitespace and fluff."""
    html = re.sub(r'<!--.*?-->', '', html, flags=re.DOTALL)
    html = re.sub(r'<(script|style).*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'\s+', ' ', html)
    html = re.sub(r'<(\w+)\s*>[.\s]*</\1>', '', html)
    html = re.sub(r'\s+(style|class|id|data-\w+)="[^"]*"', '', html)
    return html.strip()

def extract_links_from_list(items: List[str]) -> List[Dict[str, str]]:
    """
    Extract individual links from a list of strings.
    """
    expanded_rows = []
    
    for item in items:
        # Extract links using regex
        links = re.findall(r'<(https?://[^>]+)>', item)
        description = re.sub(r'<https?://[^>]+>', '', item).strip()
        
        for link in links:
            expanded_rows.append({
                'link': link,
                'description': description
            })
    
    return expanded_rows

def expand_complex_data(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Expand complex nested data into rows suitable for Excel export.
    """
    expanded_rows = []
    
    def process_value(value, prefix=''):
        if isinstance(value, dict):
            # Recursively process nested dictionaries
            row = {}
            for sub_key, sub_value in value.items():
                # Special handling for lists
                if isinstance(sub_value, list):
                    # Check if the list seems to contain links
                    if sub_value and isinstance(sub_value[0], str) and '<http' in str(sub_value[0]):
                        link_rows = extract_links_from_list(sub_value)
                        for link_row in link_rows:
                            expanded_row = row.copy()
                            expanded_row.update({
                                f"{prefix}{sub_key}_link": link_row['link'],
                                f"{prefix}{sub_key}_description": link_row['description']
                            })
                            expanded_rows.append(expanded_row)
                    else:
                        # Regular list processing
                        row[f"{prefix}{sub_key}"] = '; '.join(map(str, sub_value))
                else:
                    row[f"{prefix}{sub_key}"] = sub_value
            
            if not expanded_rows:
                expanded_rows.append(row)
        elif isinstance(value, list):
            # Process lists, creating a row for each item
            for idx, item in enumerate(value):
                if isinstance(item, dict):
                    row = {}
                    for sub_key, sub_value in item.items():
                        row[f"{prefix}{sub_key}_{idx}"] = sub_value
                    expanded_rows.append(row)
                else:
                    expanded_rows.append({f"{prefix}item_{idx}": item})
        else:
            # For simple values, create a single row
            expanded_rows.append({f"{prefix}value": value})

    # Start processing the input data
    process_value(data)
    
    return expanded_rows if expanded_rows else [{}]

async def extract_data(
    url: str,
    provider: str,
    api_token: str,
    instruction: str,
    output_excel: str,
    output_text: str,
    extra_headers: Dict[str, str] = None
):
    print(f"\n--- Extracting Data from {url} using {provider} ---")

    browser_config = BrowserConfig(headless=True)

    extra_args = {"temperature": 0, "top_p": 0.9, "max_tokens": 2000}
    if extra_headers:
        extra_args["extra_headers"] = extra_headers

    crawler_config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        word_count_threshold=1,
        page_timeout=80000,
        extraction_strategy=LLMExtractionStrategy(
            provider=provider,
            api_token=api_token,
            instruction=instruction,
            extra_args=extra_args,
        ),
    )

    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(url=url, config=crawler_config)

        # Clean HTML
        if result.html:
            cleaned_html = clean_html(result.html)
            with open(output_text, 'w', encoding='utf-8') as f:
                f.write(cleaned_html)
        else:
            print("No raw HTML content extracted.")

        # Process and save the extracted structured data
        if result.extracted_content:
            # Parse JSON 
            raw_extracted_data = json.loads(result.extracted_content)
            
            # Handle different data structures
            if isinstance(raw_extracted_data, dict):
                # Single dictionary
                expanded_data = expand_complex_data(raw_extracted_data)
            elif isinstance(raw_extracted_data, list):
                # List of dictionaries
                expanded_data = []
                for item in raw_extracted_data:
                    expanded_data.extend(expand_complex_data(item))
            else:
                print("Unexpected data format.")
                return

            # Create DataFrame and save to Excel
            df = pd.DataFrame(expanded_data)
            df.to_excel(output_excel, index=False)
            print("Extraction successful.")
        else:
            print("No content extracted.")

# PyQt GUI Application
class ScraperApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Web Scraper")
        self.setGeometry(100, 100, 400, 300)

        # Set up the main layout
        layout = QVBoxLayout()

        # URL input
        self.url_label = QLabel("Target URL:")
        self.url_input = QLineEdit()
        layout.addWidget(self.url_label)
        layout.addWidget(self.url_input)

        # Instruction input
        self.instruction_label = QLabel("Extraction Instruction:")
        self.instruction_input = QLineEdit()
        layout.addWidget(self.instruction_label)
        layout.addWidget(self.instruction_input)

        # Output Excel file input
        self.output_excel_label = QLabel("Output Excel File Name:")
        self.output_excel_input = QLineEdit()
        layout.addWidget(self.output_excel_label)
        layout.addWidget(self.output_excel_input)

        # Output Text file input
        self.output_text_label = QLabel("Output Text File Name:")
        self.output_text_input = QLineEdit()
        layout.addWidget(self.output_text_label)
        layout.addWidget(self.output_text_input)

        # Start button
        self.start_button = QPushButton("Start Scraping")
        self.start_button.clicked.connect(self.start_scraping)
        layout.addWidget(self.start_button)

        # Set the central widget
        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def start_scraping(self):
        # Retrieve user inputs
        url = self.url_input.text()
        instruction = self.instruction_input.text()
        output_excel = self.output_excel_input.text()
        output_text = self.output_text_input.text()

        # Validate inputs
        if not all([url, instruction, output_excel, output_text]):
            QMessageBox.warning(self, "Input Error", "Please fill in all fields.")
            return

        # Ensure the URL has the correct prefix
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url

        # Set the provider and API token based on environment variables
        provider = "deepseek/deepseek-chat"
        api_token = os.getenv("DEEPSEEK_API_KEY")

        if not api_token:
            QMessageBox.warning(self, "Configuration Error", "DEEPSEEK_API_KEY environment variable is not set.")
            return

        # Append file extensions if not provided
        if not output_excel.endswith('.xlsx'):
            output_excel += '.xlsx'
        if not output_text.endswith('.txt'):
            output_text += '.txt'

        # Run the scraping task asynchronously
        asyncio.run(extract_data(
            url=url,
            provider=provider,
            api_token=api_token,
            instruction=instruction,
            output_excel=output_excel,
            output_text=output_text
        ))

# Main entry point
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ScraperApp()
    window.show()
    sys.exit(app.exec())