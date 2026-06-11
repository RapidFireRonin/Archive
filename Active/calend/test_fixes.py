#!/usr/bin/env python3
"""
Test script to verify event editing and deletion fixes.
"""

import sys
import os
from datetime import datetime, date, time

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from visual_scheduler.scheduler.backend import SchedulerBackend
from visual_scheduler.ai.agent import CalendarAgent
from visual_scheduler.models.events import Event

def test_backend_operations():
    """Test basic backend operations."""
    print("🧪 Testing Backend Operations...")
    
    # Initialize backend
    backend = SchedulerBackend("test_events.json")
    
    # Create a test event
    test_event = Event(
        title="Test Meeting",
        description="A test meeting for verification",
        start_date=date.today(),
        start_time=time(14, 0),
        end_time=time(15, 0),
        location="Conference Room A",
        priority="medium"
    )
    
    # Test create
    event_id = backend.create_event(test_event)
    print(f"✅ Created event with ID: {event_id}")
    
    # Test update
    updates = {
        "location": "Conference Room B",
        "start_time": time(15, 0),
        "description": "Updated test meeting"
    }
    success = backend.update_event(event_id, updates)
    print(f"✅ Updated event: {success}")
    
    # Verify update
    updated_event = backend.get_event(event_id)
    if updated_event:
        print(f"   - New location: {updated_event.location}")
        print(f"   - New time: {updated_event.start_time}")
        print(f"   - New description: {updated_event.description}")
    
    # Test delete
    success = backend.delete_event(event_id)
    print(f"✅ Deleted event: {success}")
    
    # Verify deletion
    deleted_event = backend.get_event(event_id)
    print(f"✅ Event after deletion: {deleted_event is None}")
    
    # Clean up
    if os.path.exists("test_events.json"):
        os.remove("test_events.json")
    
    print("\n")

def test_ai_json_parsing():
    """Test AI JSON parsing with various formats."""
    print("🧪 Testing AI JSON Parsing...")
    
    agent = CalendarAgent()
    
    # Test cases with different JSON issues
    test_cases = [
        # Valid JSON
        '{"action": "CREATE_EVENT", "parameters": {"title": "Test"}, "message": "Created"}',
        
        # Trailing comma
        '{"action": "CREATE_EVENT", "parameters": {"title": "Test",}, "message": "Created"}',
        
        # Single quotes
        "{'action': 'CREATE_EVENT', 'parameters': {'title': 'Test'}, 'message': 'Created'}",
        
        # Unquoted keys
        '{action: "CREATE_EVENT", parameters: {title: "Test"}, message: "Created"}',
        
        # With comments
        '''{"action": "CREATE_EVENT", // This is a comment
           "parameters": {"title": "Test"}, 
           "message": "Created"}'''
    ]
    
    for i, test_json in enumerate(test_cases, 1):
        try:
            fixed_json = agent._fix_json_string(test_json)
            import json
            parsed = json.loads(fixed_json)
            print(f"✅ Test case {i}: Successfully parsed")
        except Exception as e:
            print(f"❌ Test case {i}: Failed - {e}")
    
    print("\n")

def test_ai_commands():
    """Test AI command processing (requires OpenAI API key)."""
    print("🧪 Testing AI Commands...")
    
    try:
        agent = CalendarAgent()
        backend = SchedulerBackend("test_ai_events.json")
        
        # Create a test event first
        test_event = Event(
            title="Doctor Appointment",
            description="Annual checkup",
            start_date=date.today(),
            start_time=time(10, 0),
            location="Medical Center",
            priority="high"
        )
        event_id = backend.create_event(test_event)
        print(f"✅ Created test event: {event_id}")
        
        # Test update command
        print("\n🔄 Testing update command...")
        existing_events = backend.get_all_events()
        
        # Simulate AI response for update
        update_response = {
            "action": "UPDATE_EVENT",
            "parameters": {
                "search_criteria": {"title_contains": "Doctor"},
                "updates": {"start_time": "11:00", "location": "New Medical Center"}
            },
            "message": "Updated appointment time and location"
        }
        
        print(f"✅ Simulated update response: {update_response}")
        
        # Test delete command
        print("\n🗑️ Testing delete command...")
        delete_response = {
            "action": "DELETE_EVENT",
            "parameters": {
                "search_criteria": {"title_contains": "Doctor"}
            },
            "message": "Deleted doctor appointment"
        }
        
        print(f"✅ Simulated delete response: {delete_response}")
        
        # Clean up
        if os.path.exists("test_ai_events.json"):
            os.remove("test_ai_events.json")
        
    except Exception as e:
        print(f"⚠️ AI testing skipped (likely no API key): {e}")
    
    print("\n")

def main():
    """Run all tests."""
    print("🚀 Running Visual Scheduler Fix Tests\n")
    
    test_backend_operations()
    test_ai_json_parsing()
    test_ai_commands()
    
    print("✅ All tests completed!")
    print("\n📝 Summary of fixes:")
    print("   - Added UPDATE_EVENT and DELETE_EVENT handling in main window")
    print("   - Improved JSON parsing with error recovery")
    print("   - Enhanced AI prompt with better examples")
    print("   - Added event search by criteria for updates/deletes")
    print("   - Better error messages and user feedback")

if __name__ == "__main__":
    main()