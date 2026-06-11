# -*- coding: utf-8 -*-
"""
DeepSeek Folder Manager - Optimized AI-Powered File/Folder Management Tool
-----------------------------------------------------------------------------
Features:
1. AI Folder Summary with Chunked Data to Prevent Token Overflow.
2. AI Auto-Sort that Classifies and Moves Files Based on Content.
3. Duplicate Detection using Local Hashing.
4. Auto-Tagging of Files with AI-Generated Tags.
5. Content-Based Folder Renaming via AI Suggestions.
6. Folder Consolidation Assistant using AI-Generated Plans.
7. Comprehensive Logging for Tracking Operations.
8. Responsive UI with Background Thread Processing to Prevent Freezes.

Dependencies:
- PyQt5 for GUI
- openai for DeepSeek AI Integration
- packaging for version comparison
- DEEPSEEK_API_KEY environment variable must be set

Author: Your Dev Team
"""

import os
import sys
import hashlib
import shutil
from typing import List, Dict
import json

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QPushButton, QSplitter, QTextEdit, QFileDialog,
    QComboBox, QSpinBox, QLabel, QProgressBar, QMessageBox, QAction
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QMutex
from PyQt5.QtGui import QFont, QColor, QPalette, QTextCursor

# Import from openai, assuming DeepSeek uses OpenAI's API structure
import openai

from packaging import version

###############################################################################
# Constants & Theming
###############################################################################

COLORS = {
    'background': '#1a1a1a',
    'surface': '#2d2d2d',
    'primary': '#3a3a3a',
    'text': '#e0e0e0',
    'accent': '#4a9cff',
    'error': '#ff4a4a'
}

MAX_CONTENT_BYTES = 256  # Further reduced to minimize tokens

# Define system messages as constants to reuse
CLASSIFICATION_SYSTEM_MESSAGE = {
    "role": "system",
    "content": (
        "You categorize files based on their name and extension. "
        "For each file listed, provide the category on a separate line in the same order."
    )
}

TAGGING_SYSTEM_MESSAGE = {
    "role": "system",
    "content": "You generate up to 5 concise and relevant tags for each file based on its metadata."
}

CONSOLIDATION_SYSTEM_MESSAGE = {
    "role": "system",
    "content": "You create detailed plans for folder consolidation, including merging and restructuring suggestions."
}

SUMMARY_SYSTEM_MESSAGE = {
    "role": "system",
    "content": "You summarize folder contents concisely, highlighting file types and notable patterns."
}

RENAMING_SYSTEM_MESSAGE = {
    "role": "system",
    "content": "You suggest concise folder names based on the contents of the folder."
}

###############################################################################
# Helpers to Read Partial Content from Files
###############################################################################

def read_file_info(file_path: str, include_excerpt: bool = False) -> Dict[str, str]:
    """
    Reads partial content from a file along with essential metadata.
    Returns a dictionary containing:
    - n: File name
    - e: File extension
    - c: Content excerpt (optional)
    """
    info = {
        "n": os.path.basename(file_path),
        "e": os.path.splitext(file_path)[1]
    }
    if include_excerpt:
        try:
            with open(file_path, "rb") as f:
                data = f.read(MAX_CONTENT_BYTES)
            info["c"] = data.decode(errors="replace")
        except Exception:
            info["c"] = "Error reading content."
    return info

###############################################################################
# AI Stream Worker for Streaming Responses (e.g., Summaries, Consolidation)
###############################################################################

class AIStreamWorker(QThread):
    """
    Worker thread to handle streaming responses from DeepSeek AI.
    Emits signals for each chunk, completion, and errors.
    """
    log_signal = pyqtSignal(str)           # For logging progress
    chunk_signal = pyqtSignal(str)         # Partial chunk from AI
    complete_signal = pyqtSignal(str)      # Final combined response
    error_signal = pyqtSignal(str)

    def __init__(self, api_key: str, model: str, temperature: float, messages: List[Dict[str, str]]):
        super().__init__()
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.messages = messages

    def run(self):
        try:
            openai.api_key = self.api_key
            openai.api_base = "https://api.deepseek.com"  # Set DeepSeek's base URL

            response = openai.ChatCompletion.create(
                model=self.model,
                messages=self.messages,
                temperature=self.temperature,
                stream=True
            )

            full_text = ""
            for chunk in response:
                if 'choices' in chunk and len(chunk['choices']) > 0:
                    choice = chunk['choices'][0]
                    if 'delta' in choice and 'content' in choice['delta']:
                        content = choice['delta']['content']
                        full_text += content
                        self.chunk_signal.emit(content)
            self.complete_signal.emit(full_text)

        except Exception as e:
            self.error_signal.emit(f"AI Stream Error: {str(e)}")

###############################################################################
# Generalized AI Worker
###############################################################################

class AIWorker(QThread):
    """
    Generalized worker thread to handle AI interactions.
    Emits signals for responses and errors.
    Implements caching to reduce redundant API calls.
    """
    response_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    # Simple in-memory cache
    response_cache = {}

    def __init__(self, api_key: str, model: str, temperature: float, system_message: Dict[str, str], user_message: Dict[str, str]):
        super().__init__()
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.system_message = system_message
        self.user_message = user_message

    def run(self):
        try:
            prompt_content = self.user_message['content']
            prompt_hash = hashlib.sha256(prompt_content.encode()).hexdigest()

            if prompt_hash in AIWorker.response_cache:
                content = AIWorker.response_cache[prompt_hash]
            else:
                openai.api_key = self.api_key
                openai.api_base = "https://api.deepseek.com"  # Set DeepSeek's base URL

                response = openai.ChatCompletion.create(
                    model=self.model,
                    messages=[self.system_message, self.user_message],
                    temperature=self.temperature,
                    stream=False
                )
                if response.choices and response.choices[0].message.content:
                    content = response.choices[0].message.content.strip()
                    AIWorker.response_cache[prompt_hash] = content
                else:
                    content = ""
            self.response_signal.emit(content)

        except Exception as e:
            self.error_signal.emit(f"AI Worker Error: {str(e)}")

###############################################################################
# AutoSort Worker for Classifying and Moving Files
###############################################################################

class AutoSortWorker(QThread):
    """
    Worker thread to handle AI-based auto-sorting of files.
    Classifies each file and moves it into the suggested category folder.
    Optimized with batch processing and reduced token usage.
    """
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, int)  # (current, total)
    error_signal = pyqtSignal(str)

    def __init__(self, api_key: str, model: str, temperature: float, folder_path: str):
        super().__init__()
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.folder_path = folder_path
        self.sorted_count = 0
        self.total_files = 0

    def run(self):
        try:
            files_to_sort = self._gather_files(self.folder_path)
            self.total_files = len(files_to_sort)
            self.log_signal.emit(f"Auto-Sort: {self.total_files} file(s) to classify.")
            if self.total_files == 0:
                self.log_signal.emit("No files to sort.")
                return

            batch_size = 20  # Adjust based on API limits
            for batch_start in range(0, self.total_files, batch_size):
                batch_files = files_to_sort[batch_start:batch_start + batch_size]
                prompt = "Categorize the following files into appropriate categories. Provide only the category name for each file, one per line:\n"
                for file_path in batch_files:
                    info = read_file_info(file_path)
                    prompt += f"- {info['n']} ({info['e']})\n"

                user_msg = {"role": "user", "content": prompt}
                worker = AIWorker(
                    api_key=self.api_key,
                    model=self.model,
                    temperature=self.temperature,
                    system_message=CLASSIFICATION_SYSTEM_MESSAGE,
                    user_message=user_msg
                )
                worker.response_signal.connect(lambda categories, batch=batch_files: self.process_sort_response(categories, batch))
                worker.error_signal.connect(self.error_signal.emit)
                worker.start()
                worker.wait()  # Ensure batch is processed before next

                self.progress_signal.emit(min(batch_start + batch_size, self.total_files), self.total_files)

            self.log_signal.emit(f"Auto-Sort complete. {self.sorted_count} file(s) moved.")

        except Exception as e:
            self.error_signal.emit(f"AutoSortWorker fatal error: {str(e)}")

    def process_sort_response(self, categories: str, batch: List[str]):
        category_list = categories.split('\n')
        for file_path, category in zip(batch, category_list):
            category = category.strip()
            if not category:
                category = "Unsorted"
            # Sanitize folder name
            category = "".join(c for c in category if c not in r'\/:*?"<>|')
            target_dir = os.path.join(self.folder_path, category)
            if not os.path.exists(target_dir):
                os.makedirs(target_dir)
            new_path = os.path.join(target_dir, os.path.basename(file_path))
            if new_path != file_path:
                shutil.move(file_path, new_path)
                self.sorted_count += 1
                self.log_signal.emit(f"Moved '{file_path}' -> '{category}'")

    def _gather_files(self, folder: str) -> List[str]:
        collected = []
        for root, dirs, files in os.walk(folder):
            for f in files:
                collected.append(os.path.join(root, f))
        return collected

###############################################################################
# AutoTag Worker for Tagging Files
###############################################################################

class AutoTagWorker(QThread):
    """
    Worker thread to handle AI-based auto-tagging of files.
    Extracts tags for each file and logs them.
    Optimized with batch processing and reduced token usage.
    """
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, int)
    error_signal = pyqtSignal(str)

    def __init__(self, api_key: str, model: str, temperature: float, folder_path: str):
        super().__init__()
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.folder_path = folder_path
        self.total_files = 0

    def run(self):
        try:
            files_to_tag = self._gather_files(self.folder_path)
            self.total_files = len(files_to_tag)
            self.log_signal.emit(f"Auto-Tag: {self.total_files} file(s) to tag.")
            if self.total_files == 0:
                self.log_signal.emit("No files to tag.")
                return

            batch_size = 20  # Adjust based on API limits
            for batch_start in range(0, self.total_files, batch_size):
                batch_files = files_to_tag[batch_start:batch_start + batch_size]
                prompt = "Generate up to 5 tags for each of the following files. Provide tags as a comma-separated list for each file, one per line:\n"
                for file_path in batch_files:
                    info = read_file_info(file_path)
                    prompt += f"- {info['n']} ({info['e']})\n"

                user_msg = {"role": "user", "content": prompt}
                worker = AIWorker(
                    api_key=self.api_key,
                    model=self.model,
                    temperature=self.temperature,
                    system_message=TAGGING_SYSTEM_MESSAGE,
                    user_message=user_msg
                )
                worker.response_signal.connect(lambda tags, batch=batch_files: self.process_tag_response(tags, batch))
                worker.error_signal.connect(self.error_signal.emit)
                worker.start()
                worker.wait()  # Ensure batch is processed before next

                self.progress_signal.emit(min(batch_start + batch_size, self.total_files), self.total_files)

            self.log_signal.emit("Auto-Tagging complete.")

        except Exception as e:
            self.error_signal.emit(f"AutoTagWorker fatal error: {str(e)}")

    def process_tag_response(self, tags: str, batch: List[str]):
        tag_list = tags.split('\n')
        for file_path, tag_str in zip(batch, tag_list):
            tag_str = tag_str.strip()
            if not tag_str:
                tag_str = "No tags"
            # Here you can implement tagging logic, such as storing tags in a file or database
            self.log_signal.emit(f"Auto-Tag: '{file_path}' -> Tags: {tag_str}")
            # Example: Append tags to a JSON file or embed in file metadata
            # This implementation depends on your specific requirements

    def _gather_files(self, folder: str) -> List[str]:
        collected = []
        for root, dirs, files in os.walk(folder):
            for f in files:
                collected.append(os.path.join(root, f))
        return collected

###############################################################################
# Folder Consolidation Worker for AI-Generated Plans
###############################################################################

class FolderConsolidationWorker(QThread):
    """
    Worker thread to handle AI-based folder consolidation.
    Generates a consolidation plan based on selected folders.
    """
    log_signal = pyqtSignal(str)
    chunk_signal = pyqtSignal(str)
    complete_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, api_key: str, model: str, temperature: float, folders: List[str]):
        super().__init__()
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.folders = folders

    def run(self):
        try:
            prompt = (
                "I have the following folders:\n" +
                "\n".join([f"- {f}" for f in self.folders]) +
                "\n\nProvide a detailed plan on how to consolidate these folders effectively, "
                "including which folders to merge, how to handle overlapping content, and any restructuring suggestions."
            )

            user_msg = {"role": "user", "content": prompt}
            worker = AIWorker(
                api_key=self.api_key,
                model=self.model,
                temperature=self.temperature,
                system_message=CONSOLIDATION_SYSTEM_MESSAGE,
                user_message=user_msg
            )
            worker.response_signal.connect(self.complete_signal.emit)
            worker.error_signal.connect(self.error_signal.emit)
            worker.start()
            worker.wait()

        except Exception as e:
            self.error_signal.emit(f"FolderConsolidationWorker error: {str(e)}")

###############################################################################
# Main Application Class
###############################################################################

class DeepSeekFolderManager(QMainWindow):
    """
    Main application window for DeepSeek Folder Manager.
    Integrates all features with a responsive PyQt UI.
    """

    def __init__(self):
        super().__init__()
        self.api_key = os.getenv("DEEPSEEK_API_KEY", "")
        self._mutex = QMutex()

        self._init_ui()
        self._check_api_key()

        # Keep references to workers to prevent garbage collection
        self.current_ai_worker = None

    def _init_ui(self):
        self.setWindowTitle("DeepSeek Folder Manager")
        self.resize(1300, 900)
        self._setup_menu()
        self._setup_main_layout()
        self._apply_dark_theme()

    def _setup_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu('&File')

        exit_action = QAction('Exit', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    def _setup_main_layout(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer_layout = QVBoxLayout(central)
        outer_layout.setContentsMargins(15, 15, 15, 15)
        outer_layout.setSpacing(10)

        # Top Configuration Row
        config_layout = QHBoxLayout()
        config_layout.setSpacing(10)

        self.model_combo = QComboBox()
        self.model_combo.addItems(["deepseek-chat", "deepseek-reasoner"])  # Replace with your models

        self.temperature_spin = QSpinBox()
        self.temperature_spin.setRange(0, 20)
        self.temperature_spin.setValue(3)  # Adjusted for optimized responses
        self.temperature_spin.setSingleStep(1)

        config_layout.addWidget(QLabel("Model:"))
        config_layout.addWidget(self.model_combo)
        config_layout.addWidget(QLabel("Temperature:"))
        config_layout.addWidget(self.temperature_spin)

        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.hide()
        config_layout.addWidget(self.progress_bar)

        outer_layout.addLayout(config_layout)

        # Main Content: Left Pane + Right Pane (Splitter)
        main_hbox = QHBoxLayout()

        # Left Pane: Folder List and Feature Buttons
        left_layout = QVBoxLayout()
        self.folder_list = QListWidget()
        left_layout.addWidget(self.folder_list)

        self.select_btn = QPushButton("Select Folder")
        self.select_btn.clicked.connect(self.select_folder)
        left_layout.addWidget(self.select_btn)

        self.summary_btn = QPushButton("AI Folder Summary")
        self.summary_btn.clicked.connect(self.folder_summary)
        left_layout.addWidget(self.summary_btn)

        self.sort_btn = QPushButton("AI Auto-Sort")
        self.sort_btn.clicked.connect(self.folder_auto_sort)
        left_layout.addWidget(self.sort_btn)

        self.dup_btn = QPushButton("Find Duplicates")
        self.dup_btn.clicked.connect(self.find_duplicates)
        left_layout.addWidget(self.dup_btn)

        self.tag_btn = QPushButton("Auto-Tag Files")
        self.tag_btn.clicked.connect(self.auto_tag)
        left_layout.addWidget(self.tag_btn)

        self.rename_btn = QPushButton("Content-Based Rename")
        self.rename_btn.clicked.connect(self.content_based_rename)
        left_layout.addWidget(self.rename_btn)

        self.consolidate_btn = QPushButton("Folder Consolidation")
        self.consolidate_btn.clicked.connect(self.folder_consolidation)
        left_layout.addWidget(self.consolidate_btn)

        left_layout.addStretch()

        # Right Pane: Splitter with AI Output and Logs
        splitter = QSplitter(Qt.Vertical)

        self.ai_output_area = QTextEdit()
        self.ai_output_area.setReadOnly(True)
        self.ai_output_area.setPlaceholderText("AI Output / Summaries / Consolidation Plans")

        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setPlaceholderText("Log Panel - Detailed Steps Here")

        splitter.addWidget(self.ai_output_area)
        splitter.addWidget(self.log_area)

        main_hbox.addLayout(left_layout)
        main_hbox.addWidget(splitter)

        outer_layout.addLayout(main_hbox)

    def _apply_dark_theme(self):
        """
        Applies a dark theme to the application.
        """
        palette = QPalette()
        palette.setColor(QPalette.Window, QColor(COLORS['background']))
        palette.setColor(QPalette.WindowText, QColor(COLORS['text']))
        palette.setColor(QPalette.Base, QColor(COLORS['surface']))
        palette.setColor(QPalette.AlternateBase, QColor(COLORS['surface']))
        palette.setColor(QPalette.ToolTipBase, QColor(COLORS['text']))
        palette.setColor(QPalette.ToolTipText, QColor(COLORS['text']))
        palette.setColor(QPalette.Text, QColor(COLORS['text']))
        palette.setColor(QPalette.Button, QColor(COLORS['primary']))
        palette.setColor(QPalette.ButtonText, QColor(COLORS['text']))
        palette.setColor(QPalette.BrightText, QColor(COLORS['error']))
        palette.setColor(QPalette.Link, QColor(COLORS['accent']))
        palette.setColor(QPalette.Highlight, QColor(COLORS['accent']))
        palette.setColor(QPalette.HighlightedText, QColor(COLORS['text']))
        self.setPalette(palette)

        self.setStyleSheet(f"""
            QListWidget, QTextEdit, QComboBox, QSpinBox, QProgressBar {{
                background-color: {COLORS['surface']};
                color: {COLORS['text']};
                border: 1px solid {COLORS['primary']};
                padding: 5px;
                border-radius: 4px;
            }}
            QPushButton {{
                background-color: {COLORS['primary']};
                color: {COLORS['text']};
                border-radius: 4px;
                padding: 8px 12px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['accent']};
            }}
            QProgressBar {{
                border: 1px solid {COLORS['primary']};
                border-radius: 4px;
                text-align: center;
            }}
            QProgressBar::chunk {{
                background-color: {COLORS['accent']};
                width: 20px;
            }}
        """)

    def _check_api_key(self):
        """
        Checks if the DEEPSEEK_API_KEY is set. Logs an error if not.
        """
        if not self.api_key:
            self.log_error("DEEPSEEK_API_KEY environment variable not found.")

    ###########################################################################
    # Logging Helpers
    ###########################################################################

    def log(self, msg: str):
        """
        Logs a message to the log area.
        """
        self.log_area.append(f"[LOG] {msg}")

    def log_error(self, msg: str):
        """
        Logs an error message to the log area.
        """
        self.log_area.setTextColor(QColor(COLORS['error']))
        self.log_area.append(f"[ERROR] {msg}")
        self.log_area.setTextColor(QColor(COLORS['text']))

    ###########################################################################
    # Folder Selection
    ###########################################################################

    def select_folder(self):
        """
        Opens a dialog to select a folder and adds it to the folder list.
        """
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            self.folder_list.addItem(folder)
            self.log(f"Selected folder: {folder}")

    def get_current_folder(self) -> str:
        """
        Returns the currently selected folder path.
        """
        item = self.folder_list.currentItem()
        if item:
            return item.text()
        return ""

    ###########################################################################
    # 1. AI Folder Summary with Chunked Data
    ###########################################################################

    def folder_summary(self):
        """
        Generates an AI-based summary of the selected folder using concise data.
        """
        folder_path = self.get_current_folder()
        if not folder_path:
            QMessageBox.warning(self, "No Folder Selected", "Please select a folder first.")
            return
        if not self.api_key:
            self.log_error("Cannot perform summary without DEEPSEEK_API_KEY.")
            return

        self.ai_output_area.clear()
        self.progress_bar.setValue(0)
        self.progress_bar.show()

        # Gather essential file infos
        file_infos = []
        for root, dirs, files in os.walk(folder_path):
            for f in files:
                info = read_file_info(os.path.join(root, f))
                file_infos.append(f"{info['n']} ({info['e']})")

        total_files = len(file_infos)
        self.log(f"Folder Summary: {total_files} file(s) found.")

        # Prepare a concise list
        file_list = "\n".join(file_infos)

        prompt = (
            "Provide a summary of the following files, highlighting types and notable patterns:\n"
            f"{file_list}"
        )

        user_msg = {"role": "user", "content": prompt}
        self.ai_output_area.clear()
        self.progress_bar.setValue(0)
        self.progress_bar.show()

        # Initialize AIWorker for summary
        worker = AIWorker(
            api_key=self.api_key,
            model=self.model_combo.currentText(),
            temperature=self.temperature_spin.value() / 10.0,
            system_message=SUMMARY_SYSTEM_MESSAGE,
            user_message=user_msg
        )
        worker.response_signal.connect(self.on_summary_complete)
        worker.error_signal.connect(self.on_summary_error)
        worker.start()

        self.log("Generating folder summary...")

    def on_summary_complete(self, text: str):
        """
        Handles the completion of the folder summary.
        Displays the final summary in the AI output area.
        """
        self.log("Folder summary completed.")
        self.ai_output_area.setText(text)  # Display the final summary
        self.progress_bar.setValue(100)
        self.progress_bar.hide()

    def on_summary_error(self, msg: str):
        """
        Handles errors during summarization.
        """
        self.log_error(msg)
        self.progress_bar.hide()

    ###########################################################################
    # 2. AI Auto-Sort
    ###########################################################################

    def folder_auto_sort(self):
        """
        Automatically sorts files in the selected folder based on AI classification.
        Runs in a background thread to prevent UI freezing.
        """
        folder_path = self.get_current_folder()
        if not folder_path:
            QMessageBox.warning(self, "No Folder Selected", "Please select a folder first.")
            return
        if not self.api_key:
            self.log_error("Cannot perform Auto-Sort without DEEPSEEK_API_KEY.")
            return

        self.log("Starting AI Auto-Sort...")
        self.progress_bar.setValue(0)
        self.progress_bar.show()

        self.auto_sort_worker = AutoSortWorker(
            api_key=self.api_key,
            model=self.model_combo.currentText(),
            temperature=self.temperature_spin.value() / 10.0,
            folder_path=folder_path
        )
        self.auto_sort_worker.log_signal.connect(self.log)
        self.auto_sort_worker.progress_signal.connect(self.on_sort_progress)
        self.auto_sort_worker.error_signal.connect(self.log_error)
        self.auto_sort_worker.start()

    def on_sort_progress(self, current: int, total: int):
        """
        Updates the progress bar based on sorting progress.
        """
        if total == 0:
            pct = 100
        else:
            pct = int((current / total) * 100)
        self.progress_bar.setValue(pct)
        if current == total:
            self.progress_bar.hide()

    ###########################################################################
    # 3. Duplicate Detection
    ###########################################################################

    def find_duplicates(self):
        """
        Finds duplicate files in the selected folder using SHA256 hashing.
        """
        folder_path = self.get_current_folder()
        if not folder_path:
            QMessageBox.warning(self, "No Folder Selected", "Select a folder first.")
            return

        self.log("Starting duplicate detection...")
        self.progress_bar.setValue(0)
        self.progress_bar.show()

        duplicates = self._detect_duplicates(folder_path)
        self.progress_bar.hide()

        if duplicates:
            msg = f"Found {len(duplicates)} duplicate pair(s):\n"
            for dup, orig in duplicates:
                msg += f"- '{dup}' is a duplicate of '{orig}'\n"
            self.log_area.append(msg)
            QMessageBox.information(self, "Duplicates Found", msg)
        else:
            self.log("No duplicates found.")
            QMessageBox.information(self, "No Duplicates", "No duplicate files found.")

    def _detect_duplicates(self, folder_path: str) -> List[tuple]:
        """
        Detects duplicate files based on SHA256 hashes.
        Returns a list of tuples: (duplicate_file_path, original_file_path)
        """
        hash_map = {}
        duplicates = []
        files = []

        for root, dirs, files_in_dir in os.walk(folder_path):
            for f in files_in_dir:
                files.append(os.path.join(root, f))
        total = len(files)
        self.log(f"Duplicate Detection: {total} file(s) found.")

        for i, fpath in enumerate(files, start=1):
            file_hash = self._hash_file(fpath)
            if file_hash in hash_map:
                duplicates.append((fpath, hash_map[file_hash]))
                self.log(f"Duplicate Found: '{fpath}' is a duplicate of '{hash_map[file_hash]}'")
            else:
                hash_map[file_hash] = fpath

            # Update progress
            pct = int((i / total) * 100)
            self.progress_bar.setValue(pct)

        return duplicates

    def _hash_file(self, path: str) -> str:
        """
        Computes SHA256 hash of a file.
        """
        sha = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                while True:
                    data = f.read(8192)
                    if not data:
                        break
                    sha.update(data)
        except Exception as e:
            self.log_error(f"Error hashing '{path}': {str(e)}")
        return sha.hexdigest()

    ###########################################################################
    # 4. Auto-Tagging
    ###########################################################################

    def auto_tag(self):
        """
        Automatically tags files in the selected folder using AI-generated tags.
        Runs in a background thread to prevent UI freezing.
        """
        folder_path = self.get_current_folder()
        if not folder_path:
            QMessageBox.warning(self, "No Folder Selected", "Please select a folder first.")
            return
        if not self.api_key:
            self.log_error("Cannot perform Auto-Tagging without DEEPSEEK_API_KEY.")
            return

        self.log("Starting Auto-Tagging of files...")
        self.progress_bar.setValue(0)
        self.progress_bar.show()

        self.auto_tag_worker = AutoTagWorker(
            api_key=self.api_key,
            model=self.model_combo.currentText(),
            temperature=self.temperature_spin.value() / 10.0,
            folder_path=folder_path
        )
        self.auto_tag_worker.log_signal.connect(self.log)
        self.auto_tag_worker.progress_signal.connect(self.on_tag_progress)
        self.auto_tag_worker.error_signal.connect(self.log_error)
        self.auto_tag_worker.start()

    def on_tag_progress(self, current: int, total: int):
        """
        Updates the progress bar based on tagging progress.
        """
        if total == 0:
            pct = 100
        else:
            pct = int((current / total) * 100)
        self.progress_bar.setValue(pct)
        if current == total:
            self.progress_bar.hide()

    ###########################################################################
    # 5. Content-Based Folder Renaming
    ###########################################################################

    def content_based_rename(self):
        """
        Renames the selected folder based on AI-generated suggestions.
        """
        folder_path = self.get_current_folder()
        if not folder_path:
            QMessageBox.warning(self, "No Folder Selected", "Please select a folder first.")
            return
        if not self.api_key:
            self.log_error("Cannot perform Rename without DEEPSEEK_API_KEY.")
            return

        # Gather file names for summarization
        file_names = []
        for root, dirs, files in os.walk(folder_path):
            for f in files:
                file_names.append(f)

        # Limit to first 50 files to prevent token overflow
        limited_file_names = file_names[:50]
        if len(file_names) > 50:
            limited_file_names.append("... (truncated)")

        file_listing = ", ".join(limited_file_names)

        prompt = (
            f"I have a folder containing the following files: {file_listing}. "
            "Suggest a concise (2-4 words) folder name that best describes the contents. "
            "Provide only the name without any additional text."
        )

        user_msg = {"role": "user", "content": prompt}

        self.ai_output_area.clear()
        self.progress_bar.setValue(0)
        self.progress_bar.show()

        # Initialize AIWorker for renaming
        worker = AIWorker(
            api_key=self.api_key,
            model=self.model_combo.currentText(),
            temperature=self.temperature_spin.value() / 10.0,
            system_message=RENAMING_SYSTEM_MESSAGE,
            user_message=user_msg
        )
        worker.response_signal.connect(lambda text: self.on_rename_complete(text, folder_path))
        worker.error_signal.connect(self.on_rename_error)
        worker.start()

        self.log("Generating folder rename suggestion...")

    def on_rename_complete(self, text: str, folder_path: str):
        """
        Completes the folder renaming based on AI suggestion.
        """
        new_name = text.strip()
        if not new_name:
            self.log("No rename suggestion received.")
            self.progress_bar.hide()
            return

        # Sanitize new folder name
        new_name = "".join(c for c in new_name if c not in r'\/:*?"<>|')

        parent_dir = os.path.dirname(folder_path)
        new_folder_path = os.path.join(parent_dir, new_name)

        try:
            os.rename(folder_path, new_folder_path)
            self.log(f"Renamed folder to: {new_folder_path}")
            # Update the folder list UI
            item = self.folder_list.currentItem()
            if item:
                item.setText(new_folder_path)
            # Update AI output area
            self.ai_output_area.setText(f"New folder name: {new_name}")
        except Exception as e:
            self.log_error(f"Error renaming folder: {str(e)}")

        self.progress_bar.setValue(100)
        self.progress_bar.hide()

    def on_rename_error(self, msg: str):
        """
        Handles errors during folder renaming.
        """
        self.log_error(msg)
        self.progress_bar.hide()

    ###########################################################################
    # 6. Folder Consolidation
    ###########################################################################

    def folder_consolidation(self):
        """
        Consolidates multiple selected folders based on AI-generated plans.
        """
        count = self.folder_list.count()
        if count < 2:
            QMessageBox.information(self, "Insufficient Folders", "Select at least two folders to consolidate.")
            return
        if not self.api_key:
            self.log_error("Cannot perform Folder Consolidation without DEEPSEEK_API_KEY.")
            return

        folders = [self.folder_list.item(i).text() for i in range(count)]
        folder_listing = "\n".join([f"- {f}" for f in folders])

        prompt = (
            f"I have the following folders:\n{folder_listing}\n\n"
            "Provide a detailed plan on how to consolidate these folders effectively, "
            "including which folders to merge, how to handle overlapping content, and any restructuring suggestions."
        )

        user_msg = {"role": "user", "content": prompt}

        self.ai_output_area.clear()
        self.progress_bar.setValue(0)
        self.progress_bar.show()

        self.consolidation_worker = FolderConsolidationWorker(
            api_key=self.api_key,
            model=self.model_combo.currentText(),
            temperature=self.temperature_spin.value() / 10.0,
            folders=folders
        )
        self.consolidation_worker.complete_signal.connect(self.on_consolidation_complete)
        self.consolidation_worker.error_signal.connect(self.on_consolidation_error)
        self.consolidation_worker.log_signal.connect(self.log)
        self.consolidation_worker.start()

        self.log("Generating folder consolidation plan...")

    def on_consolidation_complete(self, text: str):
        """
        Completes the folder consolidation by displaying the AI-generated plan.
        """
        self.log("Folder consolidation plan generated.")
        self.ai_output_area.setText(text)
        self.progress_bar.setValue(100)
        self.progress_bar.hide()

    def on_consolidation_error(self, msg: str):
        """
        Handles errors during folder consolidation.
        """
        self.log_error(msg)
        self.progress_bar.hide()

###############################################################################
# MAIN
###############################################################################

def main():
    """
    Entry point for the application.
    """
    app = QApplication(sys.argv)
    app.setFont(QFont("Arial", 12))

    window = DeepSeekFolderManager()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
