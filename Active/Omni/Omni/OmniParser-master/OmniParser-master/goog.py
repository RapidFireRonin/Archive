import dearpygui.dearpygui as dpg
from openai import OpenAI
import json
import os
import win32com.client
import traceback
import re

client = OpenAI()
AGENTS_FILE = "agents.json"

# ---------- Load and Save Agents ----------
def load_agents():
    if os.path.exists(AGENTS_FILE):
        with open(AGENTS_FILE, 'r') as file:
            return json.load(file)
    return []

def save_agents(agents):
    with open(AGENTS_FILE, 'w') as file:
        json.dump(agents, file, indent=4)

agents = load_agents()

# ---------- Execute COM Commands ----------
def execute_com_command(com_object, method, arguments):
    """Executes a COM method dynamically and returns success/error message."""
    try:
        obj = win32com.client.Dispatch(com_object)
        attrs = method.split(".")
        for attr in attrs[:-1]:
            if "(" in attr:
                prop, idx = attr.rstrip(")").split("(")
                obj = getattr(obj, prop)[int(idx) - 1]
            else:
                obj = getattr(obj, attr)
        method_to_call = getattr(obj, attrs[-1])
        result = method_to_call(*arguments)
        return f"Success: {result}"
    except Exception as e:
        return f"COM Error: {str(e)}"

# ---------- Handle Tool Call ----------
def handle_tool_call(tool_call):
    """Executes tool function calls."""
    function_name = tool_call["function"]["name"]
    try:
        args = json.loads(tool_call["function"]["arguments"])
    except json.JSONDecodeError as e:
        return f"[ERROR] Invalid tool arguments JSON: {str(e)}"

    if function_name == "execute_com_command":
        return execute_com_command(
            args["com_object"],
            args["method"],
            args.get("arguments", [])
        )
    return "[ERROR] Function not implemented."

# ---------- Preprocess JSON from LLM ----------
def clean_json_response(raw_json):
    """Removes comments and ensures valid JSON format."""
    try:
        cleaned_json = re.sub(r'//.*', '', raw_json)  # Remove comments
        if not cleaned_json.strip():  # Check for empty responses
            return None
        return json.loads(cleaned_json.strip())
    except json.JSONDecodeError as e:
        print(f"[ERROR] Invalid JSON from LLM:\n{raw_json}\nError: {str(e)}")
        return None

# ---------- Task Execution ----------
def execute_task():
    """Generates a structured plan, executes all steps, and verifies completion."""
    task_input = dpg.get_value("task_input")
    selected_agent_name = dpg.get_value("agent_select")

    agent = next((a for a in agents if a["name"] == selected_agent_name), None)
    if not agent:
        dpg.set_value("output_console", "[ERROR] Agent not found.")
        return

    planning_prompt = f"""
    Break down the following request into explicit subtasks using ONLY the provided tools.

    User Request: '{task_input}'

    Respond ONLY with JSON in this format (NO comments, DO NOT return markdown):
    [
        {{
            "com_object": "COM object",
            "method": "Method to call",
            "arguments": ["arg1", "arg2"]
        }}
    ]
    """

    print("[LOG] Sending planning request to OpenAI...")
    completion = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": agent.get("system_prompt", "Use ONLY provided tools.")},
            {"role": "user", "content": planning_prompt}
        ],
        tools=agent["tools"],
        tool_choice="none",
        response_format={"type": "json_object"}  # ✅ FIXED: Corrected response format
    )

    raw_plan = completion.choices[0].message.content.strip()
    if not raw_plan:
        dpg.set_value("output_console", "[ERROR] OpenAI returned an empty response.")
        return

    print(f"[DEBUG] Raw task plan received:\n{raw_plan}")

    subtasks = clean_json_response(raw_plan)
    if not subtasks:
        dpg.set_value("output_console", "[ERROR] Failed to parse task plan. Check LLM response format.")
        return

    execution_results = []
    for idx, subtask in enumerate(subtasks, start=1):
        com_object = subtask.get("com_object")
        method = subtask.get("method")
        arguments = subtask.get("arguments", [])

        print(f"[LOG] Executing step {idx}: {method} on {com_object} with args {arguments}")
        result = execute_com_command(com_object, method, arguments)

        execution_results.append({
            "step": idx,
            "com_object": com_object,
            "method": method,
            "arguments": arguments,
            "result": result
        })

        if "error" in result.lower():
            error_detail = f"[ERROR] Step {idx} ({method}) failed:\n{result}"
            print(error_detail)
            dpg.set_value("output_console", error_detail)
            return  

    success_detail = json.dumps(execution_results, indent=2)
    print("[SUCCESS] Task fully executed:\n", success_detail)
    dpg.set_value("output_console", f"All steps executed successfully:\n{success_detail}")

# ---------- UI Callbacks ----------
def add_or_update_agent():
    name = dpg.get_value("agent_name").strip()
    tools_json = dpg.get_value("agent_tools").strip()
    prompt = dpg.get_value("agent_prompt").strip()
    try:
        tools = json.loads(tools_json)
        existing_agent = next((a for a in agents if a["name"] == name), None)
        if existing_agent:
            existing_agent["tools"] = tools
            existing_agent["system_prompt"] = prompt
        else:
            agents.append({"name": name, "tools": tools, "system_prompt": prompt})
        save_agents(agents)
        update_agent_ui()
        dpg.set_value("output_console", f"Agent '{name}' added/updated successfully.")
    except json.JSONDecodeError:
        dpg.set_value("output_console", "Invalid JSON for tools.")

def delete_agent():
    global agents
    name = dpg.get_value("agent_select")
    agents = [a for a in agents if a["name"] != name]
    save_agents(agents)
    update_agent_ui()
    dpg.set_value("output_console", f"Agent '{name}' deleted.")

def load_selected_agent():
    name = dpg.get_value("agent_select")
    agent = next((a for a in agents if a["name"] == name), None)
    if agent:
        dpg.set_value("agent_name", agent["name"])
        dpg.set_value("agent_tools", json.dumps(agent["tools"], indent=4))
        dpg.set_value("agent_prompt", agent.get("system_prompt", ""))

def update_agent_ui():
    dpg.configure_item("agent_select", items=[a["name"] for a in agents])

# ---------- UI Setup ----------
dpg.create_context()

with dpg.window(label="Agent Management App", width=700, height=700):
    dpg.add_text("Task Description:")
    dpg.add_input_text(tag="task_input", multiline=True, height=100)
    dpg.add_combo(tag="agent_select", items=[a["name"] for a in agents], callback=load_selected_agent, label="Select Agent")
    dpg.add_button(label="Execute Task", callback=execute_task)

    dpg.add_separator()
    dpg.add_text("Output Console:")
    dpg.add_input_text(tag="output_console", multiline=True, readonly=True, height=150)

    dpg.add_separator()
    dpg.add_text("Agent Management:")
    dpg.add_input_text(tag="agent_name", label="Agent Name")
    dpg.add_input_text(tag="agent_tools", label="Agent Tools (JSON format)", multiline=True, height=100)
    dpg.add_input_text(tag="agent_prompt", label="Agent System Prompt", multiline=True, height=60)
    dpg.add_button(label="Add/Update Agent", callback=add_or_update_agent)
    dpg.add_button(label="Delete Agent", callback=delete_agent)

dpg.create_viewport(title='Agent Management App', width=700, height=700)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
