# Standard Library Imports
import os
import json
import asyncio
import importlib
import sys
import subprocess
import traceback
from typing import Callable, Dict, List

# Local Imports
from constants import CUSTOM_TOOLS_FILE, DEFAULT_TOOLS, DEFAULT_TOOL_NAMES
from agent_types import create_tool_function # Import the new create_tool_function

# Global state for available tools
available_tools: List[Dict] = []


def ensure_default_tools():
    """Ensures the custom tools JSON file exists and contains default tools if empty."""
    if not os.path.exists(CUSTOM_TOOLS_FILE):
        print(f"'{CUSTOM_TOOLS_FILE}' not found, creating with default tools.")
        try:
            with open(CUSTOM_TOOLS_FILE, "w") as f:
                json.dump(DEFAULT_TOOLS, f, indent=2)
        except IOError as e:
            print(f"Error: Could not create default tools file '{CUSTOM_TOOLS_FILE}': {e}")
    else:
        try:
            with open(CUSTOM_TOOLS_FILE, "r") as f:
                data = json.load(f)
                if not isinstance(data, list) or not data:
                    print(f"'{CUSTOM_TOOLS_FILE}' is empty or invalid, overwriting with default tools.")
                    with open(CUSTOM_TOOLS_FILE, "w") as f:
                        json.dump(DEFAULT_TOOLS, f, indent=2)
        except json.JSONDecodeError:
            print(f"Error: Could not decode JSON from '{CUSTOM_TOOLS_FILE}'. Overwriting with default tools.")
            with open(CUSTOM_TOOLS_FILE, "w") as f:
                json.dump(DEFAULT_TOOLS, f, indent=2)
        except Exception as e:
            print(f"Unexpected error checking '{CUSTOM_TOOLS_FILE}': {e}")


def load_custom_tools():
    """Loads tools from the JSON file into the global `available_tools` list."""
    global available_tools
    available_tools = []  # Clear existing tools before loading

    if not os.path.exists(CUSTOM_TOOLS_FILE):
        print(f"Warning: '{CUSTOM_TOOLS_FILE}' not found. Using empty tool list.")
        return

    try:
        with open(CUSTOM_TOOLS_FILE, "r") as f:
            data = json.load(f)
            
            if not isinstance(data, list):
                print(f"Warning: '{CUSTOM_TOOLS_FILE}' contains invalid data. Expected a list.")
                return

            for tool_data in data:
                if not isinstance(tool_data, dict):
                    print(f"Warning: Skipping invalid tool entry (not a dictionary)")
                    continue

                # Check for required keys
                required_keys = ["name", "description", "code", "func_name"]
                if not all(key in tool_data for key in required_keys):
                    print(f"Warning: Skipping tool entry due to missing keys: {tool_data.get('name', 'Unnamed Tool')}")
                    continue

                # Create the tool function
                try:
                    tool_func = create_custom_tool(
                        code=tool_data["code"],
                        func_name=tool_data["func_name"],
                        name=tool_data["name"]
                    )
                    tool_data["func"] = tool_func
                    available_tools.append(tool_data)
                except Exception as e:
                    print(f"Error creating tool function for '{tool_data.get('name')}': {e}")

    except json.JSONDecodeError as e:
        print(f"Error loading tools: Invalid JSON in '{CUSTOM_TOOLS_FILE}': {e}")
    except Exception as e:
        print(f"Error loading tools: {e}")


def save_custom_tools():
    """Saves the current tools to the JSON file."""
    try:
        # Create a copy of the tools without the function objects
        tools_to_save = []
        for tool in available_tools:
            tool_data = tool.copy()
            if "func" in tool_data:
                del tool_data["func"]  # Don't save the function object
            tools_to_save.append(tool_data)

        with open(CUSTOM_TOOLS_FILE, "w") as f:
            json.dump(tools_to_save, f, indent=2)
    except Exception as e:
        print(f"Error saving tools: {e}")


def create_custom_tool(code: str, func_name: str, name: str) -> Callable:
    """Dynamically creates and wraps a function from a string of code."""
    try:
        return create_tool_function(code, func_name, name)
    except Exception as e:
        print(f"Error creating tool function '{name}': {e}")
        raise


def get_tool_by_name(name: str) -> Dict:
    """Retrieves a tool by its name."""
    for tool in available_tools:
        if tool.get("name") == name:
            return tool
    return None


def update_tool(tool_data: Dict):
    """Updates an existing tool with new data."""
    existing_tool = get_tool_by_name(tool_data.get("name"))
    if existing_tool:
        # Update the tool data
        existing_tool.update(tool_data)
        
        # Recreate the function if the code changed
        if "code" in tool_data and "func_name" in tool_data:
            try:
                existing_tool["func"] = create_custom_tool(
                    code=tool_data["code"],
                    func_name=tool_data["func_name"],
                    name=tool_data["name"]
                )
            except Exception as e:
                print(f"Error updating tool function '{tool_data.get('name')}': {e}")
        
        save_custom_tools()
        return True
    return False


def delete_tool(name: str) -> bool:
    """Deletes a tool by its name."""
    global available_tools
    
    for i, tool in enumerate(available_tools):
        if tool.get("name") == name:
            del available_tools[i]
            save_custom_tools()
            return True
    return False


def add_tool(tool_data: Dict) -> bool:
    """Adds a new tool to the list."""
    if get_tool_by_name(tool_data.get("name")):
        return False
    
    try:
        tool_data["func"] = create_custom_tool(
            code=tool_data["code"],
            func_name=tool_data["func_name"],
            name=tool_data["name"]
        )
        available_tools.append(tool_data)
        save_custom_tools()
        return True
    except Exception as e:
        print(f"Error adding tool '{tool_data.get('name')}': {e}")
        return False
