#!/usr/bin/env python3
"""
Test script to verify multiple event deletion functionality.
"""

import sys
import os
from datetime import datetime, date

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from visual_scheduler.scheduler.backend import SchedulerBackend
from visual_scheduler.ai.agent import CalendarAgent
from visual_scheduler.models.events import Event

def test_multiple_delete():
    """Test multiple event deletion functionality."""
    print("Testing Multiple Event Deletion...")
    print("=" * 50)
    
    # Initialize components
    scheduler = SchedulerBackend()
    ai_agent = CalendarAgent(scheduler)
    
    # Create some test events
    print("\n1. Creating test events...")
    test_events = [
        Event(
            title="Morning Workout",
            start_date=date(2024, 1, 15),
            start_time="07:00",
            end_time="08:00",
            description="Gym session"
        ),
        Event(
            title="Evening Workout",
            start_date=date(2024, 1, 15),
            start_time="18:00",
            end_time="19:00",
            description="Cardio session"
        ),
        Event(
            title="Weekend Workout",
            start_date=date(2024, 1, 20),
            start_time="09:00",
            end_time="10:30",
            description="Full body workout"
        ),
        Event(
            title="Team Meeting",
            start_date=date(2024, 1, 16),
            start_time="10:00",
            end_time="11:00",
            description="Weekly standup"
        )
    ]
    
    event_ids = []
    for event in test_events:
        event_id = scheduler.create_event(event)
        event_ids.append(event_id)
        print(f"   Created: {event.title} (ID: {event_id})")
    
    # Test 1: Delete multiple events by title pattern
    print("\n2. Testing deletion of multiple 'Workout' events...")
    command = "Delete all workout events"
    response = ai_agent.process_command(command)
    
    print(f"   AI Response: {response.message}")
    print(f"   Action: {response.action}")
    print(f"   Success: {response.success}")
    
    if response.data:
        print(f"   Data: {response.data}")
    
    # Check remaining events
    print("\n3. Checking remaining events...")
    all_events = scheduler.get_all_events()
    print(f"   Total events remaining: {len(all_events)}")
    for event in all_events:
        print(f"   - {event.title} on {event.start_date}")
    
    # Test 2: Delete by date range
    print("\n4. Testing deletion by date...")
    command = "Delete all events on January 16, 2024"
    response = ai_agent.process_command(command)
    
    print(f"   AI Response: {response.message}")
    print(f"   Action: {response.action}")
    print(f"   Success: {response.success}")
    
    # Final check
    print("\n5. Final event count...")
    all_events = scheduler.get_all_events()
    print(f"   Total events remaining: {len(all_events)}")
    for event in all_events:
        print(f"   - {event.title} on {event.start_date}")
    
    print("\n" + "=" * 50)
    print("Multiple deletion test completed!")

if __name__ == "__main__":
    test_multiple_delete()