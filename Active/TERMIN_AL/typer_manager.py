import typer
import json
import os
import sys
from typing import Optional

app = typer.Typer()

REGISTRY_FILE = os.path.join(os.path.dirname(__file__), "typer_registry.json")

def load_registry():
    if not os.path.exists(REGISTRY_FILE):
        return {}
    with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_registry(registry):
    with open(REGISTRY_FILE, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)

def make_command_func(code: str, args: dict):
    # Dynamically create a function from code and args
    # WARNING: This uses exec, which can be unsafe if code is untrusted
    # Args: {"name": "str", ...}
    arg_str = ", ".join(f"{k}: {v}" for k, v in args.items())
    func_code = f"def _dynamic_func({arg_str}):\n"
    for line in code.split("\n"):
        func_code += f"    {line}\n"
    local_vars = {}
    exec(func_code, globals(), local_vars)
    return local_vars["_dynamic_func"]

def register_all_commands():
    registry = load_registry()
    for name, entry in registry.items():
        code = entry["code"]
        args = entry.get("args", {})
        help_text = entry.get("description", "")
        func = make_command_func(code, args)
        app.command(name, help=help_text)(func)

@app.command()
def add(
    name: str = typer.Option(..., help="Command name"),
    code: str = typer.Option(..., help="Python code for the function body (no def line; use arguments as variables)"),
    args: str = typer.Option("", help="Comma-separated list of arg:type, e.g. 'name:str,count:int'"),
    description: Optional[str] = typer.Option("", help="Description/help for the command")
):
    """Add a new command to the registry."""
    registry = load_registry()
    if name in registry:
        typer.echo(f"Command '{name}' already exists. Use 'edit' to modify it.")
        raise typer.Exit(code=1)
    arg_dict = {}
    if args:
        for arg in args.split(","):
            if ":" in arg:
                k, v = arg.split(":", 1)
                arg_dict[k.strip()] = v.strip()
    registry[name] = {"code": code, "args": arg_dict, "description": description}
    save_registry(registry)
    typer.echo(f"Added command '{name}'.")

@app.command()
def edit(
    name: str = typer.Option(..., help="Command name to edit"),
    code: Optional[str] = typer.Option(None, help="New code for the function body"),
    args: Optional[str] = typer.Option(None, help="New comma-separated list of arg:type"),
    description: Optional[str] = typer.Option(None, help="New description/help")
):
    """Edit an existing command."""
    registry = load_registry()
    if name not in registry:
        typer.echo(f"Command '{name}' does not exist.")
        raise typer.Exit(code=1)
    if code is not None:
        registry[name]["code"] = code
    if args is not None:
        arg_dict = {}
        for arg in args.split(","):
            if ":" in arg:
                k, v = arg.split(":", 1)
                arg_dict[k.strip()] = v.strip()
        registry[name]["args"] = arg_dict
    if description is not None:
        registry[name]["description"] = description
    save_registry(registry)
    typer.echo(f"Edited command '{name}'.")

@app.command()
def delete(name: str = typer.Option(..., help="Command name to delete")):
    """Delete a command from the registry."""
    registry = load_registry()
    if name not in registry:
        typer.echo(f"Command '{name}' does not exist.")
        raise typer.Exit(code=1)
    del registry[name]
    save_registry(registry)
    typer.echo(f"Deleted command '{name}'.")

@app.command()
def list():
    """List all registered commands."""
    registry = load_registry()
    if not registry:
        typer.echo("No commands registered.")
        return
    for name, entry in registry.items():
        typer.echo(f"- {name}: {entry.get('description','')} (args: {', '.join(f'{k}:{v}' for k,v in entry.get('args',{}).items())})")

@app.command()
def run(command_name: str, args: str = typer.Option("", help="Comma-separated arg values, e.g. 'Garrett,3'")):
    """Run a registered command by name."""
    registry = load_registry()
    if command_name not in registry:
        typer.echo(f"Command '{command_name}' not found.")
        raise typer.Exit(code=1)
    entry = registry[command_name]
    arg_types = entry.get("args", {})
    arg_vals = []
    if args:
        arg_vals = [v.strip() for v in args.split(",")]
    if len(arg_vals) != len(arg_types):
        typer.echo(f"Expected {len(arg_types)} arguments: {', '.join(arg_types.keys())}")
        raise typer.Exit(code=1)
    func = make_command_func(entry["code"], arg_types)
    result = func(*arg_vals)
    if result is not None:
        typer.echo(result)

if __name__ == "__main__":
    register_all_commands()
    app()
