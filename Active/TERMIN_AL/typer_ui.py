from nicegui import ui
import json
import os
from typing import Dict, Any

REGISTRY_FILE = os.path.join(os.path.dirname(__file__), "typer_registry.json")

def load_registry() -> Dict[str, Any]:
    if not os.path.exists(REGISTRY_FILE):
        return {}
    with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_registry(registry: Dict[str, Any]):
    with open(REGISTRY_FILE, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)

def make_command_func(code: str, args: dict):
    arg_str = ", ".join(f"{k}: {v}" for k, v in args.items())
    func_code = f"def _dynamic_func({arg_str}):\n"
    for line in code.split("\n"):
        func_code += f"    {line}\n"
    local_vars = {}
    exec(func_code, globals(), local_vars)
    return local_vars["_dynamic_func"]

# --- UI Logic ---

registry = load_registry()

command_table = None
add_dialog = None
edit_dialog = None

selected_command = {'name': '', 'code': '', 'args': '', 'description': ''}

# --- UI Callbacks ---
def refresh_table():
    registry.clear()
    registry.update(load_registry())
    rows = [
        [name, entry.get('description', ''), ', '.join(f'{k}:{v}' for k, v in entry.get('args', {}).items())]
        for name, entry in registry.items()
    ]
    command_table.rows = rows
    command_table.update()

def open_add_dialog():
    selected_command.update({'name': '', 'code': '', 'args': '', 'description': ''})
    add_dialog.open()

def open_edit_dialog(name):
    entry = registry[name]
    selected_command.update({
        'name': name,
        'code': entry['code'],
        'args': ','.join(f'{k}:{v}' for k,v in entry.get('args', {}).items()),
        'description': entry.get('description', '')
    })
    edit_dialog.open()

def add_command():
    name = selected_command['name'].strip()
    code = selected_command['code']
    args = selected_command['args']
    description = selected_command['description']
    if not name or not code:
        ui.notify('Name and code are required!', color='negative')
        return
    if name in registry:
        ui.notify(f"Command '{name}' already exists.", color='negative')
        return
    arg_dict = {}
    if args:
        for arg in args.split(','):
            if ':' in arg:
                k, v = arg.split(':', 1)
                arg_dict[k.strip()] = v.strip()
    registry[name] = {'code': code, 'args': arg_dict, 'description': description}
    save_registry(registry)
    refresh_table()
    add_dialog.close()
    ui.notify(f"Added command '{name}'.", color='positive')

def edit_command():
    name = selected_command['name'].strip()
    code = selected_command['code']
    args = selected_command['args']
    description = selected_command['description']
    if name not in registry:
        ui.notify(f"Command '{name}' does not exist.", color='negative')
        return
    arg_dict = {}
    if args:
        for arg in args.split(','):
            if ':' in arg:
                k, v = arg.split(':', 1)
                arg_dict[k.strip()] = v.strip()
    registry[name] = {'code': code, 'args': arg_dict, 'description': description}
    save_registry(registry)
    refresh_table()
    edit_dialog.close()
    ui.notify(f"Edited command '{name}'.", color='positive')

def delete_command(name):
    if name not in registry:
        ui.notify(f"Command '{name}' does not exist.", color='negative')
        return
    del registry[name]
    save_registry(registry)
    refresh_table()
    ui.notify(f"Deleted command '{name}'.", color='positive')

def run_command(name, arg_values):
    entry = registry[name]
    arg_types = entry.get('args', {})
    func = make_command_func(entry['code'], arg_types)
    args_list = [v.strip() for v in arg_values.split(',')] if arg_values else []
    if len(args_list) != len(arg_types):
        ui.notify(f"Expected {len(arg_types)} arguments: {', '.join(arg_types.keys())}", color='negative')
        return
    try:
        result = func(*args_list)
        ui.notify(f"Result: {result}", color='primary')
    except Exception as e:
        ui.notify(f"Error: {e}", color='negative')

# --- UI Layout ---
ui.label("Typer Command Manager").classes("text-2xl font-bold mb-4")
ui.button("Add Command", on_click=open_add_dialog).classes("mb-2")

# --- AGENT PROMPT UI ---
import os
import openai

def get_openai_client():
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        return openai.OpenAI(api_key=api_key)
    return None

agent_output = ui.html("<b>Agent output will appear here.</b>").classes("w-full mb-4 p-2 bg-gray-900 text-green-400 rounded")

async def agent_handle_prompt(e):
    prompt = e.value.strip()
    if not prompt:
        agent_output.content = "<b>No prompt provided.</b>"
        return
    registry = load_registry()
    if not registry:
        agent_output.content = "<b>No commands registered for the agent to use.</b>"
        return
    # Build command list for LLM
    command_list = "\n".join([
        f"{name}: {entry.get('description','')} (args: {', '.join(f'{k}:{v}' for k,v in entry.get('args',{}).items())})"
        for name, entry in registry.items()
    ])
    system_prompt = (
        "You are an automation agent. Based on the user's request and the available commands, "
        "choose the best command and provide the name and arguments as a comma-separated string. "
        "Respond ONLY with: command_name,arg1,arg2,... (no extra text).\n"
        f"Available commands:\n{command_list}"
    )
    client = get_openai_client()
    if not client:
        agent_output.content = "<b>OpenAI API key not set. Set OPENAI_API_KEY in your environment.</b>"
        return
    agent_output.content = f"<b>Thinking...</b>"
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ]
        )
        result = response.choices[0].message.content.strip()
        agent_output.content = f"<b>Agent chose:</b> {result}"
        # Parse result
        parts = [p.strip() for p in result.split(",") if p.strip()]
        if not parts:
            agent_output.content += "<br><b>Could not parse agent output.</b>"
            return
        command_name = parts[0]
        args = ",".join(parts[1:]) if len(parts) > 1 else ""
        if command_name not in registry:
            agent_output.content += f"<br><b>Command '{command_name}' not found.</b>"
            return
        # Run the command
        entry = registry[command_name]
        arg_types = entry.get('args', {})
        func = make_command_func(entry['code'], arg_types)
        args_list = [v.strip() for v in args.split(",")] if args else []
        if len(args_list) != len(arg_types):
            agent_output.content += f"<br><b>Argument count mismatch. Expected {len(arg_types)}: {', '.join(arg_types.keys())}</b>"
            return
        try:
            result_val = func(*args_list)
            agent_output.content += f"<br><b>Result:</b> {result_val}"
        except Exception as ex:
            agent_output.content += f"<br><b>Execution error:</b> {ex}"
    except Exception as e:
        agent_output.content = f"<b>Agent error:</b> {e}"

ui.label("Typer Command Manager").classes("text-2xl font-bold mb-4")
ui.input("Ask the Agent to automate something...", on_return=agent_handle_prompt).classes("w-full mb-2")
agent_output

# Container for the table and per-row action buttons
table_container = ui.column().classes("w-full mb-4")

# Dialog for running a command with arguments
with ui.dialog() as run_dialog:
    with ui.card():
        run_arg_values = {'values': ''}
        run_command_name = {'name': ''}
        run_args_label = ui.label("")
        run_args_input = ui.input("Arguments (comma-separated)", value=lambda: run_arg_values['values'], on_change=lambda e: run_arg_values.update({'values': e.value}))
        def do_run():
            run_command(run_command_name['name'], run_arg_values['values'])
            run_dialog.close()
        ui.button("Run", on_click=do_run).classes("mt-2")
        ui.button("Cancel", on_click=run_dialog.close)

def refresh_table():
    registry.clear()
    registry.update(load_registry())
    table_container.clear()
    if not registry:
        table_container.clear()
        table_container.append(ui.label("No commands registered.").classes("text-gray-500"))
        return
    # Table header
    header_row = ui.row().classes("font-bold w-full")
    header_row.append(ui.label("Name").classes("w-1/5"))
    header_row.append(ui.label("Description").classes("w-2/5"))
    header_row.append(ui.label("Args").classes("w-1/5"))
    header_row.append(ui.label("Actions").classes("w-1/5"))
    table_container.append(header_row)
    # Table rows
    for name, entry in registry.items():
        row = ui.row().classes("items-center w-full border-b border-gray-800 py-1")
        row.append(ui.label(name).classes("w-1/5"))
        row.append(ui.label(entry.get('description', '')).classes("w-2/5"))
        row.append(ui.label(', '.join(f'{k}:{v}' for k, v in entry.get('args', {}).items())).classes("w-1/5"))
        # Action buttons
        btns = ui.row().classes("gap-2 w-1/5")
        btns.append(ui.button("Edit", on_click=lambda n=name: open_edit_dialog(n), color='primary', icon='edit', size='sm'))
        btns.append(ui.button("Delete", on_click=lambda n=name: delete_command(n), color='negative', icon='delete', size='sm'))
        def open_run_dialog(n=name, entry=entry):
            run_command_name['name'] = n
            arg_keys = list(entry.get('args', {}).keys())
            if arg_keys:
                run_args_label.text = f"Arguments: {', '.join(arg_keys)}"
            else:
                run_args_label.text = "No arguments required."
            run_arg_values['values'] = ''
            run_dialog.open()
        btns.append(ui.button("Run", on_click=open_run_dialog, color='green', icon='play_arrow', size='sm'))
        row.append(btns)
        table_container.append(row)

refresh_table()

with ui.dialog() as add_dialog:
    with ui.card():
        ui.label("Add Command").classes("text-lg font-bold mb-2")
        ui.input("Name", value=lambda: selected_command['name'], on_change=lambda e: selected_command.update({'name': e.value}))
        ui.textarea("Code", value=lambda: selected_command['code'], on_change=lambda e: selected_command.update({'code': e.value}))
        ui.input("Args (name:type,comma-separated)", value=lambda: selected_command['args'], on_change=lambda e: selected_command.update({'args': e.value}))
        ui.input("Description", value=lambda: selected_command['description'], on_change=lambda e: selected_command.update({'description': e.value}))
        ui.button("Add", on_click=add_command).classes("mt-2")
        ui.button("Cancel", on_click=add_dialog.close)

with ui.dialog() as edit_dialog:
    with ui.card():
        ui.label("Edit Command").classes("text-lg font-bold mb-2")
        ui.input("Name", value=lambda: selected_command['name'], on_change=lambda e: selected_command.update({'name': e.value}), disabled=True)
        ui.textarea("Code", value=lambda: selected_command['code'], on_change=lambda e: selected_command.update({'code': e.value}))
        ui.input("Args (name:type,comma-separated)", value=lambda: selected_command['args'], on_change=lambda e: selected_command.update({'args': e.value}))
        ui.input("Description", value=lambda: selected_command['description'], on_change=lambda e: selected_command.update({'description': e.value}))
        ui.button("Save", on_click=edit_command).classes("mt-2")
        ui.button("Cancel", on_click=edit_dialog.close)

ui.run(title="Typer Command Manager", port=8091, reload=False)
