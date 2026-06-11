import dearpygui.dearpygui as dpg
from litellm import completion
from typing import List, Dict
import os
import traceback
import json
import inspect
import subprocess
import tempfile

# ---------- API Key Setup ----------
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("[ERROR] Missing OpenAI API key. Set it as an environment variable OPENAI_API_KEY.")
print("[DEBUG] API key loaded successfully.")

# ---------- Persistent Agent Storage ----------
AGENTS_FILE = "agents.json"

def load_agents() -> List[Dict[str, str]]:
    """Load agents from persistent storage."""
    if os.path.exists(AGENTS_FILE):
        try:
            with open(AGENTS_FILE, "r") as f:
                return json.load(f) or []
        except json.JSONDecodeError:
            print("[ERROR] Failed to parse agents file. Returning empty list.")
            return []
    return []

def save_agents(agents: List[Dict[str, str]]) -> None:
    """Save agents to persistent storage."""
    with open(AGENTS_FILE, "w") as f:
        json.dump(agents, f, indent=2)
    print("[DEBUG] Agents saved successfully.")

shared_data = {
    "exec_globals": {},
    "agents": load_agents()
}

# ---------- Chat Conversation Memory ----------
# This history will be sent along with each LLM call to preserve context.
chat_history = [
    {"role": "system", "content": "You are a helpful assistant that generates executable Python code. Make sure to output complete, runnable Python code that can be executed using a temporary python file using subprocess. DO NOT OUTPUT ANY OTHER LANGUAGE JUST THE CODE. for file paths always use raw string literals.  Also, don't worry about pip installs those have already been done."}
]

# ---------- Agent Management ----------
def update_agent_ui():
    """Update the UI with the latest agent list."""
    agent_names = [agent["name"] for agent in shared_data["agents"]]
    if dpg.does_item_exist("active_agent"):
        dpg.configure_item("active_agent", items=["None"] + agent_names)
    if dpg.does_item_exist("agent_list"):
        dpg.configure_item("agent_list", items=agent_names)

def add_or_update_agent():
    """Add or update an agent."""
    name = dpg.get_value("agent_name").strip()
    prompt = dpg.get_value("agent_prompt").strip()
    
    if not name or not prompt:
        dpg.set_value("agent_status", "Agent name and prompt cannot be empty.")
        return

    agents = shared_data["agents"]
    updated = False
    for agent in agents:
        if agent["name"] == name:
            agent["prompt"] = prompt
            updated = True
            break
    if not updated:
        agents.append({"name": name, "prompt": prompt})
    save_agents(agents)
    update_agent_ui()
    dpg.set_value("agent_status", f"Agent '{name}' added/updated.")

def delete_agent():
    """Delete an agent."""
    selected = dpg.get_value("agent_list")
    if not selected:
        dpg.set_value("agent_status", "No agent selected.")
        return
    shared_data["agents"] = [agent for agent in shared_data["agents"] if agent["name"] != selected[0]]
    save_agents(shared_data["agents"])
    update_agent_ui()
    dpg.set_value("agent_status", f"Agent '{selected[0]}' deleted.")

# ---------- Code Generation & Execution using litellm ----------
def generate_python_code(task_description: str) -> str:
    """
    Generate Python code using the LLM based on the task description.
    The LLM is instructed to output complete, runnable Python code as plain text.
    """
    # Append the user's task to the conversation history.
    chat_history.append({"role": "user", "content": task_description})
    
    print(f"[DEBUG] Generating Python code for task: {task_description}")
    try:
        response = completion(
            model="o3-mini",
            messages=chat_history
        )
        raw_code = response["choices"][0]["message"]["content"]
        print(f"[DEBUG] Raw LLM response:\n{raw_code}")
        # Append assistant's reply to chat memory.
        chat_history.append({"role": "assistant", "content": raw_code})
        return raw_code
    except Exception as e:
        print(f"[ERROR] Exception in generate_python_code: {e}")
        raise RuntimeError(f"Error generating code: {e}")

def execute_python_code_subprocess(raw_code: str):
    """
    Execute the generated Python code in a separate process.
    Writes the code to a temporary file, then runs it using subprocess.
    Captures stdout, stderr, and the return code.
    """
    print("[DEBUG] Executing generated Python code in a separate process.")
    # Write raw_code to a temporary file.
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as tmp_file:
        tmp_file.write(raw_code)
        temp_filename = tmp_file.name
    print(f"[DEBUG] Temporary script file created: {temp_filename}")
    
    try:
        result = subprocess.run(
            ["python", temp_filename],
            capture_output=True,
            text=True,
            check=False
        )
        stdout = result.stdout
        stderr = result.stderr
        returncode = result.returncode
        print(f"[DEBUG] Subprocess return code: {returncode}")
        print(f"[DEBUG] Captured stdout:\n{stdout}")
        print(f"[DEBUG] Captured stderr:\n{stderr}")
        return temp_filename, returncode, stdout, stderr
    finally:
        # Optionally remove the temporary file if you no longer need it.
        # os.remove(temp_filename)
        pass

def validate_result_from_subprocess(returncode: int, stdout: str, stderr: str) -> bool:
    """
    Check if the subprocess execution was successful.
    For this example, we consider a returncode of 0 as success.
    """
    return returncode == 0

# ---------- Code Execution & Validation Loop ----------
def on_generate_code():
    """
    Generate and execute Python code from the task input.
    If an error occurs, feedback is explicitly given back to the LLM for correction.
    """
    task_description = dpg.get_value("task_input")
    active_agent = dpg.get_value("active_agent")
    if active_agent and active_agent != "None":
        agent_obj = next((agent for agent in shared_data["agents"] if agent["name"] == active_agent), None)
        if agent_obj:
            task_description = f"Agent constraints: {agent_obj['prompt']}\nTask: {task_description}"

    max_attempts = 5
    error_feedback = ""

    for attempt in range(1, max_attempts + 1):
        try:
            if error_feedback:
                # Provide explicit instructions to correct the code based on errors
                user_message = (
                    f"The previously generated code failed with this error:\n{error_feedback}\n"
                    "Please fix this issue and provide a corrected version of the complete, runnable Python code."
                )
                chat_history.append({"role": "user", "content": user_message})
                print(f"[DEBUG] Providing error feedback to LLM on attempt {attempt}.")
            else:
                # Initial request without error context
                chat_history.append({"role": "user", "content": task_description})
                print(f"[DEBUG] Initial attempt {attempt} for code generation and execution.")

            # Generate the code
            raw_code = generate_python_code(chat_history[-1]['content'])
            
            # Execute the generated code
            temp_filename, returncode, stdout, stderr = execute_python_code_subprocess(raw_code)
            
            if returncode == 0:
                dpg.set_value(
                    "output_console",
                    f"Task completed successfully on attempt {attempt}!\nOutput:\n{stdout}"
                )
                print(f"[DEBUG] Code executed successfully on attempt {attempt}.")
                break
            else:
                # Capture stderr to feed back into LLM explicitly
                error_feedback = stderr.strip() or f"Unknown error with return code {returncode}."
                print(f"[ERROR] Attempt {attempt} execution error: {error_feedback}")
                dpg.set_value("output_console", f"Attempt {attempt} failed:\n{error_feedback}")

        except Exception as e:
            error_feedback = str(e)
            print(f"[EXCEPTION] Attempt {attempt} exception: {error_feedback}")
            dpg.set_value("output_console", f"Attempt {attempt} encountered exception:\n{error_feedback}")
    else:
        dpg.set_value(
            "output_console",
            "Maximum attempts reached. Task did not complete successfully."
        )
        print("[DEBUG] Maximum attempts reached without successful execution.")


# ---------- UI Setup ----------
dpg.create_context()

with dpg.window(label="AI-Powered Code Executor", width=900, height=700):
    dpg.add_text("Enter Task Description:")
    dpg.add_input_text(tag="task_input", multiline=True, height=100)
    dpg.add_combo(tag="active_agent", items=["None"], label="Select Active Agent (optional)")
    dpg.add_button(label="Generate Code & Validate", callback=on_generate_code)
    dpg.add_separator()
    dpg.add_text("Output Console:")
    dpg.add_input_text(tag="output_console", multiline=True, readonly=True, height=200)
    dpg.add_spacer(height=20)
    dpg.add_separator()
    dpg.add_text("Agent Management:")
    dpg.add_input_text(tag="agent_name", label="Agent Name")
    dpg.add_input_text(tag="agent_prompt", label="Agent Constraints/Prompt", multiline=True, height=60)
    with dpg.group(horizontal=True):
        dpg.add_button(label="Add/Update Agent", callback=add_or_update_agent)
        dpg.add_button(label="Delete Agent", callback=delete_agent)
    dpg.add_input_text(tag="agent_status", readonly=True, label="Status", width=400)
    dpg.add_combo(tag="agent_list", items=[], label="Existing Agents", width=400)

dpg.create_viewport(title='AI-Powered Code Executor', width=900, height=700)
dpg.setup_dearpygui()
update_agent_ui()  # Update agent UI after all elements are created
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
