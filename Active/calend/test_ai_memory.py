#!/usr/bin/env python3
"""
Test script to demonstrate AI conversation memory and event context awareness.
"""

import sys
import os
from datetime import datetime, date, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'visual_scheduler'))

from ai.agent import CalendarAgent
from models.events import Event, EventPriority, RecurrenceType

def create_sample_events():
    """Create sample events for testing."""
    events = [
        Event(
            id="1",
            title="Team Meeting",
            description="Weekly team sync",
            start_date=date(2025, 1, 15),
            start_time=time(10, 0),
            end_time=time(11, 0),
            location="Conference Room A",
            priority=EventPriority.HIGH,
            recurrence_type=RecurrenceType.WEEKLY
        ),
        Event(
            id="2",
            title="Doctor Appointment",
            description="Annual checkup",
            start_date=date(2025, 1, 16),
            start_time=time(14, 30),
            end_time=time(15, 30),
            location="Medical Center",
            priority=EventPriority.MEDIUM
        ),
        Event(
            id="3",
            title="Gym Workout",
            description="Leg day",
            start_date=date(2025, 1, 17),
            start_time=time(18, 0),
            end_time=time(19, 30),
            location="Fitness Center",
            priority=EventPriority.LOW,
            recurrence_type=RecurrenceType.DAILY
        )
    ]
    return events

def test_ai_memory_and_context():
    """Test AI conversation memory and event context awareness."""
    print("Testing AI Conversation Memory and Event Context Awareness\n")
    print("=" * 60)
    
    # Initialize AI agent
    agent = CalendarAgent()
    
    # Create sample events
    sample_events = create_sample_events()
    agent.update_events_cache(sample_events)
    
    print(f"\n📅 Loaded {len(sample_events)} sample events into AI context")
    
    # Test conversation sequence
    test_commands = [
        "What meetings do I have this week?",
        "Can you reschedule the team meeting to 2 PM?",
        "What time was that meeting originally?",
        "Create a lunch meeting for tomorrow at noon",
        "What's my schedule looking like now?"
    ]
    
    print("\n🤖 Starting conversation sequence...\n")
    
    for i, command in enumerate(test_commands, 1):
        print(f"👤 User ({i}): {command}")
        
        # Process command with memory and context
        response = agent.process_command(command, sample_events)
        
        print(f"🤖 AI ({i}): {response.message}")
        print(f"   Action: {response.action}")
        print(f"   Success: {response.success}")
        
        if response.data:
            print(f"   Data: {response.data}")
        
        print()
    
    # Test memory features
    print("\n📝 Testing Memory Features")
    print("-" * 30)
    
    # Show conversation summary
    summary = agent.get_conversation_summary()
    print("Conversation Summary:")
    print(summary)
    
    # Test context awareness
    print("\n🧠 Testing Context Awareness")
    print("-" * 30)
    
    context_test_commands = [
        "Do I have any conflicts with the gym?",
        "What's the longest event I have?",
        "Which events are at medical locations?"
    ]
    
    for command in context_test_commands:
        print(f"\n👤 Context Test: {command}")
        response = agent.process_command(command, sample_events)
        print(f"🤖 Response: {response.message}")
    
    # Test memory persistence
    print("\n🔄 Testing Memory Persistence")
    print("-" * 30)
    
    print("\nFinal conversation summary:")
    final_summary = agent.get_conversation_summary()
    print(final_summary)
    
    # Clear memory and test
    print("\n🧹 Clearing conversation memory...")
    agent.clear_conversation_history()
    
    cleared_summary = agent.get_conversation_summary()
    print(f"After clearing: {cleared_summary}")
    
    print("\n✅ AI Memory and Context Testing Complete!")
    print("\nKey Features Demonstrated:")
    print("• Conversation memory across multiple interactions")
    print("• Full event context awareness")
    print("• Reference to previous conversation topics")
    print("• Memory management (clear/summary)")
    print("• Context-aware responses based on all events")

if __name__ == "__main__":
    test_ai_memory_and_context()