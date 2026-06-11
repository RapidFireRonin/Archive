import dearpygui.dearpygui as dpg
from openai import OpenAI
import json
import os
import time

# Global imports for dynamic execution:
from pydantic import BaseModel, Field, validator
from typing import List, Literal, Optional, Union, Dict, Any
from pydantic import HttpUrl

# -----------------------------
# Define available execution functions for pyautogui control.
# -----------------------------
def move_mouse(x: int, y: int, duration: Optional[float] = 0.0):
    import pyautogui
    duration = duration if duration is not None else 0.0
    print(f"Moving mouse to ({x}, {y}) over {duration} seconds")
    pyautogui.moveTo(x, y, duration=duration)

def click(x: int, y: int, clicks: int = 1, interval: float = 0.0):
    import pyautogui
    print(f"Clicking at ({x}, {y}) {clicks} times with {interval} sec interval")
    pyautogui.click(x, y, clicks=clicks, interval=interval)

def write_text(text: str, interval: float = 0.0):
    import pyautogui
    print(f"Writing text: {text} with {interval} sec interval")
    pyautogui.write(text, interval=interval)

def press_hotkey(keys: List[str]):
    import pyautogui
    print(f"Pressing hotkey: {keys}")
    pyautogui.hotkey(*keys)

# Mapping of function names to implementations.
EXECUTION_FUNCTIONS: Dict[str, Any] = {
    "move_mouse": move_mouse,
    "click": click,
    "write_text": write_text,
    "press_hotkey": press_hotkey,
}

# -----------------------------
# Define a flat Action Schema.
# -----------------------------
class ActionModel(BaseModel):
    function: Literal["move_mouse", "click", "write_text", "press_hotkey"] = Field(
        ..., description="Function to execute"
    )
    parameters: Dict[str, Any] = Field(
        ..., description="Parameters for the function"
    )

# Alias for compatibility with your UI:
UserModel = ActionModel

# -----------------------------
# Define auxiliary models for pyautogui control.
# These represent individual actions (unchanged).
# -----------------------------
class MoveMouseModel(BaseModel):
    action: Literal["move"]
    x: int = Field(..., description="New X coordinate to move to")
    y: int = Field(..., description="New Y coordinate to move to")
    duration: Optional[float] = Field(None, description="Duration of the move in seconds")

class ClickAction(BaseModel):
    action: Literal["click"]
    x: int = Field(..., description="X coordinate for the click")
    y: int = Field(..., description="Y coordinate for the click")
    clicks: Optional[int] = Field(None, description="Number of clicks")
    interval: Optional[float] = Field(None, description="Delay between clicks in seconds")

class WriteAction(BaseModel):
    action: Literal["write"]
    text: str = Field(..., description="Text to type")
    interval: Optional[float] = Field(None, description="Delay between keystrokes in seconds")

class HotkeyAction(BaseModel):
    action: Literal["hotkey"]
    keys: List[str] = Field(..., description="List of keys to press together")

PyAutoGUIAction = Union[ClickAction, MoveMouseModel, WriteAction, HotkeyAction]

class PyAutoGUIConfig(BaseModel):
    library: Literal["pyautogui"] = Field("pyautogui", description="The automation library to use")
    actions: List[PyAutoGUIAction] = Field(..., description="Sequence of pyautogui actions to perform")

# -----------------------------
# Define ExecutionStep for fallback injection.
# -----------------------------
class ExecutionStep(BaseModel):
    function: Literal["move_mouse", "click", "write_text", "press_hotkey"] = Field(
        ..., description="Function to execute"
    )
    parameters: Dict[str, Any] = Field(
        ..., description="Parameters for the function"
    )
    class Config:
        extra = "allow"

# -----------------------------
# Create custom OpenAI client.
# -----------------------------
client = OpenAI()  # Assumes your custom client supports text_format in parse

# -----------------------------
# Agent storage.
# -----------------------------
agents_file = "agents.json"
agents = {}  # Each agent: { "system_prompt": str, "pydantic_model": str }

# -----------------------------
# Global variables for model builder fields.
# -----------------------------
field_rows = []   # List to track field row IDs
next_field_id = 1  # Unique id counter for each new field

# -----------------------------
# Debug Logging
# -----------------------------
debug_messages = []

def log_debug(message: str):
    global debug_messages
    debug_messages.append(message)
    dpg.set_value("debug_output", "\n".join(debug_messages))
    print(message)

# -------------------------------------------------------------------------
# 1. Agent Management Functions
# -------------------------------------------------------------------------
def load_agents_from_file():
    global agents
    if os.path.exists(agents_file):
        with open(agents_file, "r") as f:
            try:
                data = json.load(f)
                agents = data if isinstance(data, dict) else {}
            except json.JSONDecodeError:
                agents = {}
    update_agents_list()

def save_agents_to_file():
    with open(agents_file, "w") as f:
        json.dump(agents, f, indent=4)

def update_agents_list():
    if dpg.does_item_exist("selected_agent"):
        dpg.configure_item("selected_agent", items=list(agents.keys()))

def save_agent():
    name = dpg.get_value("agent_name").strip()
    system_prompt = dpg.get_value("agent_prompt").strip()
    mode = dpg.get_value("model_mode")
    model_code = (dpg.get_value("model_preview").strip() if mode == "Builder" 
                  else dpg.get_value("model_code_paste").strip())
    if not name:
        dpg.set_value("output_text", "Agent name is required.")
        return
    agents[name] = {"system_prompt": system_prompt, "pydantic_model": model_code}
    save_agents_to_file()
    update_agents_list()
    dpg.set_value("selected_agent", name)
    dpg.set_value("output_text", f"Agent '{name}' saved successfully.")

def delete_agent():
    selected_agent = dpg.get_value("selected_agent")
    if selected_agent in agents:
        del agents[selected_agent]
        save_agents_to_file()
        update_agents_list()
        dpg.set_value("agent_name", "")
        dpg.set_value("agent_prompt", "")
        dpg.set_value("model_preview", "")
        dpg.set_value("model_code_paste", "")
        dpg.set_value("output_text", f"Agent '{selected_agent}' deleted.")
    else:
        dpg.set_value("output_text", "No agent selected or agent does not exist.")

def load_agent():
    selected_agent = dpg.get_value("selected_agent")
    if selected_agent in agents:
        agent_data = agents[selected_agent]
        dpg.set_value("agent_name", selected_agent)
        dpg.set_value("agent_prompt", agent_data.get("system_prompt", ""))
        dpg.set_value("model_preview", agent_data.get("pydantic_model", ""))
        dpg.set_value("model_code_paste", agent_data.get("pydantic_model", ""))
        dpg.set_value("output_text", f"Agent '{selected_agent}' loaded.")
    else:
        dpg.set_value("output_text", "Selected agent not found.")

# -------------------------------------------------------------------------
# 2. Model Builder Functions (for Builder Mode)
# -------------------------------------------------------------------------
def add_field(sender, app_data, user_data):
    global next_field_id
    field_id = next_field_id
    next_field_id += 1
    field_rows.append(field_id)
    with dpg.group(horizontal=True, parent="fields_group", tag=f"field_row_{field_id}"):
        dpg.add_input_text(label="Field Name", width=150, tag=f"field_name_{field_id}")
        dpg.add_combo(label="Field Type", width=150,
                      items=["str", "int", "float", "bool", "list[str]", "list[int]"],
                      default_value="str", tag=f"field_type_{field_id}")
        dpg.add_button(label="Remove", callback=remove_field_callback, user_data=field_id)
    generate_model_code()  # Update preview after adding

def remove_field_callback(sender, app_data, user_data):
    field_id = user_data
    if field_id in field_rows:
        field_rows.remove(field_id)
        if dpg.does_item_exist(f"field_row_{field_id}"):
            dpg.delete_item(f"field_row_{field_id}", children_only=False)
        generate_model_code()  # Refresh the model code preview after removal
        # Force a refresh of the fields group by tweaking its height.
        dpg.configure_item("fields_group", height=149)
        dpg.configure_item("fields_group", height=150)

def generate_model_code():
    class_name = dpg.get_value("model_class_name").strip() or "UserModel"
    code_lines = [
        "from pydantic import BaseModel, Field",
        "from typing import List",
        "",
        f"class {class_name}(BaseModel):"
    ]
    for fid in field_rows:
        field_name = dpg.get_value(f"field_name_{fid}").strip()
        field_type = dpg.get_value(f"field_type_{fid}")
        if field_name:
            code_lines.append(f"    {field_name}: {field_type}")
    if len(code_lines) == 4:
        code_lines.append("    pass")
    generated_code = "\n".join(code_lines)
    dpg.set_value("model_preview", generated_code)

# -------------------------------------------------------------------------
# 3. Execution Functions for Actions
# -------------------------------------------------------------------------
def execute_function(action):
    func_name = getattr(action, "function", None)
    if func_name in EXECUTION_FUNCTIONS:
        log_debug(f"Executing {func_name} with parameters {action.parameters}")
        EXECUTION_FUNCTIONS[func_name](**action.parameters)
    else:
        log_debug(f"No execution function defined for '{func_name}'")

# -------------------------------------------------------------------------
# 4. Generate Response and Execute
# -------------------------------------------------------------------------
def generate_response():
    user_input = dpg.get_value("input_prompt").strip()
    selected_agent = dpg.get_value("selected_agent")
    if not selected_agent or selected_agent not in agents:
        dpg.set_value("output_text", "Please select a valid agent.")
        return
    if not user_input:
        dpg.set_value("output_text", "Please enter a prompt.")
        return

    agent_data = agents[selected_agent]
    system_prompt = agent_data.get("system_prompt", "")
    mode = dpg.get_value("model_mode")
    model_code = (dpg.get_value("model_preview").strip() if mode == "Builder" 
                  else dpg.get_value("model_code_paste").strip())
    if not model_code.strip():
        dpg.set_value("output_text", "No Pydantic model code defined; generating plain text response.")
        response = client.responses.create(
            model="gpt-4o",
            input=f"{system_prompt}\n\n{user_input}"
        )
        dpg.set_value("output_text", response.output_text)
        return

    # Use a local namespace that includes our global definitions
    local_namespace = dict(globals())
    try:
        exec(model_code, local_namespace)
        log_debug("Local namespace keys: " + str(list(local_namespace.keys())))
    except Exception as e:
        dpg.set_value("output_text", f"Error in model code:\n{e}")
        return

    model_name = dpg.get_value("model_class_name").strip() or "UserModel"
    model_class = local_namespace.get(model_name, None)
    if not model_class:
        for key, value in local_namespace.items():
            if isinstance(value, type) and issubclass(value, BaseModel) and value is not BaseModel:
                model_class = value
                local_namespace[model_name] = model_class
                log_debug(f"Aliased '{key}' as '{model_name}'")
                break
    if not model_class:
        dpg.set_value("output_text", f"Could not find the specified model class '{model_name}' in the model code.\nAvailable: {list(local_namespace.keys())}")
        return

    try:
        response = client.responses.parse(
            model="gpt-4o",
            input=f"{system_prompt}\n\n{user_input}",
            instructions="Output valid JSON matching the ActionModel schema. Output a single action object.",
            text_format=model_class
        )
        log_debug("Raw API response output: " + str(response.output))
    except Exception as e:
        dpg.set_value("output_text", f"Error generating response:\n{e}")
        return

    try:
        # Expecting a single action object
        action = response.output[0].content[0].parsed
        structured_json = action.model_dump_json(indent=2)
        dpg.set_value("output_text", f"Structured Response:\n{structured_json}")
        execute_function(action)
    except Exception as e:
        dpg.set_value("output_text", f"Error parsing structured response:\n{e}")

# -------------------------------------------------------------------------
# 5. Setup DearPyGui UI
# -------------------------------------------------------------------------
dpg.create_context()

with dpg.window(label="OpenAI Prompt UI", width=980, height=980):
    dpg.add_text("Agent Management")
    dpg.add_combo(list(agents.keys()), tag="selected_agent", callback=load_agent, width=300)
    dpg.add_input_text(label="Agent Name", tag="agent_name", width=300)
    dpg.add_input_text(label="System Prompt", tag="agent_prompt", multiline=True, width=600, height=80)
    dpg.add_button(label="Save Agent", callback=save_agent)
    dpg.add_button(label="Delete Agent", callback=delete_agent)
    dpg.add_separator()

    dpg.add_text("Model Input Mode:")
    dpg.add_radio_button(items=["Builder", "Paste"], tag="model_mode", default_value="Builder", horizontal=True)

    with dpg.group(tag="builder_panel"):
        dpg.add_text("Pydantic Model Builder")
        dpg.add_input_text(label="Class Name", tag="model_class_name", default_value="UserModel", width=300)
        with dpg.group(horizontal=True):
            dpg.add_button(label="Add Field", callback=add_field)
            dpg.add_button(label="Generate Model Code", callback=generate_model_code)
        dpg.add_child_window(tag="fields_group", width=600, height=150)
        dpg.add_text("Generated Model Code Preview:")
        dpg.add_input_text(tag="model_preview", multiline=True, width=600, height=100, readonly=True)

    with dpg.group(tag="paste_panel"):
        dpg.add_text("Paste Pydantic Model Code:")
        dpg.add_input_text(tag="model_code_paste", multiline=True, width=600, height=100)

    def toggle_model_input_mode(sender, app_data, user_data):
        mode = dpg.get_value("model_mode")
        if mode == "Builder":
            dpg.configure_item("builder_panel", show=True)
            dpg.configure_item("paste_panel", show=False)
        else:
            dpg.configure_item("builder_panel", show=False)
            dpg.configure_item("paste_panel", show=True)
    dpg.set_item_callback("model_mode", toggle_model_input_mode)
    toggle_model_input_mode(None, None, None)

    dpg.add_separator()

    dpg.add_input_text(label="Enter your prompt:", tag="input_prompt", multiline=True, width=600, height=80)
    dpg.add_button(label="Generate Response", callback=generate_response)
    dpg.add_text("Response Output:", color=(200, 200, 200))
    dpg.add_input_text(tag="output_text", readonly=True, multiline=True, width=600, height=200)
    
    # Debug output widget to view raw API output and other messages.
    dpg.add_text("Debug Output:")
    dpg.add_input_text(tag="debug_output", multiline=True, readonly=True, width=600, height=150)
    
    dpg.add_text("Note: In your system prompt, list all available functions (e.g., move_mouse, click, write_text, press_hotkey) so the API outputs a single action object matching the schema.")

load_agents_from_file()

dpg.create_viewport(title="OpenAI UI", width=980, height=980)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
