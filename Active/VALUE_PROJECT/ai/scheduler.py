from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from models import CalendarEvent, AICommand
import uuid

class ConstraintManager:
    """Manages calendar constraints and validation rules."""
    
    def __init__(self, allow_overlaps: bool = False, work_hours_start: int = 9, work_hours_end: int = 17):
        self.allow_overlaps = allow_overlaps
        self.work_hours_start = work_hours_start
        self.work_hours_end = work_hours_end
    
    def validate_event_time(self, start: datetime, end: datetime) -> tuple[bool, str]:
        """Validate event timing constraints."""
        # Check if end is after start
        if end <= start:
            return False, "End time must be after start time"
        
        # Check if event is too long (more than 24 hours)
        if (end - start).total_seconds() > 24 * 3600:
            return False, "Event cannot be longer than 24 hours"
        
        # Check if event is too short (less than 5 minutes)
        if (end - start).total_seconds() < 300:
            return False, "Event must be at least 5 minutes long"
        
        return True, ""
    
    def check_overlap(self, new_event: CalendarEvent, existing_events: List[CalendarEvent]) -> tuple[bool, List[CalendarEvent]]:
        """Check for overlapping events."""
        overlapping = []
        
        for event in existing_events:
            if event.id != new_event.id and new_event.overlaps_with(event):
                overlapping.append(event)
        
        has_overlap = len(overlapping) > 0
        return has_overlap, overlapping
    
    def suggest_alternative_time(self, desired_start: datetime, duration_minutes: int, existing_events: List[CalendarEvent]) -> Optional[datetime]:
        """Suggest an alternative time slot if the desired time conflicts."""
        duration = timedelta(minutes=duration_minutes)
        
        # Try slots in 30-minute increments for the same day
        current_time = desired_start.replace(minute=0, second=0, microsecond=0)
        end_of_day = current_time.replace(hour=self.work_hours_end)
        
        while current_time + duration <= end_of_day:
            # Check if this slot is free
            temp_event = CalendarEvent(
                id="temp",
                title="temp",
                start=current_time,
                end=current_time + duration
            )
            
            has_overlap, _ = self.check_overlap(temp_event, existing_events)
            if not has_overlap:
                return current_time
            
            current_time += timedelta(minutes=30)
        
        # Try next day if no slot found
        next_day = desired_start.replace(hour=self.work_hours_start, minute=0, second=0, microsecond=0) + timedelta(days=1)
        return self.suggest_alternative_time(next_day, duration_minutes, existing_events)

def process_ai_commands(commands: List[Dict[str, Any]], calendar_state) -> List[bool]:
    """Process a list of AI commands and apply them to the calendar state."""
    results = []
    constraint_manager = ConstraintManager(
        allow_overlaps=calendar_state.settings.allow_overlapping_events,
        work_hours_start=calendar_state.settings.work_hours_start,
        work_hours_end=calendar_state.settings.work_hours_end
    )
    
    for command in commands:
        try:
            result = process_single_command(command, calendar_state, constraint_manager)
            results.append(result)
        except Exception as e:
            print(f"Error processing command {command}: {e}")
            results.append(False)
    
    return results

def process_single_command(command: Dict[str, Any], calendar_state, constraint_manager: ConstraintManager) -> bool:
    """Process a single AI command."""
    action = command.get("action")
    
    if action == "add_event":
        return handle_add_event(command, calendar_state, constraint_manager)
    elif action == "move_event":
        return handle_move_event(command, calendar_state, constraint_manager)
    elif action == "delete_event":
        return handle_delete_event(command, calendar_state)
    elif action == "update_event":
        return handle_update_event(command, calendar_state, constraint_manager)
    elif action == "answer_question":
        return handle_answer_question(command, calendar_state)
    else:
        print(f"Unknown action: {action}")
        return False

def handle_add_event(command: Dict[str, Any], calendar_state, constraint_manager: ConstraintManager) -> bool:
    """Handle add_event command."""
    try:
        # Parse datetime strings
        start_time = datetime.fromisoformat(command["start"].replace('Z', '+00:00'))
        end_time = datetime.fromisoformat(command["end"].replace('Z', '+00:00'))
        
        # Validate timing
        is_valid, error_msg = constraint_manager.validate_event_time(start_time, end_time)
        if not is_valid:
            print(f"Invalid event time: {error_msg}")
            return False
        
        # Create new event
        new_event = CalendarEvent(
            title=command["title"],
            start=start_time,
            end=end_time,
            description=command.get("description", ""),
            color=command.get("color", "blue")
        )
        
        # Check for overlaps
        has_overlap, overlapping_events = constraint_manager.check_overlap(new_event, calendar_state.events)
        
        if has_overlap and not constraint_manager.allow_overlaps:
            # Try to suggest alternative time
            duration_minutes = new_event.duration_minutes()
            alternative_start = constraint_manager.suggest_alternative_time(
                start_time, duration_minutes, calendar_state.events
            )
            
            if alternative_start:
                new_event.start = alternative_start
                new_event.end = alternative_start + timedelta(minutes=duration_minutes)
                print(f"Moved event to alternative time: {alternative_start}")
            else:
                print(f"Cannot schedule event - conflicts with existing events")
                return False
        
        # Add event to calendar
        return calendar_state.add_event(new_event)
        
    except Exception as e:
        print(f"Error adding event: {e}")
        return False

def handle_move_event(command: Dict[str, Any], calendar_state, constraint_manager: ConstraintManager) -> bool:
    """Handle move_event command."""
    try:
        event_id = command["event_id"]
        new_start = datetime.fromisoformat(command["start"].replace('Z', '+00:00'))
        new_end = datetime.fromisoformat(command["end"].replace('Z', '+00:00'))
        
        # Find the event to move
        event_to_move = None
        for event in calendar_state.events:
            if event.id == event_id:
                event_to_move = event
                break
        
        if not event_to_move:
            print(f"Event not found: {event_id}")
            return False
        
        # Validate new timing
        is_valid, error_msg = constraint_manager.validate_event_time(new_start, new_end)
        if not is_valid:
            print(f"Invalid new time: {error_msg}")
            return False
        
        # Create temporary event with new times for overlap checking
        temp_event = CalendarEvent(
            id=event_to_move.id,
            title=event_to_move.title,
            start=new_start,
            end=new_end,
            description=event_to_move.description,
            color=event_to_move.color
        )
        
        # Check for overlaps (excluding the event being moved)
        other_events = [e for e in calendar_state.events if e.id != event_id]
        has_overlap, overlapping_events = constraint_manager.check_overlap(temp_event, other_events)
        
        if has_overlap and not constraint_manager.allow_overlaps:
            print(f"Cannot move event - would conflict with existing events")
            return False
        
        # Move the event
        return calendar_state.move_event(event_id, new_start, new_end)
        
    except Exception as e:
        print(f"Error moving event: {e}")
        return False

def handle_delete_event(command: Dict[str, Any], calendar_state) -> bool:
    """Handle delete_event command."""
    try:
        event_id = command["event_id"]
        return calendar_state.remove_event(event_id)
        
    except Exception as e:
        print(f"Error deleting event: {e}")
        return False

def handle_update_event(command: Dict[str, Any], calendar_state, constraint_manager: ConstraintManager) -> bool:
    """Handle update_event command."""
    try:
        event_id = command["event_id"]
        
        # Find the event to update
        event_to_update = None
        for event in calendar_state.events:
            if event.id == event_id:
                event_to_update = event
                break
        
        if not event_to_update:
            print(f"Event not found: {event_id}")
            return False
        
        # Update fields
        if "title" in command:
            event_to_update.title = command["title"]
        
        if "description" in command:
            event_to_update.description = command["description"]
        
        if "color" in command:
            event_to_update.color = command["color"]
        
        # Handle time updates
        if "start" in command or "end" in command:
            new_start = event_to_update.start
            new_end = event_to_update.end
            
            if "start" in command:
                new_start = datetime.fromisoformat(command["start"].replace('Z', '+00:00'))
            
            if "end" in command:
                new_end = datetime.fromisoformat(command["end"].replace('Z', '+00:00'))
            
            # Validate new timing
            is_valid, error_msg = constraint_manager.validate_event_time(new_start, new_end)
            if not is_valid:
                print(f"Invalid updated time: {error_msg}")
                return False
            
            # Check for overlaps
            temp_event = CalendarEvent(
                id=event_to_update.id,
                title=event_to_update.title,
                start=new_start,
                end=new_end,
                description=event_to_update.description,
                color=event_to_update.color
            )
            
            other_events = [e for e in calendar_state.events if e.id != event_id]
            has_overlap, overlapping_events = constraint_manager.check_overlap(temp_event, other_events)
            
            if has_overlap and not constraint_manager.allow_overlaps:
                print(f"Cannot update event - would conflict with existing events")
                return False
            
            event_to_update.start = new_start
            event_to_update.end = new_end
        
        # Save updated event
        return calendar_state.update_event(event_to_update)
        
    except Exception as e:
        print(f"Error updating event: {e}")
        return False

def find_available_slots(start_date: datetime, end_date: datetime, duration_minutes: int, existing_events: List[CalendarEvent], work_hours_start: int = 9, work_hours_end: int = 17) -> List[tuple[datetime, datetime]]:
    """Find available time slots within a date range."""
    available_slots = []
    current_date = start_date.replace(hour=work_hours_start, minute=0, second=0, microsecond=0)
    duration = timedelta(minutes=duration_minutes)
    
    while current_date.date() <= end_date.date():
        # Check each 30-minute slot during work hours
        slot_start = current_date.replace(hour=work_hours_start)
        day_end = current_date.replace(hour=work_hours_end)
        
        while slot_start + duration <= day_end:
            slot_end = slot_start + duration
            
            # Check if this slot conflicts with any existing event
            temp_event = CalendarEvent(
                id="temp",
                title="temp",
                start=slot_start,
                end=slot_end
            )
            
            has_conflict = any(temp_event.overlaps_with(event) for event in existing_events)
            
            if not has_conflict:
                available_slots.append((slot_start, slot_end))
            
            slot_start += timedelta(minutes=30)
        
        current_date += timedelta(days=1)
    
    return available_slots

def handle_answer_question(command: Dict[str, Any], calendar_state) -> bool:
    """Handle answer_question commands by generating an AI response."""
    try:
        from openai import OpenAI
        import os
        from datetime import datetime, timedelta
        
        question = command.get("question", "")
        context = command.get("context", "")
        
        # If response is already provided, use it
        if "response" in command:
            calendar_state._ai_response = command["response"]
            return True
        
        # Check if OpenAI API key is available
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            # Inform user that OpenAI API key is needed for AI responses
            calendar_state._ai_response = "To get AI-powered responses, please set your OPENAI_API_KEY environment variable. Without it, I can only provide basic calendar information."
            return True
        
        # Generate AI response using OpenAI
        client = OpenAI(api_key=api_key)
        
        # Get current date/time for context
        now = datetime.now()
        today_str = now.strftime("%A, %B %d, %Y")
        current_time = now.strftime("%I:%M %p")
        
        # Build comprehensive context from SQL database
        events_today = []
        events_upcoming = []
        events_this_week = []
        events_past = []
        
        # Get start and end of current week
        week_start = now - timedelta(days=now.weekday())
        week_end = week_start + timedelta(days=6)
        
        for event in calendar_state.events:
            if event.start.date() == now.date():
                events_today.append(event)
            elif event.start.date() > now.date():
                events_upcoming.append(event)
            elif week_start.date() <= event.start.date() <= week_end.date():
                events_this_week.append(event)
            elif event.start.date() < now.date():
                events_past.append(event)
        
        # Create detailed context with SQL data
        context_parts = [
            f"Current date and time: {today_str} at {current_time}",
            f"Total events in database: {len(calendar_state.events)}",
            f"Events today ({len(events_today)}): {', '.join([f'{e.title} at {e.start.strftime('%H:%M')}' for e in events_today]) if events_today else 'None'}",
            f"Events this week ({len(events_this_week)}): {', '.join([f'{e.title} on {e.start.strftime('%A')}' for e in events_this_week]) if events_this_week else 'None'}",
            f"Upcoming events ({len(events_upcoming)}): {', '.join([f'{e.title} on {e.start.strftime('%m/%d at %H:%M')}' for e in events_upcoming[:5]]) if events_upcoming else 'None'}",
            f"Past events count: {len(events_past)}"
        ]
        
        if context:
            context_parts.append(f"Additional context: {context}")
        
        full_context = "\n".join(context_parts)
        
        # Generate response
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": "You are NovaCal, an intelligent calendar assistant with access to the user's complete calendar database. Use the provided SQL data context to answer questions accurately and comprehensively. You can provide insights about scheduling patterns, event counts, time management, and detailed calendar information. Always reference specific data from the database when relevant."
                },
                {
                    "role": "user",
                    "content": f"Question: {question}\n\nContext:\n{full_context}"
                }
            ],
            temperature=0.3,
            max_tokens=200
        )
        
        ai_response = response.choices[0].message.content.strip()
        calendar_state._ai_response = ai_response
        return True
        
    except Exception as e:
        print(f"Error generating AI response: {e}")
        # Fallback response - inform user about the issue
        calendar_state._ai_response = f"I encountered an error while processing your question: {str(e)}. Please check your OPENAI_API_KEY configuration."
        return True

def generate_basic_answer(question: str, calendar_state) -> str:
    """Generate a basic answer without AI when OpenAI API is not available."""
    from datetime import datetime, timedelta
    
    question_lower = question.lower()
    now = datetime.now()
    
    # Count events today
    events_today = [e for e in calendar_state.events if e.start.date() == now.date()]
    
    # Count upcoming events
    events_upcoming = [e for e in calendar_state.events if e.start.date() > now.date()]
    
    if "today" in question_lower:
        if events_today:
            event_list = ", ".join([e.title for e in events_today])
            return f"You have {len(events_today)} event(s) today: {event_list}"
        else:
            return "You have no events scheduled for today."
    
    elif "tomorrow" in question_lower:
        tomorrow = now.date() + timedelta(days=1)
        events_tomorrow = [e for e in calendar_state.events if e.start.date() == tomorrow]
        if events_tomorrow:
            event_list = ", ".join([e.title for e in events_tomorrow])
            return f"You have {len(events_tomorrow)} event(s) tomorrow: {event_list}"
        else:
            return "You have no events scheduled for tomorrow."
    
    elif "week" in question_lower or "upcoming" in question_lower:
        if events_upcoming:
            next_few = events_upcoming[:3]
            event_list = ", ".join([f"{e.title} on {e.start.strftime('%m/%d')}" for e in next_few])
            return f"Your upcoming events include: {event_list}"
        else:
            return "You have no upcoming events scheduled."
    
    elif "how many" in question_lower:
        total_events = len(calendar_state.events)
        return f"You have {total_events} total events in your calendar."
    
    else:
        return "I can help you with questions about your calendar events. Try asking about 'today', 'tomorrow', or 'upcoming events'."