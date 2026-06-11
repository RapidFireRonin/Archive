#!/usr/bin/env python3
"""Demo script to showcase Visual Scheduler capabilities."""

import sys
import os
from datetime import date, time, datetime, timedelta
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from visual_scheduler.models.events import Event, EventPriority, RecurrenceType
from visual_scheduler.scheduler.backend import SchedulerBackend
from visual_scheduler.ai.agent import CalendarAgent

def demo_backend():
    """Demonstrate the scheduler backend functionality."""
    print("🗓️  Visual Scheduler Backend Demo")
    print("=" * 40)
    
    # Initialize backend
    scheduler = SchedulerBackend()
    
    # Create sample events
    print("\n📝 Creating sample events...")
    
    # Meeting event
    meeting = Event(
        title="Team Standup",
        description="Daily team synchronization meeting",
        start_date=date.today() + timedelta(days=1),
        start_time=time(9, 0),
        end_time=time(9, 30),
        location="Conference Room A",
        priority=EventPriority.HIGH,
        recurrence_type=RecurrenceType.DAILY,
        recurrence_interval=1,
        recurrence_end=date.today() + timedelta(days=30),
        tags=["work", "meeting"]
    )
    
    meeting_id = scheduler.create_event(meeting)
    print(f"✅ Created recurring meeting: {meeting.title} (ID: {meeting_id})")
    
    # Appointment event
    appointment = Event(
        title="Doctor Appointment",
        description="Annual checkup",
        start_date=date.today() + timedelta(days=3),
        start_time=time(14, 30),
        end_time=time(15, 30),
        location="Medical Center",
        priority=EventPriority.MEDIUM,
        tags=["health", "personal"]
    )
    
    appointment_id = scheduler.create_event(appointment)
    print(f"✅ Created appointment: {appointment.title} (ID: {appointment_id})")
    
    # All-day event
    birthday = Event(
        title="Sarah's Birthday",
        description="Don't forget to call!",
        start_date=date.today() + timedelta(days=7),
        all_day=True,
        priority=EventPriority.LOW,
        tags=["personal", "birthday"]
    )
    
    birthday_id = scheduler.create_event(birthday)
    print(f"✅ Created all-day event: {birthday.title} (ID: {birthday_id})")
    
    # Query events
    print("\n🔍 Querying events...")
    
    # Get events for next week
    start_date = date.today()
    end_date = date.today() + timedelta(days=7)
    events = scheduler.get_events_for_date_range(start_date, end_date)
    
    print(f"\n📅 Events from {start_date} to {end_date}:")
    for event in events:
        time_str = ""
        if event.all_day:
            time_str = " (All day)"
        elif event.start_time:
            time_str = f" at {event.start_time.strftime('%I:%M %p')}"
        
        print(f"  • {event.title} - {event.start_date}{time_str}")
        if event.location:
            print(f"    📍 {event.location}")
        if event.tags:
            print(f"    🏷️  {', '.join(event.tags)}")
    
    print(f"\n📊 Total events found: {len(events)}")
    
    return scheduler

def demo_ai_agent():
    """Demonstrate the AI agent functionality (requires OpenAI API key)."""
    print("\n🤖 AI Agent Demo")
    print("=" * 40)
    
    if not os.getenv('OPENAI_API_KEY'):
        print("⚠️  OpenAI API key not found. Skipping AI demo.")
        print("   Set OPENAI_API_KEY environment variable to test AI features.")
        return
    
    try:
        agent = CalendarAgent()
        
        # Test commands
        test_commands = [
            "Schedule a lunch meeting tomorrow at 12 PM",
            "Create a weekly team review every Friday at 3 PM",
            "Show me all events for next week"
        ]
        
        for command in test_commands:
            print(f"\n💬 Command: '{command}'")
            response = agent.process_command(command)
            
            if response.success:
                print(f"✅ {response.message}")
                if response.action == "CREATE_EVENT" and response.events:
                    event = response.events[0]
                    print(f"   📝 Event: {event.title}")
                    print(f"   📅 Date: {event.start_date}")
                    if event.start_time:
                        print(f"   ⏰ Time: {event.start_time}")
            else:
                print(f"❌ {response.message}")
    
    except Exception as e:
        print(f"❌ AI Agent error: {e}")
        print("   This might be due to API key issues or network connectivity.")

def main():
    """Run the demo."""
    print("🚀 Visual Scheduler - Feature Demo")
    print("" + "=" * 50)
    
    try:
        # Demo backend functionality
        scheduler = demo_backend()
        
        # Demo AI agent (if API key available)
        demo_ai_agent()
        
        print("\n🎉 Demo completed successfully!")
        print("\n💡 To run the full GUI application:")
        print("   python run.py")
        print("\n📚 For more information, see README.md")
        
    except Exception as e:
        print(f"❌ Demo error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())