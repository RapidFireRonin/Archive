"""Scheduler backend for managing events and calendar operations."""

import json
import uuid
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from pathlib import Path

from visual_scheduler.models.events import Event, EventQuery, RecurrenceType


class SchedulerBackend:
    """Backend for managing calendar events and scheduling operations."""
    
    def __init__(self, data_file: Optional[str] = None):
        """Initialize the scheduler backend."""
        self.data_file = data_file or str(Path.home() / ".visual_scheduler" / "events.json")
        self.events: Dict[str, Event] = {}
        self._ensure_data_directory()
        self.load_events()
    
    def _ensure_data_directory(self):
        """Ensure the data directory exists."""
        Path(self.data_file).parent.mkdir(parents=True, exist_ok=True)
    
    def load_events(self):
        """Load events from the data file."""
        try:
            if Path(self.data_file).exists():
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for event_id, event_data in data.items():
                        try:
                            # Convert string dates back to date objects
                            if 'start_date' in event_data:
                                event_data['start_date'] = datetime.fromisoformat(event_data['start_date']).date()
                            if 'end_date' in event_data and event_data['end_date']:
                                event_data['end_date'] = datetime.fromisoformat(event_data['end_date']).date()
                            if 'recurrence_end' in event_data and event_data['recurrence_end']:
                                event_data['recurrence_end'] = datetime.fromisoformat(event_data['recurrence_end']).date()
                            if 'start_time' in event_data and event_data['start_time']:
                                event_data['start_time'] = datetime.fromisoformat(f"2000-01-01T{event_data['start_time']}").time()
                            if 'end_time' in event_data and event_data['end_time']:
                                event_data['end_time'] = datetime.fromisoformat(f"2000-01-01T{event_data['end_time']}").time()
                            if 'created_at' in event_data:
                                event_data['created_at'] = datetime.fromisoformat(event_data['created_at'])
                            if 'updated_at' in event_data:
                                event_data['updated_at'] = datetime.fromisoformat(event_data['updated_at'])
                            
                            event = Event(**event_data)
                            self.events[event_id] = event
                        except Exception as e:
                            print(f"Error loading event {event_id}: {e}")
        except Exception as e:
            print(f"Error loading events file: {e}")
    
    def save_events(self):
        """Save events to the data file."""
        try:
            data = {}
            for event_id, event in self.events.items():
                data[event_id] = event.dict()
            
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving events: {e}")
    
    def create_event(self, event: Event) -> str:
        """Create a new event and return its ID."""
        event_id = str(uuid.uuid4())
        event.id = event_id
        event.created_at = datetime.now()
        event.updated_at = datetime.now()
        
        self.events[event_id] = event
        self.save_events()
        return event_id
    
    def update_event(self, event_id: str, updates: Dict[str, Any]) -> bool:
        """Update an existing event."""
        if event_id not in self.events:
            return False
        
        event = self.events[event_id]
        
        # Update fields with proper type conversion
        for field, value in updates.items():
            if hasattr(event, field) and value is not None:
                # Convert date fields from strings if necessary
                if field in ['start_date', 'end_date', 'recurrence_end'] and isinstance(value, str):
                    try:
                        value = datetime.fromisoformat(value).date()
                    except ValueError:
                        # Try parsing common date formats
                        from dateutil.parser import parse
                        value = parse(value).date()
                elif field in ['start_time', 'end_time'] and isinstance(value, str):
                    try:
                        # Handle time strings like "14:00" or "2:00 PM"
                        if ':' in value and len(value.split(':')) == 2:
                            value = datetime.strptime(value, '%H:%M').time()
                        else:
                            from dateutil.parser import parse
                            value = parse(value).time()
                    except ValueError:
                        continue  # Skip invalid time values
                elif field in ['created_at', 'updated_at'] and isinstance(value, str):
                    try:
                        value = datetime.fromisoformat(value)
                    except ValueError:
                        from dateutil.parser import parse
                        value = parse(value)
                
                setattr(event, field, value)
        
        event.updated_at = datetime.now()
        self.save_events()
        return True
    
    def delete_event(self, event_id: str) -> bool:
        """Delete an event."""
        if event_id in self.events:
            del self.events[event_id]
            self.save_events()
            return True
        return False
    
    def get_event(self, event_id: str) -> Optional[Event]:
        """Get a specific event by ID."""
        return self.events.get(event_id)
    
    def query_events(self, query: EventQuery) -> List[Event]:
        """Query events based on criteria."""
        results = []
        
        for event in self.events.values():
            if self._matches_query(event, query):
                results.append(event)
        
        # Sort by start date and time
        results.sort(key=lambda e: (e.start_date, e.start_time or datetime.min.time()))
        return results
    
    def get_events_for_date_range(self, start_date: date, end_date: date) -> List[Event]:
        """Get all events (including recurring) for a date range."""
        events = []
        
        for event in self.events.values():
            # Add base event if it falls in range
            if self._event_in_date_range(event, start_date, end_date):
                events.append(event)
            
            # Add recurring instances
            if event.recurrence_type != RecurrenceType.NONE:
                recurring_events = self._generate_recurring_events(event, start_date, end_date)
                events.extend(recurring_events)
        
        # Remove duplicates and sort
        seen = set()
        unique_events = []
        for event in events:
            key = (event.title, event.start_date, event.start_time)
            if key not in seen:
                seen.add(key)
                unique_events.append(event)
        
        unique_events.sort(key=lambda e: (e.start_date, e.start_time or datetime.min.time()))
        return unique_events
    
    def get_events_for_date(self, target_date: date) -> List[Event]:
        """Get all events for a specific date."""
        return self.get_events_for_date_range(target_date, target_date)
    
    def _matches_query(self, event: Event, query: EventQuery) -> bool:
        """Check if an event matches the query criteria."""
        if query.start_date and event.start_date < query.start_date:
            return False
        
        if query.end_date and event.start_date > query.end_date:
            return False
        
        if query.title_contains and query.title_contains.lower() not in event.title.lower():
            return False
        
        if query.priority and event.priority != query.priority:
            return False
        
        if query.tags:
            if not any(tag in event.tags for tag in query.tags):
                return False
        
        if query.location_contains and event.location:
            if query.location_contains.lower() not in event.location.lower():
                return False
        
        return True
    
    def _event_in_date_range(self, event: Event, start_date: date, end_date: date) -> bool:
        """Check if an event falls within a date range."""
        event_end = event.end_date or event.start_date
        return not (event.start_date > end_date or event_end < start_date)
    
    def _generate_recurring_events(self, base_event: Event, start_date: date, end_date: date) -> List[Event]:
        """Generate recurring event instances for a date range."""
        if base_event.recurrence_type == RecurrenceType.NONE:
            return []
        
        events = []
        current_date = base_event.start_date
        
        # Calculate the delta for recurrence
        if base_event.recurrence_type == RecurrenceType.DAILY:
            delta = timedelta(days=base_event.recurrence_interval)
        elif base_event.recurrence_type == RecurrenceType.WEEKLY:
            delta = timedelta(weeks=base_event.recurrence_interval)
        elif base_event.recurrence_type == RecurrenceType.MONTHLY:
            delta = timedelta(days=30 * base_event.recurrence_interval)  # Approximate
        elif base_event.recurrence_type == RecurrenceType.YEARLY:
            delta = timedelta(days=365 * base_event.recurrence_interval)  # Approximate
        else:
            return []
        
        # Generate instances
        max_iterations = 1000  # Prevent infinite loops
        iteration = 0
        
        while iteration < max_iterations:
            current_date += delta
            
            # Check if we've exceeded the recurrence end date
            if base_event.recurrence_end and current_date > base_event.recurrence_end:
                break
            
            # Check if we've exceeded our query range
            if current_date > end_date:
                break
            
            # Check if this instance falls within our query range
            if current_date >= start_date:
                # Create a copy of the event with the new date
                event_copy = base_event.copy(deep=True)
                event_copy.start_date = current_date
                
                # Adjust end date if it exists
                if base_event.end_date:
                    duration = base_event.end_date - base_event.start_date
                    event_copy.end_date = current_date + duration
                
                events.append(event_copy)
            
            iteration += 1
        
        return events
    
    def get_all_events(self) -> List[Event]:
        """Get all events."""
        events = list(self.events.values())
        events.sort(key=lambda e: (e.start_date, e.start_time or datetime.min.time()))
        return events
    
    def search_events(self, search_term: str) -> List[Event]:
        """Search events by title, description, or location."""
        results = []
        search_lower = search_term.lower()
        
        for event in self.events.values():
            if (search_lower in event.title.lower() or
                (event.description and search_lower in event.description.lower()) or
                (event.location and search_lower in event.location.lower()) or
                any(search_lower in tag.lower() for tag in event.tags)):
                results.append(event)
        
        results.sort(key=lambda e: (e.start_date, e.start_time or datetime.min.time()))
        return results