from openai import OpenAI
import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from models import CalendarEvent, AICommand

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

SYSTEM_PROMPT = """
You are NovaCal, an AI calendar assistant with contextual memory. You can either:
1. Parse requests into calendar commands (for scheduling, moving, deleting events)
2. Answer questions about the current schedule

For QUESTIONS about the schedule, return a single command with:
- action: "answer_question"
- response: Your natural language answer about the schedule

For CALENDAR OPERATIONS, use these commands:
1. add_event: Create a new calendar event
2. move_event: Move an existing event to a new time
3. delete_event: Delete an existing event
4. update_event: Modify an existing event's details
5. find_time: Find available time slots

For add_event commands, you must include:
- action: "add_event" (REQUIRED)
- title: Event title
- start: ISO datetime string (YYYY-MM-DDTHH:MM:SS)
- end: ISO datetime string (YYYY-MM-DDTHH:MM:SS)
- description: Optional description

For move_event commands, you must include:
- action: "move_event" (REQUIRED)
- event_id: ID of the event to move
- start: New start time (ISO datetime string)
- end: New end time (ISO datetime string)

For delete_event commands, you must include:
- action: "delete_event" (REQUIRED)
- event_id: ID of the event to delete

For update_event commands, you must include:
- action: "update_event" (REQUIRED)
- event_id: ID of the event to update
- Any fields to update (title, start, end, description)

For answer_question commands, you must include:
- action: "answer_question" (REQUIRED)
- response: Natural language answer based on the existing events

CONTEXTUAL UNDERSTANDING:
- When user says "delete them both" or "delete those", look for events mentioned in recent context
- When user refers to "that meeting" or "the appointment", match by title keywords
- For ambiguous references, prefer events from the current day or recently mentioned timeframe
- If multiple events match, delete all matching events
- Be smart about pronouns and contextual references

Important rules:
1. Always return valid JSON array of command objects
2. EVERY command object MUST have an "action" field
3. Use current date/time context when parsing relative times
4. Default to 1-hour duration if not specified
5. Use 24-hour format for times
6. Be smart about interpreting "tomorrow", "next week", "Monday", etc.
7. For questions, provide helpful answers based on the existing events
8. For recurring events, create individual events for now
9. CONTEXTUAL MEMORY: Remember events mentioned in previous responses and use that context for follow-up commands

Current date and time: {current_datetime}

Existing events context:
{events_context}

Example response for "Schedule a meeting tomorrow at 2 PM":
[{{
    "action": "add_event",
    "title": "Meeting",
    "start": "2025-07-13T14:00:00",
    "end": "2025-07-13T15:00:00",
    "description": "Meeting scheduled for tomorrow at 2 PM"
}}]

Example response for "What do I have scheduled tomorrow?":
[{{
    "action": "answer_question",
    "response": "Tomorrow you have: Meeting from 2:00 PM to 3:00 PM. That's all for tomorrow!"
}}]

Example response for "delete them both" (after listing events):
[{{
    "action": "delete_event",
    "event_id": "event_id_1"
}}, {{
    "action": "delete_event",
    "event_id": "event_id_2"
}}]

Respond ONLY with a JSON array of commands. No explanations or additional text.
"""

def parse_intent(user_input: str, existing_events: List[CalendarEvent], conversation_context: str = "") -> List[Dict[str, Any]]:
    """Parse natural language input and return structured commands with contextual awareness."""
    try:
        # Prepare context
        current_datetime = datetime.now().isoformat()
        events_context = format_events_context(existing_events)
        
        # Enhanced context with conversation history
        enhanced_context = events_context
        if conversation_context:
            enhanced_context += f"\n\nRecent conversation context:\n{conversation_context}"
        
        # Format the system prompt with context
        formatted_prompt = SYSTEM_PROMPT.format(
            current_datetime=current_datetime,
            events_context=enhanced_context
        )
        
        # Call OpenAI API
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": formatted_prompt},
                    {"role": "user", "content": user_input}
                ],
                temperature=0.1,
                max_tokens=500
            )
        except Exception as api_error:
            # API call failed, use fallback
            return parse_contextual_fallback(user_input, existing_events, conversation_context)
        
        # Parse response
        content = response.choices[0].message.content.strip()
        
        # Try to parse as JSON
        try:
            commands = json.loads(content)
            
            # Ensure commands is a list
            if isinstance(commands, dict):
                commands = [commands]
            elif not isinstance(commands, list):
                return parse_contextual_fallback(user_input, existing_events, conversation_context)
            
            # Enhanced command processing with contextual resolution
            fixed_commands = []
            for command in commands:
                if isinstance(command, dict):
                    # If action is missing, try to infer it
                    if "action" not in command:
                        if "title" in command and "start" in command:
                            command["action"] = "add_event"
                        else:
                            continue
                    
                    # Enhanced contextual resolution for delete commands
                    if command["action"] == "delete_event" and "event_id" not in command:
                        # Try to resolve from context
                        resolved_events = resolve_contextual_events(user_input, existing_events, conversation_context)
                        for event in resolved_events:
                            fixed_commands.append({
                                "action": "delete_event",
                                "event_id": event.id
                            })
                        continue
                    
                    fixed_commands.append(command)
            
            # Enhance commands with better context resolution
            return enhance_commands_with_context(fixed_commands, existing_events)
            
        except json.JSONDecodeError:
            # JSON parsing failed, use fallback
            return parse_contextual_fallback(user_input, existing_events, conversation_context)
            
    except Exception:
        # Any other error, use fallback
        return parse_contextual_fallback(user_input, existing_events, conversation_context)

def format_events_context(events: List[CalendarEvent], max_events: int = 10) -> str:
    """Format existing events for context in the prompt."""
    if not events:
        return "No existing events."
    
    # Sort events by start time and take the most recent/upcoming ones
    now = datetime.now()
    upcoming_events = [
        event for event in events 
        if event.end > now
    ][:max_events]
    
    if not upcoming_events:
        return "No upcoming events."
    
    context_lines = []
    for event in upcoming_events:
        context_lines.append(
            f"- {event.title} ({event.id[:8]}): {event.start.strftime('%Y-%m-%d %H:%M')} to {event.end.strftime('%Y-%m-%d %H:%M')}"
        )
    
    return "\n".join(context_lines)

def validate_command(command: Dict[str, Any]) -> bool:
    """Validate a command structure."""
    if not isinstance(command, dict) or "action" not in command:
        return False
    
    action = command["action"]
    
    if action == "add_event":
        required_fields = ["title", "start", "end"]
        return all(field in command for field in required_fields)
    
    elif action == "move_event":
        required_fields = ["event_id", "start", "end"]
        return all(field in command for field in required_fields)
    
    elif action == "delete_event":
        return "event_id" in command
    
    elif action == "update_event":
        return "event_id" in command
    
    elif action == "answer_question":
        return "question" in command or "response" in command
    
    return False

def parse_datetime(datetime_str: str) -> Optional[datetime]:
    """Parse datetime string with multiple format support."""
    formats = [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d"
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(datetime_str, fmt)
        except ValueError:
            continue
    
    return None

def enhance_commands_with_context(commands: List[Dict[str, Any]], existing_events: List[CalendarEvent]) -> List[Dict[str, Any]]:
    """Enhance commands with additional context and validation."""
    enhanced_commands = []
    
    for command in commands:
        if not validate_command(command):
            continue
        
        # Add default duration for add_event if end time is missing
        if command["action"] == "add_event" and "end" not in command and "start" in command:
            start_time = parse_datetime(command["start"])
            if start_time:
                end_time = start_time + timedelta(hours=1)
                command["end"] = end_time.isoformat()
        
        # Resolve event IDs for move/delete commands
        if command["action"] in ["move_event", "delete_event", "update_event"]:
            event_id = command.get("event_id")
            if event_id and len(event_id) < 10:  # Partial ID
                # Try to find matching event by partial ID or title
                matching_event = find_event_by_partial_id_or_title(event_id, existing_events)
                if matching_event:
                    command["event_id"] = matching_event.id
        
        enhanced_commands.append(command)
    
    return enhanced_commands

def find_event_by_partial_id_or_title(query: str, events: List[CalendarEvent]) -> Optional[CalendarEvent]:
    """Find an event by partial ID or title match."""
    query_lower = query.lower()
    
    # First try partial ID match
    for event in events:
        if event.id.startswith(query) or event.id[:8] == query:
            return event
    
    # Then try title match
    for event in events:
        if query_lower in event.title.lower():
            return event
    
    return None

def resolve_contextual_events(user_input: str, existing_events: List[CalendarEvent], conversation_context: str = "") -> List[CalendarEvent]:
    """Resolve events from contextual references like 'them both', 'those events', etc."""
    user_lower = user_input.lower()
    resolved_events = []
    
    # Look for contextual deletion keywords
    if any(phrase in user_lower for phrase in ["delete them", "remove them", "delete those", "remove those", "delete both", "remove both"]):
        # Try to find events mentioned in conversation context
        if conversation_context:
            context_lower = conversation_context.lower()
            # Look for event titles mentioned in recent context
            for event in existing_events:
                if event.title.lower() in context_lower:
                    resolved_events.append(event)
        
        # If no context, look for events on the current day
        if not resolved_events:
            today = datetime.now().date()
            for event in existing_events:
                if event.start.date() == today:
                    resolved_events.append(event)
    
    # Look for specific event references
    elif any(phrase in user_lower for phrase in ["delete that", "remove that", "delete the", "remove the"]):
        # Try to match by keywords in the user input
        for event in existing_events:
            event_words = event.title.lower().split()
            user_words = user_input.lower().split()
            if any(word in user_words for word in event_words):
                resolved_events.append(event)
                break  # Only take the first match for "that" references
    
    return resolved_events

def parse_contextual_fallback(user_input: str, existing_events: List[CalendarEvent], conversation_context: str = "") -> List[Dict[str, Any]]:
    """Fallback parsing when AI fails, with contextual awareness."""
    user_lower = user_input.lower()
    print(f"DEBUG: Fallback parsing for: '{user_input}'")
    
    # Handle question requests
    question_phrases = ["what", "when", "today", "tomorrow", "this week", "next week", "scheduled", "happening", "do i have"]
    is_question = any(phrase in user_lower for phrase in question_phrases)
    print(f"DEBUG: Is question: {is_question}")
    
    if is_question:
        print(f"DEBUG: Generating fallback answer...")
        return generate_fallback_answer(user_input, existing_events)
    
    # Handle deletion requests
    elif any(word in user_lower for word in ["delete", "remove", "cancel"]):
        resolved_events = resolve_contextual_events(user_input, existing_events, conversation_context)
        if resolved_events:
            return [{"action": "delete_event", "event_id": event.id} for event in resolved_events]
    
    # Handle scheduling requests
    elif any(word in user_lower for word in ["schedule", "add", "create", "book"]):
        now = datetime.now()
        return [{
            "action": "add_event",
            "title": "New Event",
            "start": now.replace(minute=0, second=0, microsecond=0).isoformat(),
            "end": (now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).isoformat(),
            "description": f"Created from: {user_input}"
        }]
    
    return []

def generate_fallback_answer(user_input: str, existing_events: List[CalendarEvent]) -> List[Dict[str, Any]]:
    """Generate a fallback answer_question command when AI parsing fails."""
    return [{
        "action": "answer_question",
        "question": user_input,
        "context": format_events_context(existing_events)
    }]

def create_fallback_commands(user_input: str) -> List[Dict[str, Any]]:
    """Create fallback commands when AI parsing fails."""
    # Simple keyword-based fallback
    user_lower = user_input.lower()
    
    if any(word in user_lower for word in ["schedule", "add", "create", "book"]):
        # Try to extract a simple event
        now = datetime.now()
        return [{
            "action": "add_event",
            "title": "New Event",
            "start": now.replace(minute=0, second=0, microsecond=0).isoformat(),
            "end": (now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).isoformat(),
            "description": f"Created from: {user_input}"
        }]
    
    return []