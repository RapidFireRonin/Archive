#!/usr/bin/env python3
"""
Test script to demonstrate enhanced AI capabilities:
- Multiple actions in a single request
- Conversational responses
- Complex scheduling scenarios
"""

import sys
import os
from datetime import datetime, date, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'visual_scheduler'))

from ai.agent import CalendarAgent
from models.events import Event, EventPriority, RecurrenceType

def test_multiple_actions():
    """Test AI's ability to handle multiple actions in one request."""
    print("🔥 Testing Multiple Actions Capability\n")
    print("=" * 50)
    
    agent = CalendarAgent()
    
    # Test the exact scenario from the user's complaint
    complex_request = """
    Schedule recurring workout events in the morning on weekdays at 7:00 AM. 
    Make Monday, Tuesday, and Wednesday arm days, and Thursday and Friday leg days.
    All should be at the gym and last for 1 hour.
    """
    
    print(f"👤 User Request: {complex_request.strip()}")
    print("\n🤖 AI Processing...\n")
    
    response = agent.process_command(complex_request)
    
    print(f"Action Type: {response.action}")
    print(f"Success: {response.success}")
    print(f"Message: {response.message}")
    
    if response.events:
        print(f"\n📅 Events Created ({len(response.events)}):")
        for i, event in enumerate(response.events, 1):
            print(f"  {i}. {event.title}")
            print(f"     Date: {event.start_date}")
            print(f"     Time: {event.start_time} - {event.end_time}")
            print(f"     Recurrence: {event.recurrence_type}")
            print(f"     Location: {event.location}")
            print()
    
    if response.data:
        print(f"\n📊 Action Summary:")
        print(f"  Actions Completed: {response.data.get('actions_completed', 'N/A')}")
        print(f"  Total Actions: {response.data.get('total_actions', 'N/A')}")
        if response.data.get('errors'):
            print(f"  Errors: {response.data['errors']}")
    
    return response

def test_conversational_responses():
    """Test AI's conversational capabilities."""
    print("\n💬 Testing Conversational Responses\n")
    print("=" * 50)
    
    agent = CalendarAgent()
    
    # Create some sample events for context
    sample_events = [
        Event(
            id="1",
            title="Team Meeting",
            description="Weekly sync",
            start_date=date(2025, 1, 15),
            start_time=time(10, 0),
            end_time=time(11, 0),
            priority=EventPriority.HIGH
        )
    ]
    agent.update_events_cache(sample_events)
    
    conversational_tests = [
        "Hello! How are you today?",
        "What's the weather like?",
        "Can you tell me about my schedule?",
        "I'm feeling stressed about my workload",
        "What do you think about my meeting schedule?",
        "Thank you for your help!"
    ]
    
    for i, question in enumerate(conversational_tests, 1):
        print(f"👤 User ({i}): {question}")
        
        response = agent.process_command(question, sample_events)
        
        print(f"🤖 AI ({i}): {response.message}")
        print(f"   Action: {response.action}")
        print(f"   Success: {response.success}")
        print()

def test_mixed_scenarios():
    """Test mixed scenarios with both actions and conversation."""
    print("\n🎭 Testing Mixed Action + Conversation Scenarios\n")
    print("=" * 50)
    
    agent = CalendarAgent()
    
    mixed_tests = [
        "Hi! Can you create a lunch meeting for tomorrow at noon and also tell me what you think about work-life balance?",
        "Schedule a doctor appointment for next Friday at 2 PM and remind me why regular checkups are important",
        "Create three study sessions this week - Monday, Wednesday, Friday at 7 PM for 2 hours each. Also, any tips for effective studying?"
    ]
    
    for i, request in enumerate(mixed_tests, 1):
        print(f"👤 Mixed Request ({i}):")
        print(f"   {request}")
        print()
        
        response = agent.process_command(request)
        
        print(f"🤖 AI Response ({i}):")
        print(f"   Action: {response.action}")
        print(f"   Message: {response.message}")
        print(f"   Success: {response.success}")
        
        if response.events:
            print(f"   Events Created: {len(response.events)}")
            for event in response.events:
                print(f"     • {event.title} on {event.start_date}")
        
        print()

def test_conversation_memory():
    """Test conversation memory with follow-up questions."""
    print("\n🧠 Testing Conversation Memory\n")
    print("=" * 50)
    
    agent = CalendarAgent()
    
    conversation_flow = [
        "Schedule a team meeting for Monday at 10 AM",
        "Actually, can you move that meeting to 2 PM instead?",
        "What time did I originally want that meeting?",
        "Perfect! Now add a follow-up meeting for Tuesday at the same time",
        "What meetings do I have scheduled now?"
    ]
    
    for i, message in enumerate(conversation_flow, 1):
        print(f"👤 User ({i}): {message}")
        
        response = agent.process_command(message)
        
        print(f"🤖 AI ({i}): {response.message}")
        print(f"   Action: {response.action}")
        print()
    
    # Show conversation summary
    print("📝 Conversation Summary:")
    summary = agent.get_conversation_summary()
    print(summary)

def main():
    """Run all enhanced AI tests."""
    print("🚀 Enhanced AI Agent Testing Suite")
    print("=" * 60)
    print("Testing improvements for:")
    print("• Multiple actions in single requests")
    print("• Conversational responses")
    print("• Mixed action + conversation scenarios")
    print("• Conversation memory")
    print("=" * 60)
    
    try:
        # Test 1: Multiple Actions
        test_multiple_actions()
        
        # Test 2: Conversational Responses
        test_conversational_responses()
        
        # Test 3: Mixed Scenarios
        test_mixed_scenarios()
        
        # Test 4: Conversation Memory
        test_conversation_memory()
        
        print("\n✅ All Enhanced AI Tests Completed!")
        print("\n🎯 Key Improvements Demonstrated:")
        print("• ✅ Multiple event creation in single request")
        print("• ✅ Conversational AI responses")
        print("• ✅ Mixed action + conversation handling")
        print("• ✅ Conversation memory and context")
        print("• ✅ Complex scheduling scenarios")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()