from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
import uuid

class CalendarEvent(BaseModel):
    """Calendar event data model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    start: datetime
    end: datetime
    description: Optional[str] = ""
    recurrence: Optional[str] = None  # RRULE format for recurring events
    color: Optional[str] = "blue"  # Color theme for the event
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def to_dict(self) -> dict:
        """Convert to dictionary for database storage."""
        return {
            "id": self.id,
            "title": self.title,
            "start": self.start.isoformat(),
            "end": self.end.isoformat(),
            "description": self.description,
            "recurrence": self.recurrence,
            "color": self.color
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "CalendarEvent":
        """Create from dictionary loaded from database."""
        return cls(
            id=data["id"],
            title=data["title"],
            start=datetime.fromisoformat(data["start"]),
            end=datetime.fromisoformat(data["end"]),
            description=data.get("description", ""),
            recurrence=data.get("recurrence"),
            color=data.get("color", "blue")
        )
    
    def duration_minutes(self) -> int:
        """Get event duration in minutes."""
        return int((self.end - self.start).total_seconds() / 60)
    
    def overlaps_with(self, other: "CalendarEvent") -> bool:
        """Check if this event overlaps with another event."""
        return (self.start < other.end) and (self.end > other.start)

class Settings(BaseModel):
    """Application settings."""
    work_hours_start: int = 9  # 9 AM
    work_hours_end: int = 17   # 5 PM
    default_event_duration: int = 60  # minutes
    time_zone: str = "UTC"
    week_starts_on: int = 0  # 0 = Sunday, 1 = Monday
    allow_overlapping_events: bool = False
    
class ChatMessage(BaseModel):
    """Chat message for AI interaction."""
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    
class AICommand(BaseModel):
    """AI command structure for calendar operations."""
    action: str  # add_event, move_event, delete_event, etc.
    title: Optional[str] = None
    start: Optional[str] = None  # ISO format datetime string
    end: Optional[str] = None
    event_id: Optional[str] = None
    description: Optional[str] = None
    recurrence: Optional[str] = None
    
    def to_event(self) -> Optional[CalendarEvent]:
        """Convert command to CalendarEvent if it's an add_event command."""
        if self.action == "add_event" and self.title and self.start and self.end:
            return CalendarEvent(
                title=self.title,
                start=datetime.fromisoformat(self.start),
                end=datetime.fromisoformat(self.end),
                description=self.description or "",
                recurrence=self.recurrence
            )
        return None