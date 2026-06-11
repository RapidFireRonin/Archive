# agent_creator_flet.py
import flet as ft
import json
from pathlib import Path
import sys
from typing import Dict, List, Optional

# --- Configuration ---
MCP_CONFIG_FILENAME = "mcp_config.json"  # Reads available servers from here
AGENTS_CONFIG_FILENAME = "agents_config.json" # Saves defined agents here
# --- ---

MCP_CONFIG_FILE = Path(MCP_CONFIG_FILENAME)
AGENTS_CONFIG_FILE = Path(AGENTS_CONFIG_FILENAME)

# --- Global State (Module Level) ---
agents_data: Dict[str, Dict] = {}
available_servers: List[str] = []
current_selection_name: Optional[str] = None
server_checkbox_refs: Dict[str, ft.Checkbox] = {}
# --- ---

# --- Helper Functions (Defined outside main for clarity, pass page if needed) ---
def show_snackbar(page: ft.Page, message: str, color=ft.colors.GREEN):
    if page: # Ensure page context exists
        page.show_snack_bar(ft.SnackBar(ft.Text(message), bgcolor=color))
    else:
        print(f"SNACKBAR (no page context): {message}") # Fallback print

def load_available_servers(page: Optional[ft.Page] = None):
    global available_servers, server_checkbox_refs
    print("--- Loading available servers...") # DEBUG
    available_servers = []
    # Clear previous checkboxes (needs reference to the column) - This part MUST be done inside main or passed the control
    # server_checkboxes_column.controls.clear() # Cannot do this here
    server_checkbox_refs = {} # Reset the global dictionary

    if not MCP_CONFIG_FILE.exists():
        print(f"!!! ERROR: {MCP_CONFIG_FILENAME} not found.", file=sys.stderr) # DEBUG
        if page: show_snackbar(page, f"{MCP_CONFIG_FILENAME} not found. Cannot list tools.", ft.colors.RED)
        return False # Indicate failure

    try:
        with open(MCP_CONFIG_FILE, "r", encoding="utf-8") as f:
            print(f"--- Reading {MCP_CONFIG_FILENAME}...") # DEBUG
            mcp_config = json.load(f)
        servers = mcp_config.get("mcpServers", {})
        if not servers:
             print(f"--- WARNING: No servers defined in {MCP_CONFIG_FILENAME}.") # DEBUG
             if page: show_snackbar(page, f"No servers defined in {MCP_CONFIG_FILENAME}.", ft.colors.YELLOW)
             # Continue, list will be empty
        else:
             available_servers = sorted(list(servers.keys()))
             print(f"--- Found servers: {available_servers}") # DEBUG

        # NOTE: Populating checkboxes needs the UI control, done in main
        print("--- Finished loading available servers.") # DEBUG
        return True # Indicate success

    except json.JSONDecodeError as e:
        print(f"!!! ERROR parsing {MCP_CONFIG_FILENAME}: {e}", file=sys.stderr) # DEBUG
        if page: show_snackbar(page, f"Error parsing {MCP_CONFIG_FILENAME}: Check JSON format.", ft.colors.RED)
        return False # Indicate failure
    except Exception as e:
        print(f"!!! UNEXPECTED ERROR loading servers from {MCP_CONFIG_FILENAME}: {e}", file=sys.stderr) # DEBUG
        if page: show_snackbar(page, f"Error loading servers from {MCP_CONFIG_FILENAME}: {e}", ft.colors.RED)
        return False # Indicate failure


def load_agents_config(page: Optional[ft.Page] = None):
    """Loads agent definitions from agents_config.json"""
    global agents_data
    print("--- Loading agents configuration...") # DEBUG
    agents_data = {}
    if AGENTS_CONFIG_FILE.exists():
        try:
            with open(AGENTS_CONFIG_FILE, "r", encoding="utf-8") as f:
                print(f"--- Reading {AGENTS_CONFIG_FILENAME}...") # DEBUG
                agents_data = json.load(f)
                print(f"--- Loaded {len(agents_data)} agents.") # DEBUG
        except json.JSONDecodeError as e:
            print(f"!!! ERROR parsing {AGENTS_CONFIG_FILENAME}: {e}", file=sys.stderr) # DEBUG
            if page: show_snackbar(page, f"Error parsing {AGENTS_CONFIG_FILENAME}. Check JSON format.", ft.colors.RED)
            agents_data = {} # Start fresh on error
            return False # Indicate failure
        except Exception as e:
            print(f"!!! UNEXPECTED ERROR loading agents from {AGENTS_CONFIG_FILENAME}: {e}", file=sys.stderr) # DEBUG
            if page: show_snackbar(page, f"Error loading {AGENTS_CONFIG_FILENAME}: {e}", ft.colors.RED)
            agents_data = {} # Start fresh on error
            return False # Indicate failure
    else:
         print(f"--- {AGENTS_CONFIG_FILENAME} not found, starting fresh.") # DEBUG
         agents_data = {} # File doesn't exist is not an error state
    print("--- Finished loading agents configuration.") # DEBUG
    return True # Indicate success

def save_agents_config(page: Optional[ft.Page] = None) -> bool:
    """Saves the current agents_data to agents_config.json"""
    print("--- Saving agents configuration...") # DEBUG
    try:
        with open(AGENTS_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(agents_data, f, indent=2) # Reads global agents_data
        print(f"--- Configuration saved to {AGENTS_CONFIG_FILE}") # DEBUG
        # Status bar update needs page context, done in main
        return True
    except Exception as e:
        print(f"!!! ERROR writing {AGENTS_CONFIG_FILENAME}: {e}", file=sys.stderr) # DEBUG
        if page: show_snackbar(page, f"Error writing {AGENTS_CONFIG_FILENAME}: {e}", ft.colors.RED)
        # Status bar update needs page context
        return False

# --- Main Flet Application Function ---
def main(page: ft.Page):
    print("--- Flet main function started.") # DEBUG
    page.title = "Agent Creator & Manager (Flet)"
    page.vertical_alignment = ft.MainAxisAlignment.START
    page.horizontal_alignment = ft.CrossAxisAlignment.START
    page.window_width = 950
    page.window_height = 750

    # --- UI Control References (Defined inside main) ---
    agent_list_view = ft.ListView(expand=1, spacing=5, auto_scroll=True)
    name_input = ft.TextField(label="Agent Name", hint_text="Unique name for this agent", width=400)
    prompt_input = ft.TextField(
        label="System Prompt",
        hint_text="Detailed behavior, personality, goals...",
        multiline=True,
        min_lines=8,
        max_lines=15,
        expand=True,
    )
    server_checkboxes_column = ft.Column(
        controls=[], # Checkboxes will be added dynamically
        scroll=ft.ScrollMode.ADAPTIVE,
        expand=True,
        spacing=5
    )
    status_bar = ft.Text("", size=12, color=ft.colors.with_opacity(0.7, ft.colors.BLACK))
    print("--- UI Controls defined.") # DEBUG

    # --- Helper Functions needing UI context (Defined inside main) ---
    def populate_server_checkboxes():
        """Populates the checkbox list based on loaded available_servers"""
        print("--- Populating server checkboxes...") # DEBUG
        server_checkboxes_column.controls.clear() # Clear previous
        global server_checkbox_refs # Need to modify the global ref dict
        server_checkbox_refs = {} # Reset refs for this run
        for server_name in available_servers: # Reads global available_servers
            checkbox = ft.Checkbox(label=server_name, value=False)
            server_checkbox_refs[server_name] = checkbox # Store reference
            server_checkboxes_column.controls.append(checkbox)
        print(f"--- Added {len(server_checkboxes_column.controls)} checkboxes.") # DEBUG
        server_checkboxes_column.update()

    def populate_agent_list():
        """Updates the agent list view on the left"""
        print("--- Populating agent list...") # DEBUG
        agent_list_view.controls.clear()
        sorted_names = sorted(agents_data.keys()) # Reads global agents_data
        for name in sorted_names:
            tile = ft.ListTile(
                title=ft.Text(name),
                on_click=select_agent,
                data=name,
                height=40,
                bgcolor=ft.colors.with_opacity(0.1, ft.colors.BLUE) if name == current_selection_name else None
            )
            agent_list_view.controls.append(tile)
        print(f"--- Added {len(agent_list_view.controls)} agents to list view.") # DEBUG
        agent_list_view.update()

    def clear_editor_fields():
        """Clears the right-hand editor panel"""
        global current_selection_name # Modifies global
        print("--- Clearing editor fields...") # DEBUG
        current_selection_name = None
        name_input.value = ""
        prompt_input.value = ""
        for server_name, checkbox in server_checkbox_refs.items(): # Reads global refs
             checkbox.value = False
        name_input.update()
        prompt_input.update()
        server_checkboxes_column.update()
        populate_agent_list() # Update list view highlight

    # --- Event Handlers (Defined inside main) ---
    def select_agent(e: ft.ControlEvent):
        """Handles clicking an agent name in the list"""
        global current_selection_name # Modifies global
        selected_name = e.control.data
        print(f"--- Agent selected: {selected_name}") # DEBUG
        if selected_name == current_selection_name:
            print("--- (Already selected)") # DEBUG
            return

        current_selection_name = selected_name
        status_bar.value = f"Editing agent: {current_selection_name}"

        if current_selection_name in agents_data: # Reads global agents_data
            config = agents_data[current_selection_name]
            name_input.value = current_selection_name
            prompt_input.value = config.get("system_prompt", "")
            enabled_servers = set(config.get("enabled_servers", []))
            for server_name, checkbox in server_checkbox_refs.items(): # Reads global refs
                checkbox.value = server_name in enabled_servers
        else:
             print(f"!!! WARNING: Selected agent '{selected_name}' not found in agents_data.") # DEBUG
             clear_editor_fields()
             status_bar.value = f"Error: Agent '{selected_name}' not found."

        name_input.update()
        prompt_input.update()
        server_checkboxes_column.update()
        status_bar.update()
        populate_agent_list()

    def save_agent_button_click(e):
        """Handles the Save/Add Agent button click"""
        global agents_data, current_selection_name # Modifies globals
        name = name_input.value.strip()
        prompt = prompt_input.value.strip()
        print(f"--- Save button clicked. Agent name: '{name}'") # DEBUG

        if not name:
            show_snackbar(page, "Agent Name cannot be empty.", ft.colors.RED)
            return

        if name in agents_data and name != current_selection_name:
             print(f"--- Warning: Overwriting existing agent '{name}'")

        selected_servers = [ # Reads global refs
             server_name for server_name, checkbox in server_checkbox_refs.items() if checkbox.value
        ]
        print(f"--- Selected servers: {selected_servers}") # DEBUG

        agent_config = {
            "system_prompt": prompt,
            "enabled_servers": selected_servers
        }

        if current_selection_name and current_selection_name != name and current_selection_name in agents_data:
             print(f"--- Renaming: Deleting old entry '{current_selection_name}'") # DEBUG
             del agents_data[current_selection_name]

        agents_data[name] = agent_config
        new_selection_name = name

        if save_agents_config(page): # Call helper, passing page
            current_selection_name = new_selection_name
            status_bar.value = f"Agent '{name}' saved." # Update status locally
            status_bar.update()
            populate_agent_list()
            show_snackbar(page, f"Agent '{name}' saved successfully.")
        else:
             status_bar.value = "Error saving config!" # Update status locally
             status_bar.update()
             show_snackbar(page, f"Failed to save configuration.", ft.colors.RED)
             # Consider reloading config to revert memory state if save fails
             load_agents_config(page)
             current_selection_name = None # Reset selection
             clear_editor_fields()
             populate_agent_list()

    def delete_agent_button_click(e):
        """Handles the Delete Agent button click"""
        global agents_data, current_selection_name # Modifies globals
        if not current_selection_name:
            show_snackbar(page, "No agent selected to delete.", ft.colors.YELLOW)
            return

        name_to_delete = current_selection_name
        print(f"--- Delete button clicked for: {name_to_delete}") # DEBUG

        # Simple confirmation (can be improved with ft.AlertDialog later if needed)
        # For now, just proceed
        if name_to_delete in agents_data:
            print(f"--- Deleting '{name_to_delete}' from memory.") # DEBUG
            del agents_data[name_to_delete]
            if save_agents_config(page): # Call helper, passing page
                status_bar.value = f"Agent '{name_to_delete}' deleted."
                status_bar.update()
                show_snackbar(page, f"Agent '{name_to_delete}' deleted.")
                clear_editor_fields() # Includes populate_agent_list
            else:
                 status_bar.value = f"Error saving after deleting {name_to_delete}!"
                 status_bar.update()
                 show_snackbar(page, f"Agent '{name_to_delete}' removed from memory, but failed to save config file.", ft.colors.RED)
                 # Revert memory state since save failed
                 load_agents_config(page)
                 populate_agent_list() # Refresh list to show it's back
        else:
             print(f"!!! ERROR: Could not find '{name_to_delete}' to delete.") # DEBUG
             show_snackbar(page, f"Error: Could not find '{name_to_delete}' to delete.", ft.colors.RED)
             clear_editor_fields() # Clear editor as state is inconsistent
             populate_agent_list()


    def new_agent_button_click(e):
        print("--- New Agent button clicked.") # DEBUG
        clear_editor_fields()
        status_bar.value = "Creating new agent..."
        status_bar.update()
        name_input.focus()

    # --- Initial Load Sequence (Inside main) ---
    print("--- Starting initial load sequence...") # DEBUG
    if not load_available_servers(page): # Load data first
        print("!!! CRITICAL: Failed to load available servers. UI might be incomplete.", file=sys.stderr)
        # Decide if you want to proceed or exit. Proceeding might show partial UI.
    if not load_agents_config(page):
        print("!!! CRITICAL: Failed to load agents config. Starting fresh, but file might be corrupt.", file=sys.stderr)
        # Continue with empty agents_data

    # Now populate UI elements based on loaded data
    populate_server_checkboxes()
    populate_agent_list()
    print("--- Initial data loaded and UI populated.") # DEBUG

    # --- Layout Definition (Inside main) ---
    print("--- Adding layout to page...") # DEBUG
    page.add(
        ft.Row(
            [
                # Left Column
                ft.Column(
                    [
                        ft.Text("Defined Agents", weight=ft.FontWeight.BOLD),
                        ft.Container(content=agent_list_view, expand=True, border=ft.border.all(1, ft.colors.with_opacity(0.3, ft.colors.BLACK)), border_radius=5, padding=5),
                        ft.Row([
                            ft.ElevatedButton("New Agent", on_click=new_agent_button_click, icon=ft.icons.ADD),
                            ft.ElevatedButton("Delete Selected", on_click=delete_agent_button_click, icon=ft.icons.DELETE, color=ft.colors.WHITE, bgcolor=ft.colors.RED_700),
                        ], alignment=ft.MainAxisAlignment.SPACE_AROUND)
                    ], width=250, expand=False, spacing=10
                ),
                # Right Column
                ft.Column(
                    [
                        ft.Text("Agent Configuration", weight=ft.FontWeight.BOLD),
                        name_input,
                        prompt_input,
                        ft.Text("Enabled Tools (Select MCP Servers):", weight=ft.FontWeight.BOLD),
                        ft.Container(content=server_checkboxes_column, expand=True, border=ft.border.all(1, ft.colors.with_opacity(0.3, ft.colors.BLACK)), border_radius=5, padding=10),
                        ft.ElevatedButton("Save / Add Agent", on_click=save_agent_button_click, icon=ft.icons.SAVE, width=400, height=40),
                        status_bar
                    ], expand=True, spacing=10
                )
            ], expand=True, vertical_alignment=ft.CrossAxisAlignment.START
        )
    )
    print("--- Layout added to page.") # DEBUG
    print("--- Calling page.update() for initial draw...") # DEBUG
    page.update()
    print("--- Flet main function finished.") # DEBUG

# --- Run the Flet App ---
if __name__ == "__main__":
    print("--- Script starting...") # DEBUG
    ft.app(target=main)
    print("--- Script finished.") # DEBUG