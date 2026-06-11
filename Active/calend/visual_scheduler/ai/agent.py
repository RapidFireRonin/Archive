"""AI Agent for natural language processing of calendar commands."""

import json
import os
from datetime import datetime, date, time
from typing import Dict, Any, List, Optional
from openai import OpenAI
from pydantic import BaseModel, ValidationError

from visual_scheduler.models.events import Event, EventQuery, RecurrenceType, EventPriority


class AgentResponse(BaseModel):
    """Response from the AI agent."""
    action: str
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    events: Optional[List[Event]] = None


class CalendarAgent:
    """AI agent for processing natural language calendar commands."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize the calendar agent."""
        self.client = OpenAI(api_key=api_key or os.getenv('OPENAI_API_KEY'))
        self.system_prompt = self._get_system_prompt()
        self.conversation_history = []  # Store conversation memory
        self.max_history_length = 10  # Limit conversation history size
        self.all_events_cache = []  # Cache of all events for context
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the AI agent."""
        return """
You are an AI assistant that helps manage calendar events. You can create, update, delete, and query events based on natural language commands.

You can handle multiple operations in a single request and should be conversational in your responses.

For MULTIPLE ACTIONS, respond with:
{{
    "actions": [
        {{
            "action": "CREATE_EVENT|UPDATE_EVENT|DELETE_EVENT|QUERY_EVENTS|LIST_EVENTS",
            "parameters": {{...}},
            "message": "Description of this specific action"
        }},
        // ... more actions as needed
    ],
    "conversation_response": "Conversational response to the user's request"
}}

For SINGLE ACTIONS or CONVERSATIONAL QUERIES, respond with:
{{
    "action": "CREATE_EVENT|UPDATE_EVENT|DELETE_EVENT|QUERY_EVENTS|LIST_EVENTS|CONVERSATION",
    "parameters": {{...}},
    "message": "Human-readable description of what will be done",
    "conversation_response": "Conversational response to engage with the user"
}}

For pure conversational responses (questions, greetings, etc.), use:
{{
    "action": "CONVERSATION",
    "parameters": {{}},
    "message": "Conversational response",
    "conversation_response": "Your conversational reply to the user"
}}

For CREATE_EVENT and UPDATE_EVENT, include event details:
- title (required)
- description (optional)
- start_date (YYYY-MM-DD format)
- start_time (HH:MM format, optional)
- end_date (YYYY-MM-DD format, optional)
- end_time (HH:MM format, optional)
- all_day (boolean)
- location (optional)
- priority (low/medium/high/urgent)
- recurrence_type (none/daily/weekly/monthly/yearly)
- recurrence_interval (number, default 1)
- recurrence_end (YYYY-MM-DD format, optional)
- tags (array of strings)

For QUERY_EVENTS, include search parameters:
- start_date, end_date, title_contains, priority, tags, location_contains

For UPDATE_EVENT, include:
- event_id (if known) or search_criteria to find the event
- updates: object containing fields to update

For DELETE_EVENT, include:
- event_id (if known) or search_criteria to identify the event(s)
- For "delete all" requests, use empty search_criteria {{}} to match all events
- For "delete all [type]" requests, use appropriate search_criteria like {{"title_contains": "workout"}}

Example UPDATE_EVENT response:
{{
    "action": "UPDATE_EVENT",
    "parameters": {{
        "search_criteria": {{"title_contains": "meeting"}},
        "updates": {{"start_time": "14:00", "location": "Conference Room A"}}
    }},
    "message": "Updated meeting time and location"
}}

Example DELETE_EVENT response:
{{
    "action": "DELETE_EVENT",
    "parameters": {{
        "search_criteria": {{"title_contains": "dentist"}}
    }},
    "message": "Deleted dentist appointment"
}}

Always infer missing information intelligently:
- If no time specified, assume all-day event
- If no end date/time, assume 1-hour duration for timed events
- Default priority is medium
- Parse relative dates ("tomorrow", "next week", etc.)
- Handle recurring events ("every Monday", "monthly", etc.)

Current date and time: {current_datetime}
""".format(current_datetime=datetime.now().isoformat())
    
    def process_command(self, command: str, existing_events: List[Event] = None) -> AgentResponse:
        """Process a natural language command with conversation memory and full event context."""
        try:
            # Update events cache if provided
            if existing_events is not None:
                self.all_events_cache = existing_events
            
            # Prepare comprehensive event context
            context = self._build_event_context()
            
            # Build messages with conversation history
            messages = [
                {"role": "system", "content": self.system_prompt + context}
            ]
            
            # Add conversation history
            messages.extend(self.conversation_history)
            
            # Add current user message
            messages.append({"role": "user", "content": command})
            
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                temperature=0.1,
                max_tokens=1000
            )
            
            # Parse the AI response
            ai_response = response.choices[0].message.content.strip()
            
            # Try to parse as JSON
            try:
                parsed_response = json.loads(ai_response)
            except json.JSONDecodeError as e:
                # If not valid JSON, try to extract and fix JSON from the response
                import re
                
                # First try to extract JSON from markdown code blocks
                json_match = re.search(r'```(?:json)?\s*\n?({.*?})\s*\n?```', ai_response, re.DOTALL)
                if not json_match:
                    # If no markdown block, try to find raw JSON
                    json_match = re.search(r'\{.*\}', ai_response, re.DOTALL)
                
                if json_match:
                    json_str = json_match.group(1) if json_match.lastindex else json_match.group()
                    try:
                        parsed_response = json.loads(json_str)
                    except json.JSONDecodeError:
                        # Try to fix common JSON issues
                        json_str = self._fix_json_string(json_str)
                        try:
                            parsed_response = json.loads(json_str)
                        except json.JSONDecodeError:
                            raise ValueError(f"Could not parse AI response as JSON. Original error: {str(e)}. Response: {ai_response[:200]}...")
                else:
                    raise ValueError(f"No JSON found in AI response. Response: {ai_response[:200]}...")
            
            # Handle multiple actions
            if 'actions' in parsed_response:
                return self._process_multiple_actions(parsed_response, command)
            
            # Handle single action or conversation
            action = parsed_response.get('action', '').upper()
            parameters = parsed_response.get('parameters', {})
            message = parsed_response.get('message', 'Command processed')
            conversation_response = parsed_response.get('conversation_response', message)
            
            # Store conversation history
            self._add_to_conversation_history(command, conversation_response)
            
            # Validate and process the action
            if action == 'CONVERSATION':
                return AgentResponse(
                    action=action,
                    success=True,
                    message=conversation_response,
                    data={'conversation_response': conversation_response}
                )
            
            elif action == 'CREATE_EVENT':
                event = self._create_event_from_params(parameters)
                return AgentResponse(
                    action=action,
                    success=True,
                    message=conversation_response,
                    events=[event]
                )
            
            elif action == 'UPDATE_EVENT':
                # For updates, we need to identify the event first
                return AgentResponse(
                    action=action,
                    success=True,
                    message=conversation_response,
                    data=parameters
                )
            
            elif action == 'DELETE_EVENT':
                return AgentResponse(
                    action=action,
                    success=True,
                    message=conversation_response,
                    data=parameters
                )
            
            elif action in ['QUERY_EVENTS', 'LIST_EVENTS']:
                query = self._create_query_from_params(parameters)
                return AgentResponse(
                    action=action,
                    success=True,
                    message=conversation_response,
                    data=query.dict(exclude_none=True)
                )
            
            else:
                return AgentResponse(
                    action="UNKNOWN",
                    success=False,
                    message=f"Unknown action: {action}"
                )
        
        except Exception as e:
            # Store error in conversation history
            self._add_to_conversation_history(command, f"Error: {str(e)}")
            return AgentResponse(
                action="ERROR",
                success=False,
                message=f"Error processing command: {str(e)}"
            )
    
    def _process_multiple_actions(self, parsed_response: dict, original_command: str) -> AgentResponse:
        """Process multiple actions from a single command."""
        actions = parsed_response.get('actions', [])
        conversation_response = parsed_response.get('conversation_response', 'Multiple actions completed')
        
        if not actions:
            return AgentResponse(
                action="ERROR",
                success=False,
                message="No actions specified in multiple action request"
            )
        
        all_events = []
        all_data = []
        success_count = 0
        error_messages = []
        
        for action_item in actions:
            try:
                action = action_item.get('action', '').upper()
                parameters = action_item.get('parameters', {})
                action_message = action_item.get('message', 'Action processed')
                
                if action == 'CREATE_EVENT':
                    event = self._create_event_from_params(parameters)
                    all_events.append(event)
                    success_count += 1
                    
                elif action == 'UPDATE_EVENT':
                    all_data.append({
                        'action': action,
                        'parameters': parameters,
                        'message': action_message
                    })
                    success_count += 1
                    
                elif action == 'DELETE_EVENT':
                    # Actually perform the deletion by adding to data for main_window to process
                    all_data.append({
                        'action': action,
                        'parameters': parameters,
                        'message': action_message
                    })
                    success_count += 1
                    
                elif action in ['QUERY_EVENTS', 'LIST_EVENTS']:
                    query = self._create_query_from_params(parameters)
                    all_data.append({
                        'action': action,
                        'query': query.dict(exclude_none=True),
                        'message': action_message
                    })
                    success_count += 1
                    
                else:
                    error_messages.append(f"Unknown action: {action}")
                    
            except Exception as e:
                error_messages.append(f"Error in action {action}: {str(e)}")
        
        # Store conversation history
        self._add_to_conversation_history(original_command, conversation_response)
        
        # Prepare final response
        final_message = conversation_response
        if error_messages:
            final_message += f" (Note: {len(error_messages)} actions failed)"
        
        return AgentResponse(
            action="MULTIPLE_ACTIONS",
            success=success_count > 0,
            message=final_message,
            events=all_events if all_events else None,
            data={
                'actions_completed': success_count,
                'total_actions': len(actions),
                'errors': error_messages,
                'action_details': all_data
            }
        )
    
    def _add_to_conversation_history(self, user_message: str, ai_response: str):
        """Add conversation turn to history with size management."""
        # Add user message
        self.conversation_history.append({"role": "user", "content": user_message})
        
        # Add AI response (extract just the message part if it's JSON)
        try:
            parsed = json.loads(ai_response)
            response_content = parsed.get('message', ai_response)
        except:
            response_content = ai_response
        
        self.conversation_history.append({"role": "assistant", "content": response_content})
        
        # Maintain history size limit (keep system message + recent conversations)
        if len(self.conversation_history) > self.max_history_length * 2:  # *2 for user+assistant pairs
            # Remove oldest conversation pair
            self.conversation_history = self.conversation_history[2:]
    
    def _build_event_context(self) -> str:
        """Build comprehensive event context for the AI."""
        if not self.all_events_cache:
            return "\n\nNo events currently in calendar."
        
        context = "\n\nCurrent Calendar Events:\n"
        
        # Group events by date for better organization
        events_by_date = {}
        for event in self.all_events_cache:
            date_key = event.start_date.strftime("%Y-%m-%d")
            if date_key not in events_by_date:
                events_by_date[date_key] = []
            events_by_date[date_key].append(event)
        
        # Sort dates and build context
        sorted_dates = sorted(events_by_date.keys())
        for date_str in sorted_dates[:30]:  # Limit to next 30 days of events
            context += f"\n{date_str}:\n"
            for event in sorted(events_by_date[date_str], key=lambda e: e.start_time or time(0, 0)):
                context += f"  - {event.title}"
                if event.start_time:
                    context += f" at {event.start_time}"
                if event.location:
                    context += f" ({event.location})"
                if event.description:
                    context += f" - {event.description[:50]}{'...' if len(event.description) > 50 else ''}"
                context += "\n"
        
        # Add summary statistics
        total_events = len(self.all_events_cache)
        upcoming_events = len([e for e in self.all_events_cache if e.start_date >= date.today()])
        context += f"\nTotal events: {total_events}, Upcoming: {upcoming_events}\n"
        
        return context
    
    def update_events_cache(self, events: List[Event]):
        """Update the events cache for context awareness."""
        self.all_events_cache = events
    
    def clear_conversation_history(self):
        """Clear conversation history."""
        self.conversation_history = []
    
    def get_conversation_summary(self) -> str:
        """Get a summary of recent conversation."""
        if not self.conversation_history:
            return "No recent conversation."
        
        summary = "Recent conversation:\n"
        for msg in self.conversation_history[-6:]:  # Last 3 exchanges
            role = "User" if msg["role"] == "user" else "Assistant"
            content = msg["content"][:100] + "..." if len(msg["content"]) > 100 else msg["content"]
            summary += f"{role}: {content}\n"
        
        return summary
    
    def _fix_json_string(self, json_str: str) -> str:
        """Attempt to fix common JSON formatting issues."""
        import re
        
        # Remove any trailing commas before closing braces/brackets
        json_str = re.sub(r',\s*([}\]])', r'\1', json_str)
        
        # Fix unquoted keys (common AI mistake)
        json_str = re.sub(r'(\w+)\s*:', r'"\1":', json_str)
        
        # Fix single quotes to double quotes
        json_str = json_str.replace("'", '"')
        
        # Remove any comments (// or /* */)
        json_str = re.sub(r'//.*?\n', '', json_str)
        json_str = re.sub(r'/\*.*?\*/', '', json_str, flags=re.DOTALL)
        
        return json_str
    
    def _create_event_from_params(self, params: Dict[str, Any]) -> Event:
        """Create an Event object from AI parameters."""
        # Parse dates and times
        start_date = self._parse_date(params.get('start_date'))
        start_time = self._parse_time(params.get('start_time'))
        end_date = self._parse_date(params.get('end_date')) if params.get('end_date') else None
        end_time = self._parse_time(params.get('end_time')) if params.get('end_time') else None
        
        # Handle recurrence
        recurrence_type = RecurrenceType.NONE
        if params.get('recurrence_type'):
            try:
                recurrence_type = RecurrenceType(params['recurrence_type'].lower())
            except ValueError:
                recurrence_type = RecurrenceType.NONE
        
        # Handle priority
        priority = EventPriority.MEDIUM
        if params.get('priority'):
            try:
                priority = EventPriority(params['priority'].lower())
            except ValueError:
                priority = EventPriority.MEDIUM
        
        return Event(
            title=params.get('title', 'Untitled Event'),
            description=params.get('description'),
            start_date=start_date,
            start_time=start_time,
            end_date=end_date,
            end_time=end_time,
            all_day=params.get('all_day', start_time is None),
            location=params.get('location'),
            priority=priority,
            recurrence_type=recurrence_type,
            recurrence_interval=params.get('recurrence_interval', 1),
            recurrence_end=self._parse_date(params.get('recurrence_end')) if params.get('recurrence_end') else None,
            tags=params.get('tags', [])
        )
    
    def _create_query_from_params(self, params: Dict[str, Any]) -> EventQuery:
        """Create an EventQuery object from AI parameters."""
        priority = None
        if params.get('priority'):
            try:
                priority = EventPriority(params['priority'].lower())
            except ValueError:
                priority = None
        
        return EventQuery(
            start_date=self._parse_date(params.get('start_date')),
            end_date=self._parse_date(params.get('end_date')),
            title_contains=params.get('title_contains'),
            priority=priority,
            tags=params.get('tags'),
            location_contains=params.get('location_contains')
        )
    
    def _parse_date(self, date_str: str) -> Optional[date]:
        """Parse a date string into a date object."""
        if not date_str:
            return None
        
        try:
            return datetime.fromisoformat(date_str).date()
        except ValueError:
            try:
                return datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                return None
    
    def _parse_time(self, time_str: str) -> Optional[time]:
        """Parse a time string into a time object."""
        if not time_str:
            return None
        
        try:
            return datetime.strptime(time_str, '%H:%M').time()
        except ValueError:
            try:
                return datetime.strptime(time_str, '%H:%M:%S').time()
            except ValueError:
                return None