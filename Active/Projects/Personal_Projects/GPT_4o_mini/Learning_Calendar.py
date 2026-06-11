import sys
import os
import json
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QApplication, QMainWindow, QCalendarWidget, QVBoxLayout, QWidget, QPushButton, 
                             QDialog, QLineEdit, QTextEdit, QSpinBox, QLabel, QHBoxLayout, QTextBrowser,
                             QListWidget, QListWidgetItem, QInputDialog, QMessageBox)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QColor, QTextCharFormat
import requests
import re

# Fetch API key from environment variable
API_KEY = os.environ.get("OPENAI_API_KEY")

# LLM API endpoint
API_ENDPOINT = "https://api.openai.com/v1/chat/completions"

# File to store events
EVENTS_FILE = "events.json"

# File to store the system prompt
PROMPT_FILE = "system_prompt.txt"

# Default system prompt
DEFAULT_SYSTEM_PROMPT = """
You are an AI assistant tasked with creating crash course cheat sheets on various topics.
Your responses should be concise, informative, and presented in a structured format.
Focus on key points, definitions, and examples relevant to the given topic or question.
Do not use HTML tags in your response. Use Markdown-style formatting instead.
"""

# CSS for event display
EVENT_DISPLAY_CSS = """
<style>
    body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
    h1 { color: #2c3e50; }
    h2 { color: #34495e; }
    h3 { color: #2980b9; }
    ul { padding-left: 20px; }
    li { margin-bottom: 5px; }
    table { border-collapse: collapse; width: 100%; }
    th, td { border: 1px solid #ddd; padding: 8px; }
    th { background-color: #f2f2f2; text-align: left; }
    td { vertical-align: top; }
</style>
"""

class EventCreatorDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Event")
        layout = QVBoxLayout()

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Event Name")
        layout.addWidget(self.name_input)

        self.topic_input = QTextEdit()
        self.topic_input.setPlaceholderText("Topic or Question")
        layout.addWidget(self.topic_input)

        duration_layout = QHBoxLayout()
        self.duration_input = QSpinBox()
        self.duration_input.setRange(1, 30)
        duration_layout.addWidget(QLabel("Duration (days):"))
        duration_layout.addWidget(self.duration_input)
        layout.addLayout(duration_layout)

        self.create_button = QPushButton("Create")
        self.create_button.clicked.connect(self.accept)
        layout.addWidget(self.create_button)

        self.setLayout(layout)

class EventListDialog(QDialog):
    def __init__(self, events, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Active Events")
        self.setGeometry(200, 200, 400, 300)
        layout = QVBoxLayout()

        self.event_list = QListWidget()
        unique_events = {}
        for date, events_on_date in events.items():
            for event in events_on_date:
                if isinstance(event, dict) and 'name' in event:
                    event_key = (event['name'], event['topic'])
                    if event_key not in unique_events:
                        unique_events[event_key] = {'start_date': date, 'end_date': date, 'event': event}
                    else:
                        if date < unique_events[event_key]['start_date']:
                            unique_events[event_key]['start_date'] = date
                        if date > unique_events[event_key]['end_date']:
                            unique_events[event_key]['end_date'] = date

        for event_key, event_info in unique_events.items():
            item = QListWidgetItem(f"{event_info['event']['name']} - {event_info['start_date'].toString(Qt.ISODate)} to {event_info['end_date'].toString(Qt.ISODate)}")
            item.setData(Qt.UserRole, event_info)
            self.event_list.addItem(item)

        self.event_list.itemClicked.connect(self.show_event_details)
        layout.addWidget(self.event_list)

        self.detail_display = QTextBrowser()
        layout.addWidget(self.detail_display)

        self.setLayout(layout)

    def show_event_details(self, item):
        event_info = item.data(Qt.UserRole)
        event = event_info['event']
        start_date = event_info['start_date']
        end_date = event_info['end_date']
        duration = start_date.daysTo(end_date) + 1

        details = f"""
        <h2>{event['name']}</h2>
        <p><strong>Topic:</strong> {event['topic']}</p>
        <p><strong>Start Date:</strong> {start_date.toString(Qt.ISODate)}</p>
        <p><strong>End Date:</strong> {end_date.toString(Qt.ISODate)}</p>
        <p><strong>Duration:</strong> {duration} day{'s' if duration > 1 else ''}</p>
        """
        self.detail_display.setHtml(details)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calendar LLM App")
        self.setGeometry(100, 100, 1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QHBoxLayout(central_widget)

        left_layout = QVBoxLayout()
        self.calendar_widget = QCalendarWidget()
        self.calendar_widget.selectionChanged.connect(self.on_date_selected)
        self.calendar_widget.activated.connect(self.on_date_activated)
        left_layout.addWidget(self.calendar_widget)

        button_layout = QHBoxLayout()
        self.show_events_button = QPushButton("Show Active Events")
        self.show_events_button.clicked.connect(self.show_event_list)
        button_layout.addWidget(self.show_events_button)

        self.edit_prompt_button = QPushButton("Edit LLM Prompt")
        self.edit_prompt_button.clicked.connect(self.edit_system_prompt)
        button_layout.addWidget(self.edit_prompt_button)

        self.delete_event_button = QPushButton("Delete Event")
        self.delete_event_button.clicked.connect(self.delete_event)
        button_layout.addWidget(self.delete_event_button)

        left_layout.addLayout(button_layout)
        layout.addLayout(left_layout)

        self.event_display = QTextBrowser()
        self.event_display.setOpenExternalLinks(True)
        layout.addWidget(self.event_display)

        self.events = self.load_events()
        self.system_prompt = self.load_system_prompt()
        self.update_calendar_highlights()

    def load_system_prompt(self):
        if os.path.exists(PROMPT_FILE):
            with open(PROMPT_FILE, 'r') as f:
                return f.read()
        return DEFAULT_SYSTEM_PROMPT

    def save_system_prompt(self):
        with open(PROMPT_FILE, 'w') as f:
            f.write(self.system_prompt)

    def update_calendar_highlights(self):
        for date in self.events.keys():
            self.highlight_date(date)

    def on_date_selected(self):
        selected_date = self.calendar_widget.selectedDate()
        if selected_date in self.events:
            events = self.events[selected_date]
            self.display_events(events)
        else:
            self.event_display.clear()

    def on_date_activated(self):
        dialog = EventCreatorDialog(self)
        if dialog.exec_():
            event_name = dialog.name_input.text()
            topic = dialog.topic_input.toPlainText()
            duration = dialog.duration_input.value()
            start_date = self.calendar_widget.selectedDate()

            for i in range(duration):
                date = start_date.addDays(i)
                content = self.generate_content(topic, i + 1, duration)
                event = {
                    "name": event_name,
                    "topic": topic,
                    "content": content,
                    "day": i + 1
                }
                if date in self.events:
                    self.events[date].append(event)
                else:
                    self.events[date] = [event]
                self.highlight_date(date)
            
            self.save_events()
            self.display_events(self.events[start_date])

    def load_events(self):
        if os.path.exists(EVENTS_FILE):
            with open(EVENTS_FILE, 'r') as f:
                events_data = json.load(f)
                events = {}
                for date_str, event_list in events_data.items():
                    date = QDate.fromString(date_str, Qt.ISODate)
                    if isinstance(event_list, list):
                        events[date] = event_list
                    else:
                        events[date] = [event_list]  # Convert single event to list
                print(f"DEBUG: Processed events = {events}")  # Debug print
                return events
        return {}

    def save_events(self):
        events_data = {date.toString(Qt.ISODate): events for date, events in self.events.items()}
        with open(EVENTS_FILE, 'w') as f:
            json.dump(events_data, f)

    def generate_content(self, topic, day, duration):
        subtopics = [
            "Introduction and Overview",
            "Key Concepts",
            "Detailed Explanation",
            "Common Mistakes",
            "Practical Examples",
            "Advanced Topics",
            "Summary and Review"
        ]
        
        # Calculate the balanced subtopics based on the duration
        selected_subtopics = subtopics[:duration]
        day_index = (day - 1) % len(selected_subtopics)
        subtopic = selected_subtopics[day_index]
        
        prompt = f"Based on this topic or question: '{topic}', create a day {day} crash course cheat sheet focusing on '{subtopic}'. Use a structured format with headings and bullet points."
        
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": prompt}
            ]
        }

        try:
            response = requests.post(API_ENDPOINT, headers=headers, json=data)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        except requests.RequestException as e:
            return f"Error: Unable to generate content. {str(e)}"

    def highlight_date(self, date):
        format = QTextCharFormat()
        format.setBackground(QColor(173, 216, 230))  # Light blue
        self.calendar_widget.setDateTextFormat(date, format)

    def display_events(self, events):
        html_content = f"{EVENT_DISPLAY_CSS}"
        for event in events:
            content = self.parse_content(event["content"])
            html_content += f"""
            <h1>{event["name"]}</h1>
            <h2>Topic: {event["topic"]}</h2>
            <h3>Day {event["day"]}</h3>
            {content}
            <hr>
            """
        self.event_display.setHtml(html_content)

    def parse_content(self, content):
        content = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', content)
        content = re.sub(r'\*(.*?)\*', r'<em>\1</em>', content)
        content = re.sub(r'^ *\* (.*)$', r'<li>\1</li>', content, flags=re.MULTILINE)
        content = re.sub(r'(?<=\n)<li>', r'<ul><li>', content)
        content = re.sub(r'</li>(?:\n(?!<li>)|$)', r'</li></ul>', content)
        content = re.sub(r'^(#+) (.*)$', lambda m: f'<h{len(m.group(1))}>{m.group(2)}</h{len(m.group(1))}>', content, flags=re.MULTILINE)
        
        # Wrap parsed content in a table
        table_rows = ''
        for line in content.split('\n'):
            table_rows += f'<tr><td>{line}</td></tr>'

        return f"<table>{table_rows}</table>"

    def show_event_list(self):
        dialog = EventListDialog(self.events, self)
        if dialog.exec_():
            selected_item = dialog.event_list.currentItem()
            if selected_item:
                date, event = selected_item.data(Qt.UserRole)
                self.calendar_widget.setSelectedDate(date)
                self.display_events([event])

    def edit_system_prompt(self):
        new_prompt, ok = QInputDialog.getMultiLineText(self, "Edit System Prompt", 
                                                       "Enter new system prompt:", self.system_prompt)
        if ok and new_prompt:
            self.system_prompt = new_prompt
            self.save_system_prompt()

    def delete_event(self):
        selected_date = self.calendar_widget.selectedDate()
        if selected_date in self.events:
            events = self.events[selected_date]
            event_names = [event["name"] for event in events]
            item, ok = QInputDialog.getItem(self, "Delete Event", "Select an event to delete:", event_names, 0, False)
            if ok and item:
                event_to_delete = next(event for event in events if event["name"] == item)
                events.remove(event_to_delete)
                if not events:
                    del self.events[selected_date]
                self.save_events()
                self.update_calendar_highlights()
                if selected_date in self.events:
                    self.display_events(self.events[selected_date])
                else:
                    self.event_display.clear()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
