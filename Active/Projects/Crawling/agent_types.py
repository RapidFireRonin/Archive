# Standard Library Imports
import asyncio
import os
from typing import Callable

# --- Agent/Runner/Tool Imports ---

from agents import Agent, Runner, function_tool
from kokoro import KPipeline
from openai import OpenAI

# Check for API key (optional but good practice)
if not os.getenv("OPENAI_API_KEY"):
    print("Warning: OPENAI_API_KEY environment variable is not set. API calls may fail.")

# --- Tool Function Creation ---

def create_tool_function(code: str, func_name: str, tool_name: str) -> Callable:
    """
    Creates a tool function from code with the @function_tool decorator.
    
    Args:
        code: The Python code defining the function
        func_name: The name of the function in the code
        tool_name: The name to assign to the tool
        
    Returns:
        The decorated function with the 'name' attribute set
        
    Raises:
        ValueError: If the function cannot be created or found
    """
    try:
        # Create a temporary module to execute the code
        temp_module = type("module")()
        exec(code, temp_module.__dict__)
        
        # Get the function from the module
        func = getattr(temp_module, func_name)
        
        # Wrap the function with the @function_tool decorator
        func = function_tool(func)
        
        # Set the name attribute
        func.name = tool_name
        
        return func
        
    except Exception as e:
        print(f"Error creating tool function '{tool_name}': {e}")
        raise
