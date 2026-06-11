import sys
import os
import ctypes
import typer
import json
from typing import Dict, Any, List as TypingList # Renamed to avoid conflict with list command
from pathlib import Path
import re
import eel
import keyboard
import time # Added for top-level type_keys
import io      # Added for run_command
import contextlib # Added for run_command
import subprocess # Added for run_command
import traceback # For detailed error logging

# Attempt to import openai, critical for agent features
try:
    import openai
except ImportError:
    print("WARNING: OpenAI library not found. Please install it: pip install openai")
    openai = None # Set to None so we can check its availability later

# --- Auto-elevate to administrator ---
def ensure_admin():
    if os.name == 'nt':
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        except Exception:
            is_admin = False
        if not is_admin:
            params = ' '.join([f'"{arg}"' for arg in sys.argv])
            ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
            sys.exit(0)

ensure_admin()

app = typer.Typer()

REGISTRY_FILE = Path(__file__).parent / "typer_registry.json"
WEB_DIR = str(Path(__file__).parent / "eel")

# --- Utility, Registry, and Command Execution ---
def type_keys_utility(text_input, wait_time_seconds): # Renamed params for clarity
    """
    (This is a top-level utility function, distinct from the 'type_keys' command in the registry)
    Waits for 'wait_time_seconds', then types the specified 'text_input'
    (which can include special keys like {enter}, {tab}, etc. in curly braces)
    into the currently active window.
    'text_input' can be a comma-separated string or a list of keys/text.
    Requires administrator privileges on Windows for full functionality.
    """
    try:
        is_admin_check = ctypes.windll.shell32.IsUserAnAdmin() != 0
    except AttributeError:
        is_admin_check = False # Not Windows or ctypes unavailable
    
    if os.name == 'nt' and not is_admin_check:
        print("Warning: type_keys_utility may not function correctly without administrator privileges on Windows.")
        # Not raising PermissionError to allow attempts, but some actions might fail.

    time.sleep(float(wait_time_seconds))

    segments_to_type = []
    if isinstance(text_input, str):
        # This version primarily supports comma-separated special keys or plain text.
        # For 'Hello{enter}World', it would treat '{enter}' as literal unless it's a standalone item.
        # Example: "mytext,{enter},moretext" OR "Hello{enter}World" (parsed by regex below)
        pattern = r"({[^}]+})" # Regex to find {key} sequences
        parts = re.split(pattern, text_input)
        segments_to_type.extend([p for p in parts if p]) # Filter empty strings from split
    elif isinstance(text_input, TypingList):
        for item_in_list in text_input:
            if isinstance(item_in_list, str):
                parts = re.split(r"({[^}]+})", item_in_list)
                segments_to_type.extend([p for p in parts if p])
            else:
                segments_to_type.append(str(item_in_list)) # Convert non-string list items
    else:
        # Fallback for other types: convert to string and parse as if it was a single string input
        parts = re.split(r"({[^}]+})", str(text_input))
        segments_to_type.extend([p for p in parts if p])

    for item in segments_to_type:
        if item.startswith('{') and item.endswith('}'):
            special_key_name = item[1:-1] # Case might matter for keyboard.send (e.g. 'Ctrl+Shift+a')
            try:
                keyboard.send(special_key_name)
            except Exception as e:
                print(f"Error sending special key '{special_key_name}' via type_keys_utility: {e}")
        elif item: # If it's a non-empty text segment
            keyboard.write(str(item), delay=0.01)


def save_registry(registry: Dict):
    REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(REGISTRY_FILE, "w", encoding="utf-8") as f:
            json.dump(registry, f, indent=2)
    except IOError as e:
        print(f"Error saving registry to {REGISTRY_FILE}: {e}")

def load_registry() -> Dict:
    if REGISTRY_FILE.exists():
        try:
            with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
                reg = json.load(f)
            # Basic validation for top-level structure and entry format
            if not isinstance(reg, dict):
                print(f"Warning: Registry file {REGISTRY_FILE} top level is not a dictionary. Re-initializing.")
                save_registry({})
                return {}

            for cmd_name, entry in reg.items():
                if not (isinstance(entry, dict) and
                        "code" in entry and isinstance(entry["code"], str) and
                        "args" in entry and isinstance(entry["args"], dict) and
                        "description" in entry and isinstance(entry["description"], str) and
                        "dependencies" in entry and isinstance(entry["dependencies"], list)):
                    print(f"Warning: Registry entry for '{cmd_name}' in {REGISTRY_FILE} is malformed or missing required typed keys. Re-initializing registry.")
                    save_registry({})
                    return {}
            return reg # Valid registry loaded
        except json.JSONDecodeError:
            print(f"Warning: Registry file {REGISTRY_FILE} is corrupted (JSONDecodeError). Creating a new empty registry file.")
            save_registry({})
            return {}
        except IOError as e:
            print(f"Error reading registry file {REGISTRY_FILE}: {e}. Returning empty registry.")
            # Don't attempt to save if read error, could be permissions
            return {}
    else:
        # File doesn't exist, create an empty one
        print(f"Registry file {REGISTRY_FILE} not found. Creating a new empty registry file.")
        save_registry({})
        return {}

def make_command_func(code: str, args_spec: dict):
    arg_names = list(args_spec.keys())
    arg_str = ", ".join(arg_names)
    indented_code = "\n".join([f"    {line}" for line in code.splitlines()])
    func_code_str = f"def _dynamic_func({arg_str}):\n{indented_code}"
    
    exec_globals = {
        "os": os, "sys": sys, "ctypes": ctypes, "json": json,
        "Path": Path, "re": re, "eel": eel, "keyboard": keyboard,
        "time": time, "subprocess": subprocess, "print": print,
        "type_keys_utility": type_keys_utility # Expose the utility
    }
    local_vars = {}
    try:
        exec(func_code_str, exec_globals, local_vars)
    except Exception as e:
        print(f"Error compiling dynamic function from code snippet:\n---\n{code}\n---\nError: {e}")
        raise
    return local_vars["_dynamic_func"]


@eel.expose
def run_command(name: str, args_dict_str_values: Dict[str, str]) -> str:
    """
    Executes a single command from the registry.
    Handles dependency installation, argument type conversion, and execution.
    """
    print(f"[DEBUG] run_command called with name={name}, args={args_dict_str_values}")
    reg = load_registry()
    print(f"[DEBUG] Registry loaded: {list(reg.keys())}")
    entry = reg.get(name)
    if not entry:
        print(f"[ERROR] No such command: {name}")
        return f"Error: No such command: {name}"

    # --- Dependency Installation ---
    deps = entry.get("dependencies", [])
    print(f"[DEBUG] Dependencies for '{name}': {deps}")
    if deps:
        for dep_item in deps:
            dep = str(dep_item).strip()
            if not dep:
                print(f"[DEBUG] Skipping empty dependency entry.")
                continue
            try:
                module_name_to_check = dep.split("[",1)[0].split("==")[0].split(">=")[0].split("<=")[0].split("!=")[0].replace("-", "_").strip()
                print(f"[DEBUG] Checking/Installing dependency: {dep} (module: {module_name_to_check})")
                # Basic parsing for module name (e.g., 'requests' from 'requests>=2.0')
                module_name_to_check = dep.split("[",1)[0].split("==")[0].split(">=")[0].split("<=")[0].split("!=")[0].replace("-", "_").strip()
                if not module_name_to_check: continue
                __import__(module_name_to_check)
            except ImportError:
                install_log = f"Attempting to install missing dependency: {dep}\n"
                try:
                    # Try uv first
                    try:
                        # Capture output to avoid polluting console unless error
                        result = subprocess.run([sys.executable, "-m", "uv", "pip", "install", dep], 
                                              capture_output=True, text=True, check=True)
                        install_log += f"Successfully installed {dep} using uv.\n{result.stdout}\n"
                    except (subprocess.CalledProcessError, FileNotFoundError) as uv_err:
                        install_log += f"uv installation failed for {dep}: {getattr(uv_err, 'stderr', str(uv_err))}. Trying pip.\n"
                        result = subprocess.run([sys.executable, "-m", "pip", "install", dep],
                                              capture_output=True, text=True, check=True)
                        install_log += f"Successfully installed {dep} using pip.\n{result.stdout}\n"
                    print(install_log.strip()) # Print combined log
                except subprocess.CalledProcessError as e_install:
                    # Error already has stdout/stderr if check=True and capture_output=True
                    output = e_install.stderr or e_install.stdout or "No output from installation attempt."
                    return f"Error: Failed to install dependency '{dep}': {e_install}\nOutput:\n{output}"
                except Exception as e_generic_install:
                    return f"Error: A general error occurred installing '{dep}': {e_generic_install}"
            except Exception as e_import_check: # Catch other errors during import check
                 return f"Error: Could not verify/import dependency '{dep}': {e_import_check}"
    print(f"[DEBUG] Dependency installation completed for '{name}'")

    # --- Argument Type Conversion ---
    arg_types_spec = entry.get("args", {})
    print(f"[DEBUG] Args spec for '{name}': {arg_types_spec}")
    typed_args_values = [] # Store only values in order
    
    # Ensure all required args (as defined in spec) are present before attempting conversion
    for arg_name in arg_types_spec.keys():
        if arg_name not in args_dict_str_values:
            # All args defined in spec are currently considered required by run_command's logic
            return f"Error: Missing argument '{arg_name}' for command '{name}'. Provided keys: {list(args_dict_str_values.keys())}"

    # Convert arguments based on type spec
    for arg_name, arg_type_str_raw in arg_types_spec.items():
        arg_type_str = str(arg_type_str_raw).lower() # Ensure string and normalize
        val_str = args_dict_str_values.get(arg_name) # Already checked presence above
        
        try:
            if arg_type_str.startswith('float'): typed_args_values.append(float(val_str))
            elif arg_type_str.startswith('int'): typed_args_values.append(int(val_str))
            elif arg_type_str.startswith('bool'):
                typed_args_values.append(val_str.lower() in ['true', '1', 'yes', 'y', 'on'])
            elif arg_type_str.startswith('list'):
                try: # Try parsing as JSON list first
                    loaded_val = json.loads(val_str)
                    if not isinstance(loaded_val, list): raise ValueError("JSON was not a list")
                    typed_args_values.append(loaded_val)
                except (json.JSONDecodeError, ValueError): # Fallback to comma-separated
                    # Allow empty strings if comma-separated, e.g. "a,,b" -> ["a", "", "b"]
                    typed_args_values.append([v.strip() for v in val_str.split(',')])
            elif arg_type_str.startswith('dict'):
                 loaded_val = json.loads(val_str) # Expect JSON string for dict
                 if not isinstance(loaded_val, dict): raise ValueError("JSON was not a dict")
                 typed_args_values.append(loaded_val)
            else: # Default to string
                typed_args_values.append(val_str)
        except ValueError as e:
            return f"Error: Argument '{arg_name}' value '{val_str}' cannot be converted to {arg_type_str}: {e}"
        except json.JSONDecodeError as e:
            return f"Error: Argument '{arg_name}' (type {arg_type_str}) received invalid JSON string '{val_str}': {e}"

    # --- Code Execution ---
    code_to_run = entry["code"]
    # Auto-prepend import statements for dependencies if not present in the code itself
    import_lines_to_prepend = []
    if deps:
        for dep_item in deps:
            dep = str(dep_item).strip()
            module_name_to_import = dep.split("[",1)[0].split("==")[0].replace("-", "_").strip()
            if module_name_to_import and f"import {module_name_to_import}" not in code_to_run and f"from {module_name_to_import}" not in code_to_run:
                import_lines_to_prepend.append(f"import {module_name_to_import}")
    
    if import_lines_to_prepend:
        code_to_run = "\n".join(import_lines_to_prepend) + "\n" + code_to_run
        
    func = make_command_func(code_to_run, arg_types_spec)
    
    # Capture stdout
    stdout_capture = io.StringIO()
    result_val = None; error_occurred = False
    try:
        with contextlib.redirect_stdout(stdout_capture):
            result_val = func(*typed_args_values) # Pass values in order
    except Exception as e:
        result_val = f"RUNTIME ERROR in '{name}': {type(e).__name__}: {e}\nTraceback:\n{traceback.format_exc()}"
        error_occurred = True
        
    printed_output = stdout_capture.getvalue().strip()
    
    if error_occurred: # Result already contains the error message
        return result_val 
    elif result_val is not None:
        # For list or dict results, pretty print them for better readability
        if isinstance(result_val, (list, dict, tuple)): # Added tuple
            try:
                # Use default=str to handle non-serializable objects within complex types
                result_str = json.dumps(result_val, indent=2, default=str)
                return f"Result: {result_str}"
            except TypeError: # In case of non-serializable objects that default=str can't handle (rare)
                return f"Result (non-JSON serializable): {str(result_val)}"
        return f"Result: {str(result_val)}"
    elif printed_output:
        return f"Output:\n{printed_output}" # Add newline for multiline output
    else:
        return f"Command '{name}' executed successfully with no explicit return value or printed output."

# --- Eel Exposed Functions for Command Management and Agent Interaction ---

@eel.expose
def agent_add_function(prompt: str) -> str:
    if not openai: # Check if openai module was imported successfully
        return "<b>OpenAI library not available. Cannot use agent_add_function.</b>"
        
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return "<b>OPENAI_API_KEY not set. Cannot use agent_add_function.</b>"
    
    try:
        client = openai.OpenAI(api_key=api_key)
    except Exception as e:
        return f"<b>Error initializing OpenAI client: {e}</b>"

    sys_prompt = (
        "You are an expert Python automation developer. "
        "Given a user's description, generate a new Python function for a command registry system. "
        "Respond ONLY in JSON with keys: name (string, snake_case), code (string, Python function body only), "
        "args (dict of arg_name:type_string, e.g., {\"url\":\"str\", \"count\":\"int\"}), "
        "description (string, brief help text for the command), dependencies (list of strings, e.g., [\"requests\", \"pytube\"] for pip install). "
        "The 'code' should use the exact argument names defined in 'args'. Do not include 'def function_name(...):' or any leading/trailing whitespace in 'code'. "
        "If no arguments are needed, 'args' should be an empty dict {}. If no dependencies, 'dependencies' should be an empty list []. "
        "Example: {\"name\": \"say_hello\", \"code\": \"print(f'Hello, {name}!')\", \"args\": {\"name\": \"str\"}, \"description\": \"Say hello to someone.\", \"dependencies\": []}"
    )
    reply_content = "N/A" # Initialize for error reporting
    try:
        response = client.chat.completions.create(
            model="gpt-4o", # Or your preferred model
            messages=[{"role": "system", "content": sys_prompt}, {"role": "user", "content": prompt}],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        reply_content = response.choices[0].message.content.strip()
        func_obj = json.loads(reply_content)
        
        # Validate the structure and types from LLM response
        name = func_obj.get('name')
        code = func_obj.get('code')
        args = func_obj.get('args', {})
        desc = func_obj.get('description', '')
        deps = func_obj.get('dependencies', [])

        if not (name and isinstance(name, str) and
                code and isinstance(code, str) and
                isinstance(args, dict) and
                isinstance(desc, str) and
                isinstance(deps, list)):
            return f"<b>Agent error:</b> LLM returned malformed JSON structure or incorrect types. Reply: <pre>{reply_content}</pre>"

        reg = load_registry()
        if name in reg:
            return f"<b>Agent error:</b> Function '{name}' already exists in the registry."
        
        # All good, add to registry
        reg[name] = {"code": code, "args": args, "description": desc, "dependencies": deps}
        save_registry(reg)
        # Refresh command list in UI if possible
        if hasattr(eel, 'refresh_commands_in_ui') and callable(eel.refresh_commands_in_ui):
            eel.refresh_commands_in_ui(list_commands()) # list_commands() returns the formatted list for UI
        return f"<b>Success!</b> Added function '<b>{name}</b>' to registry.<br>Description: {desc}<br>Args: {args}<br><pre>{code}</pre>"
    except json.JSONDecodeError:
        return f"<b>Agent error:</b> LLM did not return valid JSON. Reply: <pre>{reply_content}</pre>"
    except openai.APIError as e:
        return f"<b>OpenAI API Error:</b> {e}"
    except Exception as e:
        return f"<b>Agent error:</b> {e}<br>Traceback: <pre>{traceback.format_exc()}</pre>LLM Reply (if any): <pre>{reply_content}</pre>"


@eel.expose
def agent_edit_function(prompt: str) -> str:
    if not openai:
        return "<b>OpenAI library not available. Cannot use agent_edit_function.</b>"
        
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return "<b>OPENAI_API_KEY not set. Cannot use agent_edit_function.</b>"

    try:
        client = openai.OpenAI(api_key=api_key)
    except Exception as e:
        return f"<b>Error initializing OpenAI client: {e}</b>"

    reg = load_registry()
    _list_builtin = __builtins__.list # Ensure use of built-in list
    existing_cmd_info = "\n".join([f"- {name}: {data.get('description', '')} (Args: {data.get('args', {})})" for name, data in reg.items()])
    if not existing_cmd_info:
        existing_cmd_info = "No commands currently in registry."
    
    sys_prompt = (
        "You are an expert Python automation developer. "
        "Given a user's request to modify an existing command, update its definition. "
        f"Current commands in registry:\n{existing_cmd_info}\n\n"
        "You MUST choose an existing command name from the list above to edit. Do not invent new names. "
        "If the user's request does not clearly map to an existing command, or if no commands exist, respond with {\"error\": \"No matching command found to edit based on the request.\"}. "
        "Respond ONLY in JSON with keys: name (string, the exact existing name of the command to edit), "
        "code (string, new Python function body only, no def line), args (dict, new arg_name:type_string spec), "
        "description (string, new brief help text), dependencies (list of strings, new dependencies). "
        "All fields (code, args, description, dependencies) should reflect the *updated* state of the command. "
        "Example for editing 'say_hello': {\"name\": \"say_hello\", \"code\": \"print(f'Greetings, {name} dear friend!')\", \"args\": {\"name\": \"str\"}, \"description\": \"Greets someone warmly.\", \"dependencies\": []}"
    )
    reply_content = "N/A"
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": sys_prompt}, {"role": "user", "content": prompt}],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        reply_content = response.choices[0].message.content.strip()
        func_obj = json.loads(reply_content)

        if "error" in func_obj:
            return f"<b>Agent info:</b> {func_obj['error']}"

        name = func_obj.get('name')
        code = func_obj.get('code')
        args = func_obj.get('args', {})
        desc = func_obj.get('description', '')
        deps = func_obj.get('dependencies', [])

        if not name or name not in reg:
            valid_names_str = ', '.join(reg.keys()) if reg else "None"
            return f"<b>Agent error:</b> Command '{name}' (chosen by LLM) does not exist in the registry or was not provided by LLM. Valid names: {valid_names_str}"
        
        # Validate types of updated fields
        if not (isinstance(code, str) and
                isinstance(args, dict) and
                isinstance(desc, str) and
                isinstance(deps, list)):
            return f"<b>Agent error:</b> LLM returned malformed JSON structure or incorrect types for updated command fields. Reply: <pre>{reply_content}</pre>"
        
        reg[name] = {"code": code, "args": args, "description": desc, "dependencies": deps}
        save_registry(reg)
        if hasattr(eel, 'refresh_commands_in_ui') and callable(eel.refresh_commands_in_ui):
            eel.refresh_commands_in_ui(list_commands())
        return f"<b>Success!</b> Edited function '<b>{name}</b>' in registry."
    except json.JSONDecodeError:
        return f"<b>Agent error:</b> LLM did not return valid JSON. Reply: <pre>{reply_content}</pre>"
    except openai.APIError as e:
        return f"<b>OpenAI API Error:</b> {e}"
    except Exception as e:
        return f"<b>Agent error:</b> {e}<br>Traceback: <pre>{traceback.format_exc()}</pre>LLM Reply (if any): <pre>{reply_content}</pre>"

@eel.expose
def list_commands() -> TypingList[Dict]:
    reg = load_registry()
    cmds = []
    for name, entry in reg.items():
        # Assuming entry is already validated by load_registry
        cmds.append({
            "name": name,
            "code": entry.get("code", ""), # Should always exist due to validation
            "args": ', '.join(f'{k}:{v}' for k, v in entry.get("args", {}).items()) if entry.get("args") else "None",
            "description": entry.get("description", ""), # Should always exist
            "dependencies": ', '.join(entry.get("dependencies", [])) if entry.get("dependencies") else "None"
        })
    return cmds

@eel.expose
def add_command(name: str, code: str, args_str: str, desc: str, deps_str: str = "") -> str:
    reg = load_registry()
    name = name.strip()
    if not name: return "Command name cannot be empty."
    if name in reg:
        return f"Command '{name}' already exists."
    
    args_dict = {}
    if args_str and args_str.strip():
        try:
            for arg_item in args_str.split(","):
                arg_item = arg_item.strip()
                if not arg_item: continue # Skip empty parts if user types "arg1, ,arg2"
                if ":" in arg_item:
                    k, v = arg_item.split(":", 1)
                    args_dict[k.strip()] = v.strip()
                else: # Argument without type, assume str
                    args_dict[arg_item] = "str" 
        except Exception as e:
            return f"Error parsing arguments string: {e}. Expected format 'name:type' or just 'name' (defaults to type str)."
            
    dep_list = [d.strip() for d in deps_str.split(",") if d.strip()] if deps_str and deps_str.strip() else []
    
    reg[name] = {"code": code, "args": args_dict, "description": desc, "dependencies": dep_list}
    save_registry(reg)
    if hasattr(eel, 'refresh_commands_in_ui') and callable(eel.refresh_commands_in_ui):
        eel.refresh_commands_in_ui(list_commands())
    return "OK"

@eel.expose
def edit_command(orig_name: str, new_name: str, code: str, args_str: str, desc: str, deps_str: str = "") -> str:
    reg = load_registry()
    orig_name = orig_name.strip()
    new_name = new_name.strip()

    if not orig_name: return "Original command name cannot be empty."
    if not new_name: return "New command name cannot be empty."

    if orig_name not in reg:
        return f"Command '{orig_name}' does not exist."
    
    if orig_name != new_name and new_name in reg:
        return f"Cannot rename to '{new_name}' as a command with that name already exists."

    args_dict = {}
    if args_str and args_str.strip():
        try:
            for arg_item in args_str.split(","):
                arg_item = arg_item.strip()
                if not arg_item: continue
                if ":" in arg_item:
                    k, v = arg_item.split(":", 1)
                    args_dict[k.strip()] = v.strip()
                else:
                     args_dict[arg_item.strip()] = "str" # Default to str
        except Exception as e:
            return f"Error parsing arguments string: {e}. Expected format 'name:type' or just 'name'."
                 
    dep_list = [d.strip() for d in deps_str.split(",") if d.strip()] if deps_str and deps_str.strip() else []
    
    updated_entry = {
        "code": code, 
        "args": args_dict, 
        "description": desc, 
        "dependencies": dep_list
    }

    if orig_name != new_name:
        del reg[orig_name]
    
    reg[new_name] = updated_entry
    save_registry(reg)
    if hasattr(eel, 'refresh_commands_in_ui') and callable(eel.refresh_commands_in_ui):
        eel.refresh_commands_in_ui(list_commands())
    return "OK"


@eel.expose
def delete_command(name: str) -> str:
    reg = load_registry()
    name = name.strip()
    if name in reg:
        del reg[name]
        save_registry(reg)
        if hasattr(eel, 'refresh_commands_in_ui') and callable(eel.refresh_commands_in_ui):
            eel.refresh_commands_in_ui(list_commands())
        return "OK"
    return f"Command '{name}' not found."

@eel.expose
def run_chain(chain_json_str: str) -> TypingList[str]:
    """
    Run a chain of commands. Each step is a dict with 'command' and 'args'.
    Args referencing previous outputs use $N (N = 0-indexed step).
    """
    try:
        chain_data = json.loads(chain_json_str)
        steps = chain_data.get('steps', [])
        if not isinstance(steps, list):
            raise ValueError("Chain 'steps' must be a list.")
    except (json.JSONDecodeError, ValueError) as e:
        return [f"Error: Invalid chain JSON format. {e}"]
    
    outputs = []
    reg = load_registry() # Load once

    for idx, step_raw in enumerate(steps):
        if not isinstance(step_raw, dict):
            outputs.append(f"Error: Chain step {idx} is not a valid dictionary.")
            continue # Skip this step
        
        cmd_name = step_raw.get('command')
        raw_args = step_raw.get('args', {}) # Default to empty dict if args not present
        
        if not cmd_name or cmd_name not in reg:
            outputs.append(f"Error: Chain step {idx}: Command '{cmd_name}' not found or not specified.")
            continue
        if not isinstance(raw_args, dict): # Args must be a dictionary
            outputs.append(f"Error: Chain step {idx}, command '{cmd_name}': Args must be a dictionary.")
            continue

        resolved_args = {}
        try:
            for k, v_template in raw_args.items():
                if isinstance(v_template, str):
                    temp_val = v_template
                    # Replace all $N with corresponding outputs
                    # Iterate backwards to handle multi-digit N correctly (e.g. $10 before $1)
                    for i in range(len(outputs) - 1, -1, -1): 
                        placeholder = f"${i}"
                        prev_output_val = outputs[i]
                        
                        # Extract the core value from previous output string
                        actual_prev_val_str = str(prev_output_val) # Default to full string
                        if isinstance(prev_output_val, str):
                            if prev_output_val.startswith("Result: "):
                                actual_prev_val_str = prev_output_val[len("Result: "):]
                            elif prev_output_val.startswith("Output:\n"): # Note the potential newline
                                actual_prev_val_str = prev_output_val[len("Output:\n"):]
                            elif prev_output_val.startswith("Output: "): # Single line output
                                 actual_prev_val_str = prev_output_val[len("Output: "):]
                            # For errors, we might want to pass the error string or a specific marker
                            elif prev_output_val.startswith("RUNTIME ERROR") or prev_output_val.startswith("Error:"):
                                actual_prev_val_str = f"ERROR_FROM_STEP_{i}" # Or pass the full error

                        temp_val = temp_val.replace(placeholder, actual_prev_val_str)
                    resolved_args[k] = temp_val
                else:
                    resolved_args[k] = v_template # Pass non-string args (e.g. numbers, booleans from JSON) as is
        except Exception as e_resolve:
            outputs.append(f"Error resolving arguments for step {idx}, command '{cmd_name}': {e_resolve}")
            continue # Skip this step

        # Run the command for the current step
        step_result = run_command(cmd_name, resolved_args)
        outputs.append(step_result)
        
        # If a step results in an error, we might want to stop the chain or just record it
        if isinstance(step_result, str) and (step_result.startswith("Error:") or step_result.startswith("RUNTIME ERROR")):
            pass # Continue chain execution, error is recorded in `outputs`

    return outputs

# --- Old `agent_prompt` for simple command/chain selection (can be kept for comparison or simpler tasks) ---
@eel.expose
def agent_prompt_simple_select(prompt_text: str) -> str:
    if not openai:
        return "<b>OpenAI library not available. Cannot use agent_prompt_simple_select.</b>"
    if not prompt_text or not prompt_text.strip():
        return "<b>No prompt provided.</b>"
    
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return "<b>OPENAI_API_KEY not set.</b>"
    
    try:
        client = openai.OpenAI(api_key=api_key)
    except Exception as e:
        return f"<b>Error initializing OpenAI client: {e}</b>"
        
    reg = load_registry()
    if not reg:
        return "<b>Command registry is empty. Agent has no tools to select from.</b>"
    
    command_list_str = ""
    for name, entry in reg.items():
        args_str = ', '.join(f'{k}:{v}' for k,v in entry.get('args',{}).items())
        desc = str(entry.get('description','')).replace('"', "'").replace('\n', ' ') 
        command_list_str += f"- {name}: {desc} (args: {args_str or 'None'})\n"

    sys_prompt = f"""You are an intelligent agent that translates user requests into executable commands or simple chains of commands from a predefined registry.

Registered Commands:
{command_list_str}

User Request: "{prompt_text}"

Your Task:
1.  Analyze the user's request.
2.  If the request can be fulfilled by a single command, provide its name and arguments.
    Format: {{"command": "command_name", "args": {{"arg1": "value1", "arg2": "value2"}}}}
3.  If it requires a simple linear sequence, provide a chain. Use "$N" (e.g., "$0") for previous step outputs.
    Format: {{"steps": [{{"command": "cmd1", "args": {{"x": "foo"}}}}, {{"command": "cmd2", "args": {{"y": "$0"}}}}]}}
4.  If it cannot be mapped, respond: {{"error": "Could not map request to a known command/sequence."}}
5.  All argument values in your JSON must be strings. The system handles type conversion. For missing optional args, omit them from the 'args' dict. If all args for a command are defined in its spec, all must be provided.

Respond ONLY with the JSON structure.
"""
    agent_reply_json_str = "N/A"
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": f"User request: \"{prompt_text}\". Generate the JSON for execution."}
            ],
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        agent_reply_json_str = response.choices[0].message.content.strip()
        agent_choice = json.loads(agent_reply_json_str)

        if "error" in agent_choice:
            return f"<b>Agent Response:</b> {agent_choice['error']}"

        if "command" in agent_choice:
            cmd_name = agent_choice["command"]
            cmd_args = agent_choice.get("args", {})
            result = run_command(cmd_name, cmd_args)
            return f"<b>Agent (Simple Select) Chose Single Command:</b> <pre>{json.dumps(agent_choice, indent=2)}</pre><br><b>Result:</b> <pre>{result}</pre>"
        
        elif "steps" in agent_choice:
            chain_json_for_run_chain = json.dumps({"steps": agent_choice["steps"]})
            results = run_chain(chain_json_for_run_chain)
            results_html = "".join([f"<li>Step {i+1}: <pre>{res}</pre></li>" for i, res in enumerate(results)])
            return f"<b>Agent (Simple Select) Chose Chain:</b> <pre>{json.dumps(agent_choice, indent=2)}</pre><br><b>Results:</b><ul>{results_html}</ul>"
        
        else:
            return f"<b>Agent (Simple Select) Error:</b> Unexpected JSON from LLM: <pre>{agent_reply_json_str}</pre>"

    except json.JSONDecodeError:
        return f"<b>Agent (Simple Select) Error:</b> LLM did not return valid JSON. Reply: <pre>{agent_reply_json_str}</pre>"
    except openai.APIError as e:
        return f"<b>OpenAI API Error (Simple Select):</b> {e}"
    except Exception as e:
        return f"<b>Agent (Simple Select) Processing Error:</b> {e}<br><pre>{traceback.format_exc()}</pre><br>LLM Reply: <pre>{agent_reply_json_str}</pre>"




# ------------------- Typer CLI Commands -------------------
@app.command()
def add(name: str = typer.Option(..., help="Command name"),
        code: str = typer.Option(..., help="Python code for the function body (no def line)"),
        args: str = typer.Option("", help="Comma-separated list of arg:type, e.g., 'name:str,count:int'"),
        description: str = typer.Option("", help="Description/help for the command"),
        dependencies: str = typer.Option("", help="Comma-separated list of dependencies, e.g., 'requests,pyautogui'")):
    """Add a new command to the registry via CLI."""
    result = add_command(name, code, args, description, dependencies) # Calls the Eel-exposed one for consistency
    if result == "OK":
        typer.echo(f"Command '{name}' added successfully.")
    else:
        typer.echo(f"Error adding command: {result}", err=True)
        raise typer.Exit(code=1)

@app.command()
def edit(orig_name: str = typer.Option(..., help="Current command name to edit"),
         new_name: str = typer.Option(None, help="Optional new name for the command (if different from orig_name)"),
         code: str = typer.Option(None, help="New code for the function body (if changing)"),
         args: str = typer.Option(None, help="New comma-separated list of arg:type (if changing)"),
         description: str = typer.Option(None, help="New description/help (if changing)"),
         dependencies: str = typer.Option(None, help="New comma-separated list of dependencies (if changing)")):
    """Edit an existing command via CLI. Only provided fields will be updated."""
    reg = load_registry()
    if orig_name not in reg:
        typer.echo(f"Error: Command '{orig_name}' not found in registry.", err=True)
        raise typer.Exit(code=1)
    
    current_entry = reg[orig_name]
    
    # Use existing values if new ones are not provided
    final_new_name = new_name.strip() if new_name and new_name.strip() else orig_name
    final_code = code if code is not None else current_entry["code"]
    final_args_str = args if args is not None else ','.join(f"{k}:{v}" for k,v in current_entry["args"].items())
    final_desc = description if description is not None else current_entry["description"]
    final_deps_str = dependencies if dependencies is not None else ','.join(current_entry["dependencies"])

    result = edit_command(orig_name, final_new_name, final_code, final_args_str, final_desc, final_deps_str)
    if result == "OK":
        typer.echo(f"Command '{final_new_name}' (was '{orig_name}') updated successfully.")
    else:
        typer.echo(f"Error editing command: {result}", err=True)
        raise typer.Exit(code=1)

@app.command()
def delete(name: str = typer.Option(..., help="Command name to delete")):
    """Delete a command from the registry via CLI."""
    result = delete_command(name) # Calls the Eel-exposed one
    if result == "OK":
        typer.echo(f"Command '{name}' deleted successfully.")
    else:
        typer.echo(f"Error deleting command: {result}", err=True) # Result contains error message
        raise typer.Exit(code=1)

@app.command(name="list") # Explicitly name to avoid conflict
def list_cli_commands():
    """List all registered commands via CLI."""
    commands = list_commands() # Calls the Eel-exposed one that returns formatted list
    if not commands:
        typer.echo("No commands registered.")
        return
    
    typer.echo("Registered Commands:")
    for cmd in commands:
        typer.echo(f"- Name: {cmd['name']}")
        typer.echo(f"  Description: {cmd['description']}")
        typer.echo(f"  Args: {cmd['args']}")
        typer.echo(f"  Dependencies: {cmd['dependencies']}")
        # Optionally print code, can be verbose:
        # typer.echo(f"  Code Snippet: {cmd['code'][:100]}{'...' if len(cmd['code']) > 100 else ''}")
        typer.echo("---")

@app.command()
def run(command_name: str = typer.Argument(..., help="Name of the command to run."),
        command_args: TypingList[str] = typer.Argument(None, help="Arguments for the command, as 'key=value' pairs. E.g., name=Alice count=5")):
    """Run a registered command by name with specified arguments via CLI."""
    # This CLI run is different from eel.expose('run_command') due to arg parsing from list
    # but it calls the same core run_command logic.
    parsed_args_dict_str_values = {}
    if command_args:
        for arg_pair_str in command_args:
            if "=" not in arg_pair_str:
                typer.echo(f"Invalid argument format: '{arg_pair_str}'. Expected 'key=value'.", err=True)
                raise typer.Exit(code=1)
            key, value = arg_pair_str.split("=", 1)
            parsed_args_dict_str_values[key.strip()] = value.strip()
    
    # Use the same run_command logic as Eel for consistency
    result_message = run_command(command_name, parsed_args_dict_str_values)
    typer.echo(result_message)

@app.command()
def ui():
    """Launch the Eel-based web UI for managing and running commands."""
    print("[DEBUG] Entered ui() function")
    eel_index_path = Path(WEB_DIR) / "index.html"
    if not WEB_DIR or not eel_index_path.exists():
        print(f"Eel UI directory '{WEB_DIR}' or 'index.html' not found.")
        print("A placeholder UI will be created if you run the script without arguments (e.g., python your_script.py).")
        print("If running `python your_script.py ui` directly and index.html is missing, Eel may fail to start.")
        # We let Eel try to init; it will fail if index.html is truly not found.
        # The __main__ block handles creation if called with no args.

    eel.init(WEB_DIR)
    print("[DEBUG] eel.init(WEB_DIR) completed")
    try:
        print("[DEBUG] About to call eel.start() (default browser)")
        eel.start('index.html', size=(1300, 950), port=8091, block=True)
        print("[DEBUG] eel.start() returned (should not happen if block=True)")
    except Exception as e:
        print(f"[ERROR] Could not launch Eel UI with mode=False: {e}")
        print("Ensure you have a default browser configured and accessible.")


if __name__ == "__main__":
    # Ensure the eel directory and a placeholder index.html exist for the UI.
    eel_dir_path = Path(WEB_DIR)
    eel_index_path = eel_dir_path / "index.html"
    if not eel_dir_path.exists():
        eel_dir_path.mkdir(parents=True, exist_ok=True)
    # If no CLI arguments are given, launch the UI
    if len(sys.argv) == 1:
        ui()
    else:
        app()