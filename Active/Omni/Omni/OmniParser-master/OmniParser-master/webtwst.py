import dearpygui.dearpygui as dpg
from openai import OpenAI
import json
import os

# Create an OpenAI client (assuming you have the appropriate custom library installed)
client = OpenAI()

# Path to the JSON file that stores agent data
agents_file = "agents.json"
agents = {}  # Dictionary mapping agent names to { "system_prompt": str, "pydantic_model": str }

# Global variables for model builder fields
field_rows = []  # Track field row ids
next_field_id = 1  # Unique id for each new field

# -------------------------------------------------------------------------
# 1. Agent Management: Load/Save Functions
# -------------------------------------------------------------------------
def load_agents_from_file():
    """Load agents from a JSON file if it exists."""
    global agents
    if os.path.exists(agents_file):
        with open(agents_file, "r") as f:
            try:
                data = json.load(f)
                if isinstance(data, dict):
                    agents = data
                else:
                    agents = {}
            except json.JSONDecodeError:
                agents = {}
    update_agents_list()

def save_agents_to_file():
    """Save agents to a JSON file."""
    with open(agents_file, "w") as f:
        json.dump(agents, f, indent=4)

def update_agents_list():
    """Refresh the dropdown list with current agent names."""
    if dpg.does_item_exist("selected_agent"):
        dpg.configure_item("selected_agent", items=list(agents.keys()))

# -------------------------------------------------------------------------
# 2. Agent Management: Save, Delete, Load Agents
# -------------------------------------------------------------------------
def save_agent():
    """
    Save or update the agent with its system prompt and generated model code.
    """
    name = dpg.get_value("agent_name").strip()
    system_prompt = dpg.get_value("agent_prompt").strip()
    model_code = dpg.get_value("model_preview").strip()  # Use the generated model code

    if not name:
        dpg.set_value("output_text", "Agent name is required.")
        return

    agents[name] = {
        "system_prompt": system_prompt,
        "pydantic_model": model_code
    }
    save_agents_to_file()
    update_agents_list()
    dpg.set_value("selected_agent", name)
    dpg.set_value("output_text", f"Agent '{name}' saved successfully.")

def delete_agent():
    """Delete the selected agent."""
    selected_agent = dpg.get_value("selected_agent")
    if selected_agent in agents:
        del agents[selected_agent]
        save_agents_to_file()
        update_agents_list()
        dpg.set_value("agent_name", "")
        dpg.set_value("agent_prompt", "")
        dpg.set_value("model_preview", "")
        dpg.set_value("output_text", f"Agent '{selected_agent}' deleted.")
    else:
        dpg.set_value("output_text", "No agent selected or agent does not exist.")

def load_agent():
    """Load the selected agent into the UI fields."""
    selected_agent = dpg.get_value("selected_agent")
    if selected_agent in agents:
        agent_data = agents[selected_agent]
        dpg.set_value("agent_name", selected_agent)
        dpg.set_value("agent_prompt", agent_data.get("system_prompt", ""))
        dpg.set_value("model_preview", agent_data.get("pydantic_model", ""))
        dpg.set_value("output_text", f"Agent '{selected_agent}' loaded.")
    else:
        dpg.set_value("output_text", "Selected agent not found.")

# -------------------------------------------------------------------------
# 3. Model Builder Functions
# -------------------------------------------------------------------------
def add_field(sender, app_data, user_data):
    """Add a new field row to the model builder."""
    global next_field_id
    field_id = next_field_id
    next_field_id += 1
    field_rows.append(field_id)
    with dpg.group(horizontal=True, parent="fields_group", tag=f"field_row_{field_id}"):
        dpg.add_input_text(label="Field Name", width=150, tag=f"field_name_{field_id}")
        dpg.add_combo(label="Field Type", width=150, 
                      items=["str", "int", "float", "bool", "list[str]", "list[int]"],
                      default_value="str", tag=f"field_type_{field_id}")
        dpg.add_button(label="Remove", callback=lambda s, a, uid=field_id: remove_field(uid))

def remove_field(field_id):
    """Remove a field row from the model builder."""
    if field_id in field_rows:
        field_rows.remove(field_id)
        dpg.delete_item(f"field_row_{field_id}")

def generate_model_code():
    """
    Generate Pydantic model code from the model builder inputs.
    Generates import statements, a class definition with the chosen class name, and all fields.
    """
    class_name = dpg.get_value("model_class_name").strip() or "UserModel"
    code_lines = [
        "from pydantic import BaseModel",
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
# 4. Generate Response
# -------------------------------------------------------------------------
def generate_response():
    """
    Generate a response using the selected agent's system prompt and generated model code.
    The model code is dynamically executed and then used with text_format to parse the response.
    """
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
    model_code = agent_data.get("pydantic_model", "")
    if not model_code.strip():
        dpg.set_value("output_text", "No Pydantic model code defined; generating plain text response.")
        response = client.responses.create(
            model="gpt-4o",
            input=f"{system_prompt}\n\n{user_input}"
        )
        dpg.set_value("output_text", response.output_text)
        return

    # Dynamically execute the generated model code.
    local_namespace = {}
    try:
        exec(model_code, {}, local_namespace)
    except Exception as e:
        dpg.set_value("output_text", f"Error in generated model code:\n{e}")
        return

    # Get the model class from the generated code using the provided class name.
    model_class = local_namespace.get(dpg.get_value("model_class_name").strip() or "UserModel", None)
    if not model_class:
        dpg.set_value("output_text", "Could not find the specified model class in the generated code.")
        return

    # Call the custom parse method with text_format set to the generated model class.
    try:
        response = client.responses.parse(
            model="gpt-4o",
            input=f"{system_prompt}\n\n{user_input}",
            instructions="Output valid JSON matching the Pydantic schema.",
            text_format=model_class
        )
    except Exception as e:
        dpg.set_value("output_text", f"Error generating response:\n{e}")
        return

    # Directly retrieve the parsed structured object as in the image.
    try:
        structured_instance = response.output[0].content[0].parsed
        structured_json = structured_instance.model_dump_json(indent=2)
        dpg.set_value("output_text", f"Structured Response:\n{structured_json}")
    except Exception as e:
        dpg.set_value("output_text", f"Error parsing structured response:\n{e}")

# -------------------------------------------------------------------------
# 5. Setup DearPyGui UI
# -------------------------------------------------------------------------
dpg.create_context()

with dpg.window(label="OpenAI Prompt UI", width=900, height=900):
    # Agent Management Panel
    dpg.add_text("Agent Management")
    dpg.add_combo(list(agents.keys()), tag="selected_agent", callback=load_agent, width=300)
    dpg.add_input_text(label="Agent Name", tag="agent_name", width=300)
    dpg.add_input_text(label="System Prompt", tag="agent_prompt", multiline=True, width=600, height=80)
    dpg.add_button(label="Save Agent", callback=save_agent)
    dpg.add_button(label="Delete Agent", callback=delete_agent)
    dpg.add_separator()

    # Model Builder Panel
    dpg.add_text("Pydantic Model Builder")
    dpg.add_input_text(label="Class Name", tag="model_class_name", default_value="UserModel", width=300)
    with dpg.group(horizontal=True):
        dpg.add_button(label="Add Field", callback=add_field)
        dpg.add_button(label="Generate Model Code", callback=generate_model_code)
    dpg.add_child_window(tag="fields_group", width=600, height=150)
    dpg.add_text("Generated Model Code Preview:")
    dpg.add_input_text(tag="model_preview", multiline=True, width=600, height=100, readonly=True)
    dpg.add_separator()

    # Prompt and Response Panel
    dpg.add_input_text(label="Enter your prompt:", tag="input_prompt", multiline=True, width=600, height=80)
    dpg.add_button(label="Generate Response", callback=generate_response)
    dpg.add_text("Response Output:", color=(200, 200, 200))
    dpg.add_input_text(tag="output_text", readonly=True, multiline=True, width=600, height=200)
    dpg.add_text("Note: Use the model builder above to create your Pydantic model code.")

load_agents_from_file()

dpg.create_viewport(title="OpenAI UI", width=920, height=920)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
