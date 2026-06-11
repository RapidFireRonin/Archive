# ui_components.py

import logging
from datetime import datetime, timedelta
from PyQt5.QtCore import QDate
from PyQt5.QtWidgets import (
    QWidget, QPushButton, QHBoxLayout, QVBoxLayout, QLabel,
    QScrollArea, QDateEdit, QSpinBox, QMessageBox, QLineEdit, QTextEdit
)

from database import session_scope, Content, SystemConfig
from api_clients import generate_content_chatgpt
from make_webhook import trigger_make_webhook  # Ensure this module is correctly implemented

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    filename="app_debug.log",
    filemode="w",
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

class NavigationBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.parent_window = parent

    def init_ui(self):
        self.editor_btn = QPushButton("Content Editor")
        self.editor_btn.clicked.connect(self.show_content_editor)

        layout = QHBoxLayout()
        layout.addWidget(self.editor_btn)
        layout.addStretch()
        self.setLayout(layout)

    def show_content_editor(self):
        if self.parent_window:
            self.parent_window.display_content_editor()

class ContentEditor(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.editing_content = None
        self.weekly_content_widgets = {}
        self.weekly_content = {}
        self.init_ui()

    def init_ui(self):
        self.setup_inputs()
        self.setup_weekly_content_display()
        self.setup_layouts()
        self.load_system_message()

    def setup_inputs(self):
        # System Message
        self.system_message_label = QLabel("System Message:")
        self.system_message_input = QTextEdit()
        self.system_message_input.setPlaceholderText(
            "Enter the system message to set the chatbot's behavior."
        )
        self.system_message_input.setFixedHeight(60)
        self.system_message_input.textChanged.connect(self.save_system_message)

        # Keywords
        self.keywords_label = QLabel("Keywords (comma-separated):")
        self.keywords_input = QLineEdit()

        # Response Length
        self.response_length_label = QLabel("Response Length (max tokens):")
        self.response_length_input = QSpinBox()
        self.response_length_input.setRange(50, 2000)
        self.response_length_input.setValue(100)

        # Scheduled Date
        self.scheduled_date_label = QLabel("Scheduled Start Date:")
        self.scheduled_date_input = QDateEdit(QDate.currentDate())
        self.scheduled_date_input.setCalendarPopup(True)

        # Buttons
        self.generate_btn = QPushButton("Generate Content for the Week")
        self.generate_btn.setToolTip("Click to generate content for all weekdays")
        self.generate_btn.clicked.connect(self.generate_weekly_content)

        self.save_btn = QPushButton("Save All Content")
        self.save_btn.clicked.connect(self.save_weekly_content)

    def setup_weekly_content_display(self):
        # Prepare the weekly content display area
        self.weekly_content_layout = QVBoxLayout()
        days_of_week = ['Monday', 'Tuesday', 'Wednesday', 'Thursday',
                        'Friday', 'Saturday', 'Sunday']
        for day in days_of_week:
            day_label = QLabel(f"{day}:")
            day_body = QTextEdit()
            day_body.setFixedHeight(100)
            self.weekly_content_widgets[day] = day_body
            self.weekly_content_layout.addWidget(day_label)
            self.weekly_content_layout.addWidget(day_body)

        # Initialize weekly content data structure
        self.weekly_content = {
            day: {'body': '', 'scheduled_date': None} for day in days_of_week
        }

    def setup_layouts(self):
        # Main layout
        main_layout = QVBoxLayout(self)

        # Form layout
        form_layout = QVBoxLayout()
        form_layout.addWidget(self.system_message_label)
        form_layout.addWidget(self.system_message_input)
        form_layout.addWidget(self.keywords_label)
        form_layout.addWidget(self.keywords_input)
        form_layout.addWidget(self.response_length_label)
        form_layout.addWidget(self.response_length_input)
        form_layout.addWidget(self.scheduled_date_label)
        form_layout.addWidget(self.scheduled_date_input)

        # Buttons layout
        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(self.generate_btn)
        buttons_layout.addWidget(self.save_btn)
        form_layout.addLayout(buttons_layout)

        # Add weekly content layout
        form_layout.addLayout(self.weekly_content_layout)

        # Scroll area for the form
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        form_widget = QWidget()
        form_widget.setLayout(form_layout)
        scroll_area.setWidget(form_widget)

        # Add scroll area to main layout
        main_layout.addWidget(scroll_area)

    def load_system_message(self):
        with session_scope() as session:
            config = session.query(SystemConfig).filter_by(key='system_message').first()
            if config:
                self.system_message_input.setText(config.value)
            else:
                default_message = (
                    "You are a helpful assistant that generates plain text content "
                    "based on user prompts. Do not include any emojis, icons, or "
                    "special formatting."
                )
                self.system_message_input.setText(default_message)

    def save_system_message(self):
        message = self.system_message_input.toPlainText()
        with session_scope() as session:
            config = session.query(SystemConfig).filter_by(key='system_message').first()
            if config:
                config.value = message
            else:
                config = SystemConfig(key='system_message', value=message)
                session.add(config)
            # session.commit()  # No need to commit inside the context manager

    def validate_inputs(self):
        system_message = self.system_message_input.toPlainText().strip()
        keywords = self.keywords_input.text().strip()

        if not system_message:
            QMessageBox.warning(
                self, "System Message Required",
                "Please enter a system message to define the chatbot's behavior."
            )
            return False

        if not keywords:
            QMessageBox.warning(
                self, "Keywords Required",
                "Please enter keywords for the content."
            )
            return False

        return True

    def generate_weekly_content(self):
        if not self.validate_inputs():
            return

        keywords = self.keywords_input.text()
        max_tokens = self.response_length_input.value()
        system_message = self.system_message_input.toPlainText().strip()
        base_date = self.scheduled_date_input.date().toPyDate()

        try:
            for day in self.weekly_content_widgets.keys():
                day_offset = (list(self.weekly_content_widgets.keys()).index(day)
                              - base_date.weekday()) % 7
                scheduled_datetime = datetime.combine(
                    base_date + timedelta(days=day_offset), datetime.min.time()
                )
                prompt = f"Create content for {day} using the following keywords: {keywords}."
                content = generate_content_chatgpt(prompt, system_message, max_tokens)
                self.weekly_content[day]['body'] = content
                self.weekly_content[day]['scheduled_date'] = scheduled_datetime
                self.weekly_content_widgets[day].setPlainText(content)
                logging.info(f"Generated content for {day}")
            QMessageBox.information(
                self, "Content Generation Complete",
                "Content generation for the week is complete. You can review and edit the content before saving."
            )
        except Exception as e:
            logging.error(f"Error generating content: {e}")
            QMessageBox.critical(
                self, "Content Generation Error",
                "An error occurred during content generation. Please try again."
            )

    def save_weekly_content(self):
        any_content_saved = False
        content_ids = []

        with session_scope() as session:
            for day, content_data in self.weekly_content.items():
                content_body = self.weekly_content_widgets[day].toPlainText().strip()
                if not content_body:
                    logging.debug(f"No content for {day}, skipping.")
                    continue

                scheduled_date = content_data['scheduled_date']
                if not scheduled_date or scheduled_date < datetime.now():
                    logging.warning(f"Invalid scheduled date for {day}, skipping.")
                    continue

                try:
                    content = Content(
                        body=content_body,
                        status='Draft',
                        scheduled_date=scheduled_date
                    )
                    session.add(content)
                    session.flush()  # Ensure the ID is assigned
                    any_content_saved = True
                    content_ids.append(content.id)
                    logging.info(f"Saved content ID {content.id} for {day}.")
                except Exception as e:
                    session.rollback()
                    logging.error(f"Error saving content for {day}: {e}")
                    QMessageBox.critical(
                        self, "Database Error",
                        f"An error occurred while saving content for {day}. Please try again."
                    )
                    return  # Exit early due to critical error

        if content_ids:
            try:
                logging.info(f"Triggering webhook with content IDs: {content_ids}")
                trigger_make_webhook(content_ids)
            except Exception as e:
                logging.error(f"Error triggering webhook: {e}")
                QMessageBox.warning(
                    self, "Webhook Error",
                    "Content saved, but there was an error triggering the webhook."
                )

        if any_content_saved:
            QMessageBox.information(
                self, "Success",
                "All content for the week has been saved successfully."
            )
            self.clear_inputs()
        else:
            QMessageBox.warning(
                self, "No Content to Save",
                "There is no generated content to save."
            )


    def clear_inputs(self):
        self.keywords_input.clear()
        self.response_length_input.setValue(100)
        for day_body in self.weekly_content_widgets.values():
            day_body.clear()
        self.weekly_content = {
            day: {'body': '', 'scheduled_date': None} for day in self.weekly_content_widgets.keys()
        }
