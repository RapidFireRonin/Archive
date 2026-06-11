# core/tool_manager.py
import json
import os
import sys
import importlib.util
from pathlib import Path
from typing import List, Optional, Dict, Any

from agents import FunctionTool, function_tool
from .models import ToolDefinition

DATA_DIR = Path(__file__).parent.parent / "data"
TOOLS_JSON_PATH = DATA_DIR / "tools.json"
TOOL_FUNCTIONS_DIR = DATA_DIR / "tool_functions"

# Ensure necessary directories exist
DATA_DIR.mkdir(exist_ok=True)
TOOL_FUNCTIONS_DIR.mkdir(exist_ok=True)

# Ensure the 'tool_functions' directory is importable
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


class ToolManager:
    def __init__(self, tools_file_path="data/tools.json"):
        self.tools_file_path = Path(tools_file_path)
        self.tools: Dict[str, ToolDefinition] = {}
        self._ensure_data_dir_exists()
        self.load_tools()
        self._register_default_tools()

    def _ensure_data_dir_exists(self):
        self.tools_file_path.parent.mkdir(parents=True, exist_ok=True)
        TOOL_FUNCTIONS_DIR.mkdir(parents=True, exist_ok=True)

    def load_tools(self):
        if self.tools_file_path.exists():
            try:
                with open(self.tools_file_path, 'r', encoding='utf-8') as f:
                    tools_data = json.load(f)
                    for name, data in tools_data.items():
                        if isinstance(data, dict):
                            try:
                                self.tools[name] = ToolDefinition.model_validate(data)
                            except Exception as e:
                                print(f"Warning: Skipping tool '{name}' due to validation error: {e}", file=sys.stderr)
                        else:
                            print(f"Warning: Skipping invalid tool data for '{name}'", file=sys.stderr)
            except Exception as e:
                print(f"Error loading tools: {e}", file=sys.stderr)
        else:
            print(f"Tools file not found at {self.tools_file_path}. Starting fresh.")

    def save_tools(self):
        try:
            with open(self.tools_file_path, 'w', encoding='utf-8') as f:
                json.dump({name: tool.model_dump(mode='json') for name, tool in self.tools.items()}, f, indent=4)
        except Exception as e:
            print(f"Error saving tools: {e}", file=sys.stderr)

    def _register_default_tools(self):
        added_defaults = False
        for filepath in TOOL_FUNCTIONS_DIR.glob("*.py"):
            tool_name = filepath.stem
            if tool_name not in self.tools and tool_name != "__init__":
                new_tool_def = ToolDefinition(
                    name=tool_name,
                    description=f"Default tool for {tool_name.replace('_', ' ')} functionality.",
                    function_file_path=filepath.name
                )
                self.tools[tool_name] = new_tool_def
                added_defaults = True
        if added_defaults:
            self.save_tools()

    def add_tool(self, tool_definition: ToolDefinition):
        if not isinstance(tool_definition, ToolDefinition):
            print("Error: add_tool expects a ToolDefinition object.", file=sys.stderr)
            return False

        abs_file_path = TOOL_FUNCTIONS_DIR / tool_definition.function_file_path
        if not abs_file_path.exists():
            print(f"Warning: Tool function file does not exist: {abs_file_path}", file=sys.stderr)

        self.tools[tool_definition.name] = tool_definition
        print(f"Tool '{tool_definition.name}' added/updated successfully.")
        return True

    def add_or_update_tool(self, name: str, description: str, code: str) -> Optional[ToolDefinition]:
        if not name.isidentifier():
            print(f"[ToolManager] Invalid tool name: '{name}'")
            return None

        tool_filename = f"{name}.py"
        tool_path = TOOL_FUNCTIONS_DIR / tool_filename

        try:
            with open(tool_path, 'w', encoding='utf-8') as f:
                f.write(code)
            print(f"[ToolManager] Saved code to: {tool_path}")
        except Exception as e:
            print(f"[ToolManager] Failed to write tool code: {e}")
            return None

        tool_def = ToolDefinition(
            name=name,
            description=description,
            function_file_path=tool_filename
        )
        self.tools[name] = tool_def
        self.save_tools()
        return tool_def

    def delete_tool(self, tool_name: str):
        if tool_name in self.tools:
            del self.tools[tool_name]
            print(f"Tool '{tool_name}' deleted.")
            self.save_tools()
        else:
            print(f"Tool '{tool_name}' not found.")

    def get_tool(self, tool_name: str) -> Optional[ToolDefinition]:
        return self.tools.get(tool_name)

    def get_all_tools(self) -> Dict[str, ToolDefinition]:
        return self.tools

    def get_tool_function_path(self, tool_name: str) -> Optional[str]:
        tool = self.get_tool(tool_name)
        return tool.function_file_path if tool else None

    def get_tool_code(self, name: str) -> Optional[str]:
        tool_def = self.get_tool_definition(name)
        if not tool_def:
            return None
        full_path = TOOL_FUNCTIONS_DIR / tool_def.function_file_path
        try:
            if full_path.exists():
                with open(full_path, 'r', encoding='utf-8') as f:
                    return f.read()
            else:
                print(f"Tool code file not found: {full_path}")
                return None
        except IOError as e:
            print(f"Error reading file: {e}")
            return None

    def get_tool_definition(self, name: str) -> Optional[ToolDefinition]:
        return self.tools.get(name)

    def get_all_tool_definitions(self) -> List[ToolDefinition]:
        return list(self.tools.values())

    def get_sdk_tool(self, tool_name: str):
        tool_def = self.get_tool_definition(tool_name)
        if not tool_def:
            print(f"[ToolManager] No definition found for tool: {tool_name}")
            return None

        path = TOOL_FUNCTIONS_DIR / tool_def.function_file_path
        if not path.exists():
            print(f"[ToolManager] Tool file not found: {path}")
            return None

        try:
            module_name = f"{tool_name}_module"
            spec = importlib.util.spec_from_file_location(module_name, str(path))
            if not spec or not spec.loader:
                print(f"[ToolManager] Could not create module spec for {path}")
                return None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            tool_func = getattr(module, tool_name, None)

            if tool_func is None:
                print(f"[ToolManager] Function '{tool_name}' not found in file.")
                return None
            if not hasattr(tool_func, "params_json_schema"):
                print(f"[ToolManager] Function '{tool_name}' is not decorated with @function_tool.")
                return None

            print(f"[ToolManager] Successfully loaded tool: {tool_name}")
            return tool_func
        except Exception as e:
            print(f"[ToolManager] Failed to load tool '{tool_name}': {e}")
            return None

if __name__ == '__main__':
    manager = ToolManager("../data/tools.json")
    print("\nLoaded Tools:")
    for name, tool in manager.get_all_tools().items():
        print(f"- {name}: {tool.description} (Path: {tool.function_file_path})")