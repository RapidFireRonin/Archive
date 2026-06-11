"""Custom calendar widget for the Visual Scheduler application."""

from datetime import date, datetime
from typing import List, Dict

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QCalendarWidget, QFrame, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal, QDate
from PyQt6.QtGui import QFont, QPalette, QColor, QTextCharFormat

from visual_scheduler.models.events import Event, EventPriority


class CalendarWidget(QWidget):
    """Custom calendar widget with event display capabilities."""
    
    date_selected = pyqtSignal(date)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.events_by_date: Dict[date, List[Event]] = {}
        self.setup_ui()
        self.setup_connections()
    
    def setup_ui(self):
        """Set up the calendar widget UI."""
        layout = QVBoxLayout(self)
        
        # Calendar title and navigation
        header_layout = QHBoxLayout()
        
        self.prev_button = QPushButton("◀")
        self.prev_button.setMaximumWidth(30)
        header_layout.addWidget(self.prev_button)
        
        self.month_label = QLabel()
        self.month_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.month_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        header_layout.addWidget(self.month_label)
        
        self.next_button = QPushButton("▶")
        self.next_button.setMaximumWidth(30)
        header_layout.addWidget(self.next_button)
        
        layout.addLayout(header_layout)
        
        # Main calendar widget
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setMinimumHeight(300)
        
        # Customize calendar appearance
        self.calendar.setStyleSheet("""
            QCalendarWidget QWidget {
                alternate-background-color: #f0f0f0;
            }
            QCalendarWidget QAbstractItemView:enabled {
                font-size: 12px;
                color: black;
                background-color: white;
                selection-background-color: #3daee9;
            }
            QCalendarWidget QAbstractItemView:disabled {
                color: gray;
            }
        """)
        
        layout.addWidget(self.calendar)
        
        # Event indicator legend
        legend_frame = QFrame()
        legend_frame.setFrameStyle(QFrame.Shape.Box)
        legend_layout = QHBoxLayout(legend_frame)
        
        legend_title = QLabel("Event Priority:")
        legend_title.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        legend_layout.addWidget(legend_title)
        
        # Priority color indicators
        priorities = [
            (EventPriority.LOW, "Low", "#90EE90"),      # Light green
            (EventPriority.MEDIUM, "Medium", "#87CEEB"), # Sky blue
            (EventPriority.HIGH, "High", "#FFB347"),     # Orange
            (EventPriority.URGENT, "Urgent", "#FF6B6B")  # Red
        ]
        
        for priority, name, color in priorities:
            color_label = QLabel("●")
            color_label.setStyleSheet(f"color: {color}; font-size: 16px;")
            legend_layout.addWidget(color_label)
            
            text_label = QLabel(name)
            text_label.setFont(QFont("Arial", 8))
            legend_layout.addWidget(text_label)
        
        legend_layout.addStretch()
        layout.addWidget(legend_frame)
        
        # Update month label
        self.update_month_label()
    
    def setup_connections(self):
        """Set up signal-slot connections."""
        self.calendar.selectionChanged.connect(self.on_date_changed)
        self.calendar.currentPageChanged.connect(self.on_page_changed)
        self.prev_button.clicked.connect(self.previous_month)
        self.next_button.clicked.connect(self.next_month)
    
    def update_events(self, events: List[Event]):
        """Update the calendar with new events."""
        # Clear existing events
        self.events_by_date.clear()
        
        # Group events by date
        for event in events:
            event_date = event.start_date
            if event_date not in self.events_by_date:
                self.events_by_date[event_date] = []
            self.events_by_date[event_date].append(event)
        
        # Update calendar display
        self.update_calendar_display()
    
    def update_calendar_display(self):
        """Update the visual display of the calendar with event indicators."""
        # Clear existing formats
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())
        
        # Apply formatting for dates with events
        for event_date, events in self.events_by_date.items():
            qdate = QDate(event_date.year, event_date.month, event_date.day)
            
            # Determine the highest priority event for this date
            highest_priority = EventPriority.LOW
            for event in events:
                if self._priority_level(event.priority) > self._priority_level(highest_priority):
                    highest_priority = event.priority
            
            # Create text format based on priority
            format = QTextCharFormat()
            format.setFontWeight(QFont.Weight.Bold)
            
            # Set background color based on priority
            if highest_priority == EventPriority.URGENT:
                format.setBackground(QColor("#FF6B6B"))  # Red
            elif highest_priority == EventPriority.HIGH:
                format.setBackground(QColor("#FFB347"))  # Orange
            elif highest_priority == EventPriority.MEDIUM:
                format.setBackground(QColor("#87CEEB"))  # Sky blue
            else:  # LOW
                format.setBackground(QColor("#90EE90"))  # Light green
            
            # Add event count indicator
            if len(events) > 1:
                format.setToolTip(f"{len(events)} events on this date")
            else:
                format.setToolTip(events[0].title)
            
            self.calendar.setDateTextFormat(qdate, format)
    
    def _priority_level(self, priority: EventPriority) -> int:
        """Convert priority to numeric level for comparison."""
        priority_levels = {
            EventPriority.LOW: 1,
            EventPriority.MEDIUM: 2,
            EventPriority.HIGH: 3,
            EventPriority.URGENT: 4
        }
        return priority_levels.get(priority, 1)
    
    def get_selected_date(self) -> date:
        """Get the currently selected date."""
        qdate = self.calendar.selectedDate()
        return date(qdate.year(), qdate.month(), qdate.day())
    
    def set_selected_date(self, target_date: date):
        """Set the selected date."""
        qdate = QDate(target_date.year, target_date.month, target_date.day)
        self.calendar.setSelectedDate(qdate)
    
    def go_to_today(self):
        """Navigate to today's date."""
        today = date.today()
        self.set_selected_date(today)
        self.update_month_label()
    
    def previous_month(self):
        """Navigate to previous month."""
        self.calendar.showPreviousMonth()
        self.update_month_label()
    
    def next_month(self):
        """Navigate to next month."""
        self.calendar.showNextMonth()
        self.update_month_label()
    
    def update_month_label(self):
        """Update the month/year label."""
        current_date = self.calendar.monthShown(), self.calendar.yearShown()
        month_names = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]
        month_name = month_names[current_date[0] - 1]
        self.month_label.setText(f"{month_name} {current_date[1]}")
    
    def on_date_changed(self):
        """Handle date selection change."""
        selected_date = self.get_selected_date()
        self.date_selected.emit(selected_date)
    
    def on_page_changed(self, year: int, month: int):
        """Handle calendar page change (month/year navigation)."""
        self.update_month_label()
        # Emit signal for the first day of the new month
        new_date = date(year, month, 1)
        self.date_selected.emit(new_date)
    
    def get_events_for_date(self, target_date: date) -> List[Event]:
        """Get events for a specific date."""
        return self.events_by_date.get(target_date, [])
    
    def highlight_date(self, target_date: date, color: QColor = None):
        """Highlight a specific date with a custom color."""
        if color is None:
            color = QColor("#FFD700")  # Gold
        
        qdate = QDate(target_date.year, target_date.month, target_date.day)
        format = QTextCharFormat()
        format.setBackground(color)
        format.setFontWeight(QFont.Weight.Bold)
        self.calendar.setDateTextFormat(qdate, format)
    
    def clear_highlights(self):
        """Clear all date highlights."""
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())
        self.update_calendar_display()  # Restore event indicators