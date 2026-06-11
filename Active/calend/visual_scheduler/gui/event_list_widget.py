"""Event list widget for displaying events for a selected date."""

from datetime import date, time
from typing import List, Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QFrame, QPushButton, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QPalette

from visual_scheduler.models.events import Event, EventPriority


class EventItem(QWidget):
    """Custom widget for displaying a single event in the list."""
    
    def __init__(self, event: Event, parent=None):
        super().__init__(parent)
        self.event = event
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the event item UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(2)
        
        # Main event info layout
        main_layout = QHBoxLayout()
        
        # Priority indicator
        priority_label = QLabel("●")
        priority_color = self._get_priority_color(self.event.priority)
        priority_label.setStyleSheet(f"color: {priority_color}; font-size: 16px;")
        priority_label.setFixedWidth(20)
        main_layout.addWidget(priority_label)
        
        # Event details
        details_layout = QVBoxLayout()
        details_layout.setSpacing(1)
        
        # Title
        title_label = QLabel(self.event.title)
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(10)
        title_label.setFont(title_font)
        title_label.setWordWrap(True)
        details_layout.addWidget(title_label)
        
        # Time info
        time_text = self._format_time_info()
        if time_text:
            time_label = QLabel(time_text)
            time_label.setFont(QFont("Arial", 8))
            time_label.setStyleSheet("color: #666666;")
            details_layout.addWidget(time_label)
        
        # Location
        if self.event.location:
            location_label = QLabel(f"📍 {self.event.location}")
            location_label.setFont(QFont("Arial", 8))
            location_label.setStyleSheet("color: #666666;")
            location_label.setWordWrap(True)
            details_layout.addWidget(location_label)
        
        # Description (truncated)
        if self.event.description:
            desc_text = self.event.description
            if len(desc_text) > 100:
                desc_text = desc_text[:97] + "..."
            desc_label = QLabel(desc_text)
            desc_label.setFont(QFont("Arial", 8))
            desc_label.setStyleSheet("color: #888888;")
            desc_label.setWordWrap(True)
            details_layout.addWidget(desc_label)
        
        # Tags
        if self.event.tags:
            tags_text = " ".join([f"#{tag}" for tag in self.event.tags[:3]])
            if len(self.event.tags) > 3:
                tags_text += f" +{len(self.event.tags) - 3} more"
            tags_label = QLabel(tags_text)
            tags_label.setFont(QFont("Arial", 7))
            tags_label.setStyleSheet("color: #0066cc;")
            details_layout.addWidget(tags_label)
        
        main_layout.addLayout(details_layout)
        main_layout.addStretch()
        
        layout.addLayout(main_layout)
        
        # Add border and background
        self.setStyleSheet("""
            EventItem {
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                background-color: white;
                margin: 2px;
            }
            EventItem:hover {
                background-color: #f5f5f5;
                border-color: #3daee9;
            }
        """)
    
    def _get_priority_color(self, priority: EventPriority) -> str:
        """Get color for priority indicator."""
        colors = {
            EventPriority.LOW: "#90EE90",      # Light green
            EventPriority.MEDIUM: "#87CEEB",   # Sky blue
            EventPriority.HIGH: "#FFB347",     # Orange
            EventPriority.URGENT: "#FF6B6B"    # Red
        }
        return colors.get(priority, "#87CEEB")
    
    def _format_time_info(self) -> str:
        """Format time information for display."""
        if self.event.all_day:
            return "All day"
        
        if self.event.start_time:
            start_str = self.event.start_time.strftime("%I:%M %p")
            
            if self.event.end_time:
                end_str = self.event.end_time.strftime("%I:%M %p")
                return f"{start_str} - {end_str}"
            else:
                return f"{start_str}"
        
        return ""


class EventListWidget(QWidget):
    """Widget for displaying a list of events for a selected date."""
    
    event_selected = pyqtSignal(object)  # Event object
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.events: List[Event] = []
        self.selected_date: Optional[date] = None
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the event list widget UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        header_layout = QHBoxLayout()
        
        self.date_label = QLabel("Select a date")
        self.date_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        header_layout.addWidget(self.date_label)
        
        header_layout.addStretch()
        
        self.event_count_label = QLabel("")
        self.event_count_label.setFont(QFont("Arial", 9))
        self.event_count_label.setStyleSheet("color: #666666;")
        header_layout.addWidget(self.event_count_label)
        
        layout.addLayout(header_layout)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)
        
        # Scroll area for events
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Container widget for events
        self.events_container = QWidget()
        self.events_layout = QVBoxLayout(self.events_container)
        self.events_layout.setContentsMargins(0, 0, 0, 0)
        self.events_layout.setSpacing(2)
        
        scroll_area.setWidget(self.events_container)
        layout.addWidget(scroll_area)
        
        # No events message
        self.no_events_label = QLabel("No events for this date")
        self.no_events_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.no_events_label.setFont(QFont("Arial", 10))
        self.no_events_label.setStyleSheet("color: #999999; padding: 20px;")
        self.no_events_label.hide()
        layout.addWidget(self.no_events_label)
    
    def update_events(self, events: List[Event], selected_date: date = None):
        """Update the event list with new events."""
        self.events = events
        self.selected_date = selected_date or date.today()
        
        # Update header
        if self.selected_date:
            date_str = self.selected_date.strftime("%A, %B %d, %Y")
            self.date_label.setText(date_str)
        
        # Update event count
        count = len(events)
        if count == 0:
            self.event_count_label.setText("No events")
        elif count == 1:
            self.event_count_label.setText("1 event")
        else:
            self.event_count_label.setText(f"{count} events")
        
        # Clear existing event widgets
        self._clear_events_layout()
        
        if events:
            self.no_events_label.hide()
            
            # Sort events by time
            sorted_events = sorted(events, key=lambda e: (
                e.all_day,  # All-day events first
                e.start_time or time.min  # Then by start time
            ))
            
            # Add event widgets
            for event in sorted_events:
                event_item = EventItem(event)
                event_item.mousePressEvent = lambda e, evt=event: self._on_event_clicked(evt)
                self.events_layout.addWidget(event_item)
            
            # Add stretch to push events to top
            self.events_layout.addStretch()
        
        else:
            self.no_events_label.show()
    
    def _clear_events_layout(self):
        """Clear all widgets from the events layout."""
        while self.events_layout.count():
            child = self.events_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
    
    def _on_event_clicked(self, event: Event):
        """Handle event item click."""
        self.event_selected.emit(event)
    
    def get_events(self) -> List[Event]:
        """Get the current list of events."""
        return self.events
    
    def get_selected_date(self) -> Optional[date]:
        """Get the currently selected date."""
        return self.selected_date
    
    def clear_events(self):
        """Clear all events from the list."""
        self.update_events([])
    
    def filter_events_by_priority(self, priority: EventPriority):
        """Filter events by priority level."""
        filtered_events = [e for e in self.events if e.priority == priority]
        self.update_events(filtered_events, self.selected_date)
    
    def filter_events_by_tag(self, tag: str):
        """Filter events by tag."""
        filtered_events = [e for e in self.events if tag in e.tags]
        self.update_events(filtered_events, self.selected_date)
    
    def search_events(self, search_term: str):
        """Search events by title, description, or location."""
        search_lower = search_term.lower()
        filtered_events = []
        
        for event in self.events:
            if (search_lower in event.title.lower() or
                (event.description and search_lower in event.description.lower()) or
                (event.location and search_lower in event.location.lower())):
                filtered_events.append(event)
        
        self.update_events(filtered_events, self.selected_date)