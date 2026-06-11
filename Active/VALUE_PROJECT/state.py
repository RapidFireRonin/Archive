import reflex as rx
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from models import CalendarEvent, ChatMessage, Settings
from db import load_events, save_event, delete_event
from ai.intent_parser import parse_intent
from ai.scheduler import process_ai_commands
import json
import reflex as rx

class CalendarState(rx.State):
    """Main application state for the calendar."""
    
    # Core data
    events: List[CalendarEvent] = []
    current_view: str = "month"  # day, week, month
    selected_date: datetime = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    # UI state
    show_edit_modal: bool = False
    editing_event: Optional[CalendarEvent] = None
    
    # Form state
    form_title: str = ""
    form_description: str = ""
    form_start_date: str = ""
    form_start_time: str = ""
    form_end_date: str = ""
    form_end_time: str = ""
    form_color: str = "blue"
    
    # Chat functionality
    chat_messages: List[Dict[str, str]] = []
    chat_input: str = ""
    
    # Settings
    settings: Settings = Settings()
    
    # AI response storage for question answering
    _ai_response: str = ""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.load_events_from_db()
        self.add_welcome_message()
    
    @rx.var
    def current_month_year(self) -> str:
        """Get formatted month and year for display."""
        return self.selected_date.strftime("%B %Y")
    
    @rx.var
    def current_year(self) -> int:
        """Get current year."""
        return self.selected_date.year
    
    @rx.var
    def current_month(self) -> int:
        """Get current month."""
        return self.selected_date.month
    
    @rx.var
    def calendar_weeks(self) -> List[List[Dict[str, Any]]]:
        """Get calendar weeks for the current month."""
        import calendar
        from datetime import datetime
        
        year = self.selected_date.year
        month = self.selected_date.month
        
        # Get the first day of the month and the number of days
        first_day = datetime(year, month, 1)
        first_weekday = first_day.weekday()  # Monday = 0, Sunday = 6
        # Convert to Sunday = 0, Saturday = 6
        first_weekday = (first_weekday + 1) % 7
        
        # Get number of days in the month
        days_in_month = calendar.monthrange(year, month)[1]
        
        # Create the calendar grid
        weeks: List[List[Dict[str, Any]]] = []
        current_day = 1
        
        for week_num in range(6):  # Maximum 6 weeks in a month view
            week_days: List[Dict[str, Any]] = []
            
            for day_of_week in range(7):  # 7 days per week
                if week_num == 0 and day_of_week < first_weekday:
                    # Empty cell before month starts
                    week_days.append({
                        "day": 0,
                        "is_current_month": False,
                        "is_today": False,
                        "events": []
                    })
                elif current_day > days_in_month:
                    # Empty cell after month ends
                    week_days.append({
                        "day": 0,
                        "is_current_month": False,
                        "is_today": False,
                        "events": []
                    })
                else:
                    # Actual day cell
                    day_date = datetime(year, month, current_day)
                    events_for_day = self.get_events_for_date(day_date)
                    
                    # Check if this is today
                    is_today = day_date.date() == datetime.now().date()
                    
                    event_list: List[Dict[str, str]] = [{
                        "title": event.title,
                        "color": event.color or "blue"
                    } for event in events_for_day]
                    
                    week_days.append({
                        "day": current_day,
                        "is_current_month": True,
                        "is_today": is_today,
                        "events": event_list
                    })
                    current_day += 1
            
            weeks.append(week_days)
            
            # Stop if we've shown all days
            if current_day > days_in_month:
                break
        
        return weeks
    
    @rx.var
    def calendar_flat_days(self) -> List[Dict[str, Any]]:
        """Generate a flat list of calendar days for the current month."""
        weeks = self.calendar_weeks
        flat_days: List[Dict[str, Any]] = []
        
        for week in weeks:
            for day_data in week:
                # Add event count for simplified display
                event_count = len(day_data.get("events", []))
                day_info = dict(day_data)
                day_info["event_count"] = f"{event_count} events" if event_count > 0 else ""
                flat_days.append(day_info)
        
        return flat_days
    
    def load_events_from_db(self):
        """Load events from database on initialization."""
        try:
            self.events = load_events()
        except Exception as e:
            print(f"Error loading events: {e}")
            self.events = []
    
    def add_welcome_message(self):
        """Add welcome message to chat."""
        self.chat_messages = [{
            "role": "assistant",
            "content": "Hello! I'm your AI calendar assistant. You can ask me to schedule events, move them around, or manage your calendar. Try saying something like 'Schedule a meeting tomorrow at 2 PM' or 'Block mornings for gym this week'."
        }]
    
    # View management
    def set_view_mode(self, mode: str):
        """Change calendar view mode."""
        self.current_view = mode
    
    def navigate_date(self, direction: int):
        """Navigate to previous/next period based on current view."""
        if self.current_view == "day":
            self.selected_date += timedelta(days=direction)
        elif self.current_view == "week":
            self.selected_date += timedelta(weeks=direction)
        elif self.current_view == "month":
            if direction > 0:
                # Next month
                if self.selected_date.month == 12:
                    self.selected_date = self.selected_date.replace(year=self.selected_date.year + 1, month=1)
                else:
                    self.selected_date = self.selected_date.replace(month=self.selected_date.month + 1)
            else:
                # Previous month
                if self.selected_date.month == 1:
                    self.selected_date = self.selected_date.replace(year=self.selected_date.year - 1, month=12)
                else:
                    self.selected_date = self.selected_date.replace(month=self.selected_date.month - 1)
    
    # Event management
    def add_event(self, event: CalendarEvent):
        """Add a new event."""
        if save_event(event):
            self.events.append(event)
            return True
        return False
    
    def update_event(self, event: CalendarEvent):
        """Update an existing event."""
        if save_event(event):
            for i, existing_event in enumerate(self.events):
                if existing_event.id == event.id:
                    self.events[i] = event
                    break
            return True
        return False
    
    def remove_event(self, event_id: str):
        """Remove an event."""
        if delete_event(event_id):
            self.events = [e for e in self.events if e.id != event_id]
            return True
        return False
    
    def move_event(self, event_id: str, new_start: datetime, new_end: datetime):
        """Move an event to a new time."""
        for event in self.events:
            if event.id == event_id:
                event.start = new_start
                event.end = new_end
                return self.update_event(event)
        return False
    
    # Modal management
    def open_new_event_modal(self):
        """Open modal for creating a new event."""
        self.editing_event = None
        self.reset_form()
        self.show_edit_modal = True
    
    def open_edit_event_modal(self, event: CalendarEvent):
        """Open modal for editing an existing event."""
        self.editing_event = event
        self.populate_form_from_event(event)
        self.show_edit_modal = True
    
    def close_edit_modal(self):
        """Close the edit modal."""
        self.show_edit_modal = False
        self.editing_event = None
        self.reset_form()
    
    def reset_form(self):
        """Reset form fields."""
        now = datetime.now()
        self.form_title = ""
        self.form_description = ""
        self.form_start_date = now.strftime("%Y-%m-%d")
        self.form_start_time = now.strftime("%H:%M")
        self.form_end_date = now.strftime("%Y-%m-%d")
        self.form_end_time = (now + timedelta(hours=1)).strftime("%H:%M")
        self.form_color = "blue"
    
    def populate_form_from_event(self, event: CalendarEvent):
        """Populate form with event data."""
        self.form_title = event.title
        self.form_description = event.description or ""
        self.form_start_date = event.start.strftime("%Y-%m-%d")
        self.form_start_time = event.start.strftime("%H:%M")
        self.form_end_date = event.end.strftime("%Y-%m-%d")
        self.form_end_time = event.end.strftime("%H:%M")
        self.form_color = event.color or "blue"
    
    def save_form_event(self):
        """Save event from form data."""
        try:
            start_datetime = datetime.fromisoformat(f"{self.form_start_date}T{self.form_start_time}")
            end_datetime = datetime.fromisoformat(f"{self.form_end_date}T{self.form_end_time}")
            
            if start_datetime >= end_datetime:
                return False  # Invalid time range
            
            if self.editing_event:
                # Update existing event
                self.editing_event.title = self.form_title
                self.editing_event.description = self.form_description
                self.editing_event.start = start_datetime
                self.editing_event.end = end_datetime
                self.editing_event.color = self.form_color
                success = self.update_event(self.editing_event)
            else:
                # Create new event
                new_event = CalendarEvent(
                    title=self.form_title,
                    description=self.form_description,
                    start=start_datetime,
                    end=end_datetime,
                    color=self.form_color
                )
                success = self.add_event(new_event)
            
            if success:
                self.close_edit_modal()
            return success
            
        except Exception as e:
            print(f"Error saving event: {e}")
            return False
    
    # Chat functionality
    def send_chat_message(self):
        """Process user chat input with AI."""
        if not self.chat_input.strip():
            return
        
        user_message = self.chat_input.strip()
        self.chat_messages.append({
            "role": "user",
            "content": user_message
        })
        
        # Clear input
        self.chat_input = ""
        
        # Process with AI
        try:
            # Dynamic import to avoid circular dependencies
            from ai.intent_parser import parse_intent
            from ai.scheduler import process_ai_commands
            
            # Get recent conversation context for better contextual understanding
            conversation_context = self.get_recent_conversation_context()
            
            commands = parse_intent(user_message, self.events, conversation_context)
            if commands:
                results = process_ai_commands(commands, self)
                response = self.generate_ai_response(commands, results, user_message)
            else:
                response = "I'm not sure how to help with that. Try asking me to schedule an event, move something, or delete an appointment."
        except Exception as e:
            print(f"AI processing error: {e}")
            response = "Sorry, I encountered an error processing your request. Please try again."
        
        self.chat_messages.append({
            "role": "assistant",
            "content": response
        })
    
    def handle_chat_keydown(self, key: str):
        """Handle keyboard events in chat input."""
        if key == "Enter":
            self.send_chat_message()
    
    def get_recent_conversation_context(self, max_messages: int = 4) -> str:
        """Get recent conversation context for better AI understanding."""
        if len(self.chat_messages) < 2:
            return ""
        
        # Get the last few messages (excluding the current user message)
        recent_messages = self.chat_messages[-max_messages:]
        context_parts = []
        
        for msg in recent_messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            if content.strip():
                context_parts.append(f"{role}: {content}")
        
        return "\n".join(context_parts)
    
    def generate_ai_response(self, commands: List[Dict], results: List[bool], user_input: str = "") -> str:
        """Generate a response based on AI command results with enhanced feedback."""
        if not commands:
            return "I couldn't understand your request. Please try again."
        
        # Check if this was an answer_question command
        if len(commands) == 1 and commands[0].get("action") == "answer_question":
            if hasattr(self, '_ai_response'):
                response = self._ai_response
                delattr(self, '_ai_response')  # Clean up
                return response
            else:
                return "I couldn't find an answer to your question."
        
        successful_commands = sum(results)
        total_commands = len(commands)
        
        if successful_commands == total_commands:
            if total_commands == 1:
                cmd = commands[0]
                if cmd["action"] == "add_event":
                    return f"✅ I've scheduled '{cmd.get('title', 'your event')}' for you."
                elif cmd["action"] == "delete_event":
                    return "✅ I've deleted that event for you."
                elif cmd["action"] == "move_event":
                    return "✅ I've moved that event to the new time."
            elif total_commands > 1:
                # Handle multiple commands with more specific feedback
                delete_count = sum(1 for cmd in commands if cmd["action"] == "delete_event")
                if delete_count > 1:
                    return f"✅ I've deleted {delete_count} events for you."
                else:
                    return f"✅ I've completed all {total_commands} requested actions."
        elif successful_commands > 0:
            return f"⚠️ I completed {successful_commands} out of {total_commands} actions. Some events may have conflicts."
        else:
            # Enhanced error message with suggestions
            if "delete" in user_input.lower():
                return "❌ I couldn't find the events to delete. Try being more specific about which events you want to remove, or ask 'what's scheduled today?' to see your current events."
            else:
                return "❌ I couldn't complete any of the requested actions. Please check for conflicts or try rephrasing."
    
    # Utility methods
    def get_events_for_date(self, date: datetime) -> List[CalendarEvent]:
        """Get events for a specific date."""
        start_of_day = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = start_of_day + timedelta(days=1)
        
        return [
            event for event in self.events
            if event.start < end_of_day and event.end > start_of_day
        ]
    
    def get_events_for_week(self, start_date: datetime) -> List[CalendarEvent]:
        """Get events for a week starting from start_date."""
        end_date = start_date + timedelta(days=7)
        
        return [
            event for event in self.events
            if event.start < end_date and event.end > start_date
        ]
    
    def get_events_for_month(self, year: int, month: int) -> List[CalendarEvent]:
        """Get events for a specific month."""
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        return [
            event for event in self.events
            if event.start < end_date and event.end > start_date
        ]