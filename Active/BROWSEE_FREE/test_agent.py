#!/usr/bin/env python3
"""
Simple test script for BROWSEE AI Agent
"""

import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_basic_functionality():
    """Test basic agent functionality"""
    print("🧪 Testing BROWSEE AI Agent...")
    
    # Check if OpenAI API key is set
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("❌ OpenAI API key not found. Please set OPENAI_API_KEY in .env file")
        return False
    
    print("✅ OpenAI API key found")
    
    try:
        # Import the main components
        from main import agent, code_executor
        
        print("✅ Successfully imported agent components")
        
        # Test code executor
        print("\n🐍 Testing Python code executor...")
        result = code_executor.execute_python("print('Hello from BROWSEE!')")
        print(f"Result: {result}")
        
        if "Hello from BROWSEE!" in result:
            print("✅ Code executor working")
        else:
            print("❌ Code executor test failed")
            return False
        
        # Test simple math
        math_result = code_executor.execute_python("result = 2 + 2\nprint(f'2 + 2 = {result}')")
        print(f"Math test: {math_result}")
        
        print("\n🎉 Basic tests passed! BROWSEE is ready to use.")
        print("\n🚀 To start the interactive agent, run: uv run main.py")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure all dependencies are installed: uv sync")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False
    finally:
        # Clean up any resources
        try:
            pass  # No cleanup needed for code executor
        except:
            pass

if __name__ == "__main__":
    success = asyncio.run(test_basic_functionality())
    exit(0 if success else 1)