import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

class CalendarManager:
    def __init__(self, data_file: str = "calendar_data.json"):
        self.data_file = data_file
        self.events = self.load_events()
    
    def load_events(self) -> List[Dict[str, Any]]:
        """Load events from JSON file"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                return []
        return []
    
    def save_events(self):
        """Save events to JSON file"""
        with open(self.data_file, 'w') as f:
            json.dump(self.events, f, indent=2, default=str)
    
    def schedule_meetings(self, title: str, date: str, time: str, duration: int = 60, 
                         attendees: List[str] = None, description: str = "") -> Dict[str, Any]:
        """Schedule a new meeting"""
        try:
            # Parse date and time
            meeting_datetime = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
            end_datetime = meeting_datetime + timedelta(minutes=duration)
            
            # Check for conflicts
            conflicts = self.check_conflicts(meeting_datetime, end_datetime)
            if conflicts:
                return {
                    "success": False,
                    "message": f"Scheduling conflict detected with: {', '.join([c['title'] for c in conflicts])}",
                    "conflicts": conflicts
                }
            
            # Create meeting event
            event = {
                "id": len(self.events) + 1,
                "type": "meeting",
                "title": title,
                "description": description,
                "start_datetime": meeting_datetime.isoformat(),
                "end_datetime": end_datetime.isoformat(),
                "attendees": attendees or [],
                "created_at": datetime.now().isoformat()
            }
            
            self.events.append(event)
            self.save_events()
            
            return {
                "success": True,
                "message": f"Meeting '{title}' scheduled for {date} at {time}",
                "event": event
            }
            
        except ValueError as e:
            return {
                "success": False,
                "message": f"Invalid date/time format. Use YYYY-MM-DD for date and HH:MM for time. Error: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error scheduling meeting: {str(e)}"
            }
    
    def create_events(self, title: str, date: str, time: str = None, 
                     duration: int = 60, event_type: str = "event", 
                     description: str = "") -> Dict[str, Any]:
        """Create a new calendar event"""
        try:
            if time:
                # Timed event
                event_datetime = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
                end_datetime = event_datetime + timedelta(minutes=duration)
            else:
                # All-day event
                event_datetime = datetime.strptime(date, "%Y-%m-%d")
                end_datetime = event_datetime + timedelta(days=1)
            
            # Check for conflicts (only for timed events)
            if time:
                conflicts = self.check_conflicts(event_datetime, end_datetime)
                if conflicts:
                    return {
                        "success": False,
                        "message": f"Scheduling conflict detected with: {', '.join([c['title'] for c in conflicts])}",
                        "conflicts": conflicts
                    }
            
            # Create event
            event = {
                "id": len(self.events) + 1,
                "type": event_type,
                "title": title,
                "description": description,
                "start_datetime": event_datetime.isoformat(),
                "end_datetime": end_datetime.isoformat(),
                "all_day": time is None,
                "created_at": datetime.now().isoformat()
            }
            
            self.events.append(event)
            self.save_events()
            
            return {
                "success": True,
                "message": f"Event '{title}' created for {date}" + (f" at {time}" if time else " (all day)"),
                "event": event
            }
            
        except ValueError as e:
            return {
                "success": False,
                "message": f"Invalid date/time format. Use YYYY-MM-DD for date and HH:MM for time. Error: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error creating event: {str(e)}"
            }
    
    def manage_appointments(self, action: str, appointment_id: int = None, 
                          **kwargs) -> Dict[str, Any]:
        """Manage appointments (view, update, delete)"""
        try:
            if action.lower() == "list" or action.lower() == "view":
                return self.list_appointments()
            
            elif action.lower() == "delete":
                if appointment_id is None:
                    return {"success": False, "message": "Appointment ID required for deletion"}
                return self.delete_appointment(appointment_id)
            
            elif action.lower() == "update":
                if appointment_id is None:
                    return {"success": False, "message": "Appointment ID required for update"}
                return self.update_appointment(appointment_id, **kwargs)
            
            elif action.lower() == "search":
                query = kwargs.get("query", "")
                return self.search_appointments(query)
            
            else:
                return {
                    "success": False,
                    "message": f"Unknown action '{action}'. Available actions: list, view, delete, update, search"
                }
                
        except Exception as e:
            return {
                "success": False,
                "message": f"Error managing appointments: {str(e)}"
            }
    
    def check_conflicts(self, start_time: datetime, end_time: datetime) -> List[Dict[str, Any]]:
        """Check for scheduling conflicts"""
        conflicts = []
        for event in self.events:
            if event.get("all_day", False):
                continue  # Skip all-day events for conflict checking
                
            event_start = datetime.fromisoformat(event["start_datetime"])
            event_end = datetime.fromisoformat(event["end_datetime"])
            
            # Check if times overlap
            if (start_time < event_end and end_time > event_start):
                conflicts.append(event)
        
        return conflicts
    
    def list_appointments(self) -> Dict[str, Any]:
        """List all appointments/events"""
        if not self.events:
            return {
                "success": True,
                "message": "No appointments found",
                "events": []
            }
        
        # Sort events by start time
        sorted_events = sorted(self.events, key=lambda x: x["start_datetime"])
        
        return {
            "success": True,
            "message": f"Found {len(sorted_events)} appointments",
            "events": sorted_events
        }
    
    def delete_appointment(self, appointment_id: int) -> Dict[str, Any]:
        """Delete an appointment"""
        for i, event in enumerate(self.events):
            if event["id"] == appointment_id:
                deleted_event = self.events.pop(i)
                self.save_events()
                return {
                    "success": True,
                    "message": f"Deleted appointment: {deleted_event['title']}",
                    "deleted_event": deleted_event
                }
        
        return {
            "success": False,
            "message": f"Appointment with ID {appointment_id} not found"
        }
    
    def update_appointment(self, appointment_id: int, **kwargs) -> Dict[str, Any]:
        """Update an appointment"""
        for event in self.events:
            if event["id"] == appointment_id:
                # Update allowed fields
                updatable_fields = ["title", "description", "start_datetime", "end_datetime"]
                updated_fields = []
                
                for field, value in kwargs.items():
                    if field in updatable_fields and value is not None:
                        event[field] = value
                        updated_fields.append(field)
                
                if updated_fields:
                    event["updated_at"] = datetime.now().isoformat()
                    self.save_events()
                    return {
                        "success": True,
                        "message": f"Updated appointment: {', '.join(updated_fields)}",
                        "event": event
                    }
                else:
                    return {
                        "success": False,
                        "message": "No valid fields provided for update"
                    }
        
        return {
            "success": False,
            "message": f"Appointment with ID {appointment_id} not found"
        }
    
    def search_appointments(self, query: str) -> Dict[str, Any]:
        """Search appointments by title or description"""
        if not query:
            return {"success": False, "message": "Search query cannot be empty"}
        
        query_lower = query.lower()
        matching_events = []
        
        for event in self.events:
            if (query_lower in event["title"].lower() or 
                query_lower in event.get("description", "").lower()):
                matching_events.append(event)
        
        return {
            "success": True,
            "message": f"Found {len(matching_events)} matching appointments",
            "events": matching_events
        }

# Global calendar manager instance
calendar_manager = CalendarManager()

# Convenience functions for agent use
def schedule_meetings(title: str, date: str, time: str, duration: int = 60, 
                     attendees: List[str] = None, description: str = "") -> str:
    """Schedule a meeting - returns formatted string for agent response"""
    result = calendar_manager.schedule_meetings(title, date, time, duration, attendees, description)
    return json.dumps(result, indent=2)

def create_events(title: str, date: str, time: str = None, duration: int = 60, 
                 event_type: str = "event", description: str = "") -> str:
    """Create an event - returns formatted string for agent response"""
    result = calendar_manager.create_events(title, date, time, duration, event_type, description)
    return json.dumps(result, indent=2)

def manage_appointments(action: str, appointment_id: int = None, **kwargs) -> str:
    """Manage appointments - returns formatted string for agent response"""
    result = calendar_manager.manage_appointments(action, appointment_id, **kwargs)
    return json.dumps(result, indent=2)