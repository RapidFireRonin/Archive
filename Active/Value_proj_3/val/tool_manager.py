# tool_manager.py

import os
import json
import logging
import ast
import shlex
import re
import inspect
import platform  # <-- Make sure platform is imported here
from pynput.mouse import Controller as MouseController, Button
from pynput.keyboard import Controller as KeyboardController, Key

# Conditionally import win32gui only on Windows
if platform.system() == "Windows":
    try:
        import win32gui
    except ImportError:
        logging.warning("win32gui not found. The 'get_current_system_state' tool may not be able to get window titles.")
        win32gui = None
else:
    win32gui = None


class ToolManager:
    def __init__(self, library_path="tool_library.json"):
        self.library_path = library_path
        self.master_tool_list = []
        self.tool_sets = {}
        self._current_working_directory = os.getcwd()
        self._mouse = MouseController()
        self._keyboard = KeyboardController()
        self.load_library()

    def load_library(self):
        try:
            if os.path.exists(self.library_path):
                with open(self.library_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.master_tool_list = data.get("master_tool_list", [])
                    self.tool_sets = data.get("tool_sets", {})
            else:
                self.save_library()
        except (json.JSONDecodeError, IOError) as e:
            logging.error(f"Failed to load tool library: {e}")

    def save_library(self):
        try:
            with open(self.library_path, "w", encoding="utf-8") as f:
                json.dump({"master_tool_list": self.master_tool_list, "tool_sets": self.tool_sets}, f, indent=2)
        except IOError as e:
            logging.error(f"Failed to save tool library: {e}")
            
    def get_tool_by_name(self, name):
        for tool in self.master_tool_list:
            if tool['name'] == name:
                return tool
        return None

    def add_or_update_tool(self, name, description, code):
        # A more robust implementation would re-run the schema migration on the new code.
        # This simplified version is sufficient for now.
        try:
            ast.parse(code)
        except SyntaxError as e:
            raise ValueError(f"Invalid Python syntax: {e}")
            
        new_tool_data = {"name": name, "description": description, "code": code, "parameters": {}} # Parameters would be regenerated here
        existing_tool_index = next((i for i, tool in enumerate(self.master_tool_list) if tool['name'] == name), -1)
        if existing_tool_index != -1:
            self.master_tool_list[existing_tool_index] = new_tool_data
        else:
            self.master_tool_list.append(new_tool_data)
        self.save_library()

    def delete_tool(self, name):
        self.master_tool_list = [t for t in self.master_tool_list if t['name'] != name]
        for set_name in self.tool_sets:
            self.tool_sets[set_name]['enabled_tools'] = [t for t in self.tool_sets[set_name]['enabled_tools'] if t != name]
        self.save_library()

    def get_tools_for_set(self, set_name):
        tool_names = self.tool_sets.get(set_name, {}).get("enabled_tools", [])
        return [self.get_tool_by_name(name) for name in tool_names if self.get_tool_by_name(name)]
        
    def execute_tool(self, name, function_args):
        """Safely executes a tool by name with the given arguments."""
        tool_def = self.get_tool_by_name(name)
        if not tool_def or not tool_def['code']:
            raise ValueError(f"Tool '{name}' not found or has no code.")

        # --- THE FIX IS HERE ---
        # We must explicitly provide every module the tool's code might need.
        execution_globals = {
            # Standard libraries
            "os": os,
            "json": json,
            "shlex": shlex,
            "subprocess": __import__('subprocess'),
            "sys": __import__('sys'),
            "time": __import__('time'),
            "datetime": __import__('datetime'),
            "platform": platform, # <-- The missing module
            
            # State-managed controllers
            "_mouse": self._mouse,
            "_keyboard": self._keyboard,
            "Key": Key,
            "Button": Button,
            
            # State-managed CWD
            "_current_working_directory": self._current_working_directory,
        }
        
        # Conditionally add the win32gui module if it's available
        if win32gui:
            execution_globals["win32gui"] = win32gui
        # --- END OF FIX ---

        local_scope = {}
        # Execute the tool's source code, making the function available in local_scope
        exec(tool_def['code'], execution_globals, local_scope)
        
        # Call the function that was just defined in local_scope
        result = local_scope[name](**function_args)
        
        # After execution, check if the CWD needs to be updated from the result
        if name == 'execute_system_command':
            try:
                result_data = json.loads(result)
                if 'cwd' in result_data:
                    # Sync our manager's state with the state reported by the tool
                    self._current_working_directory = result_data['cwd']
            except (json.JSONDecodeError, TypeError):
                # The result was not valid JSON, so we can't update state.
                pass

        return result