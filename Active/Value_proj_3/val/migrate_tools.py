# migrate_tools.py

import inspect
import json
import re
import tools  # Your original tools.py file

print("Starting robust migration of tools from tools.py...")

master_tool_list = []
type_mapping = {"str": "string", "int": "integer", "float": "number", "bool": "boolean"}

for name, obj in inspect.getmembers(tools):
    if inspect.isfunction(obj) and obj.__module__ == 'tools':
        print(f"  -> Migrating tool: {name}")
        
        try:
            source_code = inspect.getsource(obj)
            sig = inspect.signature(obj)
            docstring = inspect.getdoc(obj) or "No description provided."
        except (TypeError, OSError):
            print(f"     [Warning] Could not inspect {name}. Skipping.")
            continue

        # This is the full, OpenAI-compliant schema for the tool's parameters
        parameters = {"type": "object", "properties": {}, "required": []}
        
        # Parse the custom Args section from the docstring for rich descriptions
        param_docs = {}
        args_match = re.search(r"Args:(.*?)(?:Returns:|Raises:|$)", docstring, re.DOTALL)
        if args_match:
            args_text = args_match.group(1)
            for line in args_text.strip().split("\n"):
                match = re.match(r"\s*(\w+)\s*\((.*?)\):\s*(.*)", line.strip())
                if match:
                    param_name, param_type, param_desc = match.groups()
                    param_docs[param_name] = {"type": param_type.strip(), "description": param_desc.strip()}

        # Use inspect.signature to find the actual arguments and their defaults
        for param in sig.parameters.values():
            if param.name == 'self': continue # Skip self
            
            param_name = param.name
            param_info = param_docs.get(param_name, {})
            param_type_str = param_info.get("type", "str") # Default to string if not in docstring
            
            parameters["properties"][param_name] = {
                "type": type_mapping.get(param_type_str, "string"),
                "description": param_info.get("description", f"Parameter '{param_name}'")
            }
            # If the parameter has no default value, it's required
            if param.default == inspect.Parameter.empty:
                parameters["required"].append(param_name)

        # The complete definition for a tool
        tool_definition = {
            "name": name,
            "description": docstring.split('\n\n')[0], # The first paragraph is the main description
            "parameters": parameters, # The fully generated schema
            "code": source_code,
        }
        master_tool_list.append(tool_definition)

# Create a default "All Tools" set
all_tool_names = [tool['name'] for tool in master_tool_list]
tool_sets = {
    "All Tools": {
        "description": "A default set containing all available tools.",
        "enabled_tools": all_tool_names
    }
}
print("\n  -> Created default 'All Tools' set.")

# Final library structure
tool_library = {"master_tool_list": master_tool_list, "tool_sets": tool_sets}
output_filename = "tool_library.json"
with open(output_filename, "w", encoding="utf-8") as f:
    json.dump(tool_library, f, indent=2)

print(f"\nMigration complete! Robust library saved to '{output_filename}'.")
print("You can now delete migrate_tools.py and the original tools.py.")