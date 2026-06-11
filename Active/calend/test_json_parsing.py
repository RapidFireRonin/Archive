#!/usr/bin/env python3
"""
Test script to verify JSON parsing fixes for markdown code blocks.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'visual_scheduler'))

from ai.agent import CalendarAgent
import json

def test_json_parsing():
    """Test JSON parsing with various response formats."""
    agent = CalendarAgent()
    
    # Test cases with different response formats
    test_cases = [
        # Case 1: Markdown code block with json language specifier
        {
            "name": "Markdown with json specifier",
            "response": '''```json
{
    "action": "CREATE_EVENT",
    "parameters": {
        "title": "Test Event",
        "start_date": "2025-01-15"
    },
    "message": "Event created"
}
```'''
        },
        # Case 2: Markdown code block without language specifier
        {
            "name": "Markdown without language specifier",
            "response": '''```
{
    "action": "CREATE_EVENT",
    "parameters": {
        "title": "Test Event 2",
        "start_date": "2025-01-16"
    },
    "message": "Event created"
}
```'''
        },
        # Case 3: Raw JSON (should still work)
        {
            "name": "Raw JSON",
            "response": '''{
    "action": "CREATE_EVENT",
    "parameters": {
        "title": "Test Event 3",
        "start_date": "2025-01-17"
    },
    "message": "Event created"
}'''
        },
        # Case 4: JSON with extra text before and after
        {
            "name": "JSON with surrounding text",
            "response": '''Here's the response:

```json
{
    "action": "CREATE_EVENT",
    "parameters": {
        "title": "Test Event 4",
        "start_date": "2025-01-18"
    },
    "message": "Event created"
}
```

This should work now.'''
        }
    ]
    
    print("Testing JSON parsing with different response formats...\n")
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"Test {i}: {test_case['name']}")
        try:
            # Simulate the JSON parsing logic from the agent
            ai_response = test_case['response'].strip()
            
            # Try to parse as JSON
            try:
                parsed_response = json.loads(ai_response)
                print("  ✓ Parsed as raw JSON")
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
                        print("  ✓ Extracted and parsed JSON from markdown/text")
                    except json.JSONDecodeError:
                        print(f"  ✗ Failed to parse extracted JSON: {str(e)}")
                        continue
                else:
                    print(f"  ✗ No JSON found in response")
                    continue
            
            # Validate the parsed response structure
            if 'action' in parsed_response and 'parameters' in parsed_response:
                print(f"  ✓ Valid response structure: action={parsed_response['action']}")
            else:
                print(f"  ✗ Invalid response structure")
                
        except Exception as e:
            print(f"  ✗ Error: {str(e)}")
        
        print()
    
    print("JSON parsing tests completed!")

if __name__ == "__main__":
    test_json_parsing()