# agent_creator_gui.py
# (Updated to handle display_name, model, use mcp_servers key,
#  and fix add/overwrite logic)
import sys
import json
from pathlib import Path
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QListWidget, QTextEdit, QMessageBox,
    QSizePolicy, QListWidgetItem, QScrollArea
)
from PyQt6.QtCore import Qt, QSize

# --- Configuration ---
MCP_CONFIG_FILENAME = "mcp_config.json"  # Reads available servers from here
AGENTS_CONFIG_FILENAME = "agents_config.json" # Saves defined agents here
DEFAULT_MODEL = "gpt-4o-mini" # Default model if left blank
# --- ---

MCP_CONFIG_FILE = Path(MCP_CONFIG_FILENAME)
AGENTS_CONFIG_FILE = Path(AGENTS_CONFIG_FILENAME)

class AgentCreatorGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.agents_data = {}  # Holds the loaded agent definitions {key: config}
        self.available_servers = [] # List of server names from mcp_config.json
        self.init_ui()
        self.load_available_servers()
        self.load_agents() # Load existing agents after servers are known

    def init_ui(self):
        self.setWindowTitle("Agent Creator & Manager")
        self.setGeometry(150, 150, 900, 700) # Adjusted default size slightly

        # --- Left Panel: Agent List ---
        left_layout = QVBoxLayout()
        left_layout.addWidget(QLabel("Defined Agents:"))
        self.agent_list = QListWidget()
        # Connect selection change AFTER loading data initially if needed
        self.agent_list.currentItemChanged.connect(self.display_agent_details)
        self.agent_list.setFixedWidth(220) # Slightly wider list
        left_layout.addWidget(self.agent_list)

        # Button to clear fields for creating a new agent
        new_agent_button = QPushButton("Clear Form / New Agent")
        new_agent_button.clicked.connect(self.prepare_new_agent)
        left_layout.addWidget(new_agent_button)


        delete_button = QPushButton("Delete Selected Agent")
        delete_button.clicked.connect(self.delete_agent)
        left_layout.addWidget(delete_button)


        # --- Right Panel: Editor ---
        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("Agent Configuration:"))

        # --- Agent Internal Key (Used as Dictionary Key) ---
        key_layout = QHBoxLayout() # Renamed variable for clarity
        key_layout.addWidget(QLabel("Agent Key:")) # Changed label
        self.key_input = QLineEdit() # Renamed variable for clarity
        self.key_input.setPlaceholderText("Unique key (no spaces/special chars)")
        key_layout.addWidget(self.key_input)
        right_layout.addLayout(key_layout)

        # --- Agent Display Name ---
        display_name_layout = QHBoxLayout()
        display_name_layout.addWidget(QLabel("Display Name:")) # New Field
        self.display_name_input = QLineEdit()
        self.display_name_input.setPlaceholderText("User-friendly name (optional, uses key if blank)")
        display_name_layout.addWidget(self.display_name_input)
        right_layout.addLayout(display_name_layout)

        # --- Model Name ---
        model_layout = QHBoxLayout()
        model_layout.addWidget(QLabel("Model Name:")) # New Field
        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText(f"e.g., gpt-4o, gpt-4o-mini (default: {DEFAULT_MODEL})")
        model_layout.addWidget(self.model_input)
        right_layout.addLayout(model_layout)

        # --- System Prompt ---
        right_layout.addWidget(QLabel("System Prompt:"))
        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText("Enter detailed system prompt for behavior, goals, tool usage hints.")
        self.prompt_input.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_layout.addWidget(self.prompt_input)

        # --- Available Tools (MCP Servers) ---
        right_layout.addWidget(QLabel("Enabled MCP Servers (Select Tools):")) # Changed label slightly
        self.server_list_widget = QListWidget()
        self.server_list_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        # Make server list scrollable if it gets too long
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(self.server_list_widget)
        scroll_area.setFixedHeight(150) # Fixed height for tool selection area
        right_layout.addWidget(scroll_area)


        # --- Save Button ---
        save_button = QPushButton("Save / Add Agent")
        save_button.setStyleSheet("QPushButton { padding: 5px; }") # Add some padding
        save_button.setIconSize(QSize(16, 16)) # Example if you add icons later
        save_button.setToolTip("Saves the current configuration. Creates a new agent if the key is new, otherwise updates.")
        save_button.clicked.connect(self.save_agent)
        right_layout.addWidget(save_button, alignment=Qt.AlignmentFlag.AlignRight) # Align button right

        # --- Main Layout ---
        main_layout = QHBoxLayout()
        main_layout.addLayout(left_layout)
        main_layout.addLayout(right_layout)
        self.setLayout(main_layout)

    def load_available_servers(self):
        """Reads MCP server names from mcp_config.json"""
        self.available_servers = []
        self.server_list_widget.clear() # Clear previous items

        if not MCP_CONFIG_FILE.exists():
            QMessageBox.warning(self, "Config Missing", f"{MCP_CONFIG_FILENAME} not found.")
            return
        try:
            with open(MCP_CONFIG_FILE, "r", encoding="utf-8") as f:
                mcp_config = json.load(f)
            # Ensure mcpServers key exists and is a dictionary
            servers = mcp_config.get("mcpServers", {})
            if not isinstance(servers, dict):
                 QMessageBox.warning(self, "Config Error", f"'mcpServers' key in {MCP_CONFIG_FILENAME} is not a valid dictionary.")
                 return
            if not servers:
                 QMessageBox.information(self, "No Servers", f"No servers defined under 'mcpServers' in {MCP_CONFIG_FILENAME}.")
                 return

            self.available_servers = sorted(list(servers.keys()))
            # Populate the checklist widget
            for server_name in self.available_servers:
                item = QListWidgetItem(server_name)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                self.server_list_widget.addItem(item)
        except json.JSONDecodeError:
             QMessageBox.critical(self, "Load Error", f"Failed to parse JSON from {MCP_CONFIG_FILENAME}.")
        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Failed to load servers from {MCP_CONFIG_FILENAME}: {e}")

    def load_agents(self):
        """Loads agent definitions from agents_config.json"""
        # Block signals temporarily to prevent display_agent_details during clear/load
        self.agent_list.currentItemChanged.disconnect(self.display_agent_details)
        self.agent_list.clear()
        self.agents_data = {}

        if AGENTS_CONFIG_FILE.exists():
            try:
                with open(AGENTS_CONFIG_FILE, "r", encoding="utf-8") as f:
                    loaded_data = json.load(f)
                    # Ensure it's a dictionary
                    if isinstance(loaded_data, dict):
                        self.agents_data = loaded_data
                    else:
                         QMessageBox.warning(self, "Load Error", f"{AGENTS_CONFIG_FILENAME} does not contain a valid dictionary (object). Starting fresh.")
                         self.agents_data = {}
            except json.JSONDecodeError:
                QMessageBox.warning(self, "Load Error", f"Could not parse {AGENTS_CONFIG_FILENAME}. File might be corrupt or empty. Starting fresh.")
                self.agents_data = {}
            except Exception as e:
                QMessageBox.critical(self, "Load Error", f"Error loading {AGENTS_CONFIG_FILENAME}: {e}")
                self.agents_data = {} # Reset on error
        else:
             self.agents_data = {} # Start empty if file doesn't exist

        # Populate the list widget
        for name in sorted(self.agents_data.keys()):
            self.agent_list.addItem(name)

        # Reconnect the signal
        self.agent_list.currentItemChanged.connect(self.display_agent_details)

        # Clear fields if no agents are loaded or selected
        if self.agent_list.count() == 0:
             self.clear_editor_fields()
        else:
            # Optionally select the first item if desired, or leave selection empty
            # self.agent_list.setCurrentRow(0) # Selects the first item by default
             self.clear_editor_fields() # Start with a clear form until user selects

    def save_agents_config(self) -> bool:
        """Saves the current self.agents_data to agents_config.json"""
        try:
            # Ensure the directory exists (optional, good practice)
            AGENTS_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(AGENTS_CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.agents_data, f, indent=2) # Use indent for readability
            print(f"Agent configurations saved to {AGENTS_CONFIG_FILE}")
            return True
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Could not write to {AGENTS_CONFIG_FILENAME}:\n{e}")
            return False

    def display_agent_details(self, current_item, previous_item):
        """Loads the selected agent's details into the editor panel."""
        if not current_item:
            # self.clear_editor_fields() # Keep fields as they are, maybe user wants to copy?
            return # Don't clear if selection is lost temporarily

        agent_key = current_item.text() # This is the key
        if agent_key in self.agents_data:
            config = self.agents_data[agent_key]
            self.key_input.setText(agent_key)
            self.display_name_input.setText(config.get("display_name", "")) # Load display name
            self.model_input.setText(config.get("model", "")) # Load model name
            self.prompt_input.setPlainText(config.get("system_prompt", ""))

            # Update server checklist using "mcp_servers" key
            enabled_servers = set(config.get("mcp_servers", [])) # Use correct key
            for i in range(self.server_list_widget.count()):
                item = self.server_list_widget.item(i)
                server_name = item.text()
                item.setCheckState(Qt.CheckState.Checked if server_name in enabled_servers else Qt.CheckState.Unchecked)
        else:
            # This case might happen if agents_data gets out of sync
            QMessageBox.warning(self, "Sync Error", f"Selected agent key '{agent_key}' not found in loaded data. Try reloading.")
            self.clear_editor_fields()

    def prepare_new_agent(self):
        """Clears the selection and the editor fields to start defining a new agent."""
        self.agent_list.clearSelection()
        self.clear_editor_fields()
        self.key_input.setFocus() # Put cursor in the key field

    def clear_editor_fields(self):
        """Clears input fields and resets server checklist."""
        self.key_input.clear()
        self.display_name_input.clear()
        self.model_input.clear()
        self.prompt_input.clear()
        # Uncheck all servers
        for i in range(self.server_list_widget.count()):
            self.server_list_widget.item(i).setCheckState(Qt.CheckState.Unchecked)

    def get_selected_servers(self) -> list[str]:
        """Returns a list of names of the currently checked servers."""
        selected = []
        for i in range(self.server_list_widget.count()):
            item = self.server_list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                selected.append(item.text())
        return selected

    def save_agent(self):
        """Saves the current editor content. Handles add, update, rename, and overwrite scenarios."""
        agent_key = self.key_input.text().strip() # This is the dictionary key
        display_name = self.display_name_input.text().strip()
        model = self.model_input.text().strip()
        prompt = self.prompt_input.toPlainText().strip()
        selected_servers = self.get_selected_servers()

        if not agent_key:
            QMessageBox.warning(self, "Missing Key", "Agent Key cannot be empty.")
            return
        # Basic validation for key (optional, adjust as needed)
        if not agent_key.isidentifier(): # Checks if it's a valid Python identifier (no spaces etc.)
             QMessageBox.warning(self, "Invalid Key", "Agent Key should be a valid identifier (letters, numbers, underscores, cannot start with a number).")
             return

        # Use display name, fallback to agent key if display name is empty
        final_display_name = display_name if display_name else agent_key

        # Use specified model, fallback to default if empty
        final_model = model if model else DEFAULT_MODEL
        if not model:
             print(f"Model name empty for '{agent_key}', using default: {DEFAULT_MODEL}")

        # --- Determine Action: Add, Update, Rename, or Overwrite ---
        current_selection_item = self.agent_list.currentItem()
        current_selection_key = current_selection_item.text() if current_selection_item else None

        operation = "add" # Default assumption
        existing_key_data = self.agents_data.get(agent_key) # Check if the target key already exists
        old_key_to_delete = None # For rename operation

        if existing_key_data:
            if agent_key == current_selection_key:
                operation = "update" # Updating the currently selected agent
            else:
                # Trying to save with a key that exists but isn't selected
                reply = QMessageBox.question(self, "Confirm Overwrite",
                                             f"An agent with key '{agent_key}' already exists but is not selected.\nDo you want to overwrite it?",
                                             QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                             QMessageBox.StandardButton.No)
                if reply == QMessageBox.StandardButton.No:
                    return # User cancelled overwrite
                operation = "overwrite"
        elif current_selection_key and agent_key != current_selection_key:
             # The entered key is new, but an agent was selected - this implies rename
             operation = "rename"
             old_key_to_delete = current_selection_key # Mark the old key for deletion


        print(f"Save operation determined: {operation.upper()}")

        # --- Prepare agent configuration dictionary ---
        agent_config = {
            "display_name": final_display_name,
            "model": final_model,
            "system_prompt": prompt,
            "mcp_servers": selected_servers
        }

        # --- Perform rename if necessary (delete old key) ---
        if operation == "rename" and old_key_to_delete in self.agents_data:
            print(f"Renaming: Deleting old key '{old_key_to_delete}'")
            del self.agents_data[old_key_to_delete]


        # --- Add or Update the agent in the data dictionary ---
        self.agents_data[agent_key] = agent_config

        # --- Save to file and refresh list ---
        if self.save_agents_config():
            QMessageBox.information(self, "Success", f"Agent '{agent_key}' ({operation}) saved successfully.")

            # --- Refresh the agent list UI ---
            last_selected_key = agent_key # Key we just saved/added/renamed to

            # Reload data and repopulate list widget
            self.load_agents()

            # Try to re-select the item we just worked on
            items = self.agent_list.findItems(last_selected_key, Qt.MatchFlag.MatchExactly)
            if items:
                 self.agent_list.setCurrentItem(items[0], ) # Select the item
                 # Ensure the displayed details match the re-selected item
                 # Calling display_agent_details directly can cause recursion if not careful
                 # Since load_agents disconnects/reconnects the signal, this should be okay.
                 # Or manually trigger the update if needed after setting current item.
                 self.display_agent_details(items[0], None) # Explicitly refresh display
            else:
                 print(f"Could not re-select item with key: {last_selected_key}")
                 self.clear_editor_fields() # Clear form if item not found

        else:
             # Save failed, reload original data to prevent inconsistencies
             QMessageBox.warning(self,"Save Failed", "Agent data might be inconsistent. Reloading last saved state.")
             self.load_agents() # Reload from file to revert changes


    def delete_agent(self):
        """Deletes the selected agent."""
        selected_item = self.agent_list.currentItem()
        if not selected_item:
            QMessageBox.warning(self, "No Selection", "Please select the agent you want to delete from the list.")
            return

        agent_key = selected_item.text() # This is the key
        reply = QMessageBox.question(self, "Confirm Deletion",
                                     f"Are you sure you want to delete the agent configuration for '{agent_key}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            if agent_key in self.agents_data:
                del self.agents_data[agent_key]
                if self.save_agents_config():
                    QMessageBox.information(self, "Deleted", f"Agent '{agent_key}' deleted successfully.")
                    self.load_agents() # Refresh list (will clear selection and editor)
                else:
                     # Save failed after delete, revert by reloading
                     QMessageBox.warning(self,"Delete Failed", "Could not save after deletion. Reloading last saved state.")
                     self.load_agents()
            else:
                QMessageBox.warning(self, "Error", f"Could not find agent key '{agent_key}' in data to delete. Data might be out of sync.")
                # Optionally reload data here too
                self.load_agents()

    def closeEvent(self, event):
        # Potential Enhancement: Check for unsaved changes before closing
        # For now, just accept the close event
        print("Closing Agent Creator.")
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion") # Or another style like "Windows", "Macintosh"
    window = AgentCreatorGUI()
    window.show()
    sys.exit(app.exec())