#!/usr/bin/env python3
"""
Simple test to verify "delete all" functionality works.
"""

import sys
import os
from datetime import datetime, date

# Add the project root to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from visual_scheduler.scheduler.backend import SchedulerBackend
from visual_scheduler.models.events import Event

def test_delete_all_manual():
    """Test delete all functionality without AI (manual simulation)."""
    print("Testing Delete All Functionality (Manual)...")
    print("=" * 50)
    
    # Initialize scheduler
    scheduler = SchedulerBackend()
    
    # Create some test events
    print("\n1. Creating test events...")
    test_events = [
        Event(
            title="Test Event 1",
            start_date=date(2024, 1, 15),
            start_time="09:00",
            end_time="10:00"
        ),
        Event(
            title="Test Event 2",
            start_date=date(2024, 1, 16),
            start_time="14:00",
            end_time="15:00"
        ),
        Event(
            title="Test Event 3",
            start_date=date(2024, 1, 17),
            all_day=True
        )
    ]
    
    event_ids = []
    for event in test_events:
        event_id = scheduler.create_event(event)
        event_ids.append(event_id)
        print(f"   Created: {event.title} (ID: {event_id})")
    
    # Check initial count
    all_events = scheduler.get_all_events()
    print(f"\n2. Total events before deletion: {len(all_events)}")
    
    # Test manual deletion of all events
    print("\n3. Deleting all events manually...")
    deleted_count = 0
    for event in all_events:
        if scheduler.delete_event(event.id):
            deleted_count += 1
            print(f"   Deleted: {event.title}")
        else:
            print(f"   Failed to delete: {event.title}")
    
    # Check final count
    remaining_events = scheduler.get_all_events()
    print(f"\n4. Total events after deletion: {len(remaining_events)}")
    print(f"   Successfully deleted: {deleted_count} events")
    
    if len(remaining_events) == 0:
        print("\n✅ SUCCESS: All events deleted successfully!")
    else:
        print(f"\n❌ ISSUE: {len(remaining_events)} events still remain")
        for event in remaining_events:
            print(f"   - {event.title}")
    
    print("\n" + "=" * 50)
    print("Manual delete all test completed!")

if __name__ == "__main__":
    test_delete_all_manual()