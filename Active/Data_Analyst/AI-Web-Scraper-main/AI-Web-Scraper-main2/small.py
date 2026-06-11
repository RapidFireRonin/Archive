import os
import sys
import io
import base64
import json
import inspect
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QTextEdit,
    QPushButton, QLabel, QListWidget, QListWidgetItem, QInputDialog, QMessageBox, QTabWidget
)
from smolagents import CodeAgent, LiteLLMModel, Tool

# File for persistent storage of custom tool definitions
PERSISTENCE_FILE = "custom_tools.json"

def load_persistent_tools():
    """Load stored custom tools from the JSON file.
       Each tool is stored as a dict with keys: 'name' and 'code'.
    """
    if os.path.exists(PERSISTENCE_FILE):
        with open(PERSISTENCE_FILE, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
                if isinstance(data, list):
                    return data
            except json.JSONDecodeError:
                return []
    return []

def save_persistent_tools(tool_defs):
    """Save the list of custom tool definitions to the JSON file."""
    with open(PERSISTENCE_FILE, "w", encoding="utf-8") as f:
        json.dump(tool_defs, f, indent=2)

# Retrieve the API key from the environment variable.
API_KEY = os.environ.get("ANTHROPIC_API_KEY")
if not API_KEY:
    raise ValueError("Please set the ANTHROPIC_API_KEY environment variable with your Hugging Face API key.")

# Function to create/recreate the agent with allowed libraries and custom tools.
def create_agent(allowed_libs, custom_tools):
    model = LiteLLMModel(
        "anthropic/claude-3-5-sonnet-latest",
        temperature=0.2,
        api_key=API_KEY
    )
    default_libs = ['requests', 'bs4', 'pandas', 'numpy', 'matplotlib']
    libs = list(set(default_libs + allowed_libs))
    agent = CodeAgent(
        tools=custom_tools,
        model=model,
        additional_authorized_imports=libs,
        add_base_tools=True
    )
    return agent

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("smolagents UI")
        self.resize(800, 600)
        
        # Allowed libraries start with default values.
        self.allowed_libs = ['requests', 'bs4', 'pandas', 'numpy', 'matplotlib']
        
        # Load persistent custom tool definitions.
        self.persistent_tools = load_persistent_tools()
        # For now, initialize custom_tools as an empty list.
        self.custom_tools = []
        
        # Build the UI.
        self.setup_ui()
        
        # Populate the tool list (this creates self.tool_list, etc.).
        self.populate_tool_list()
        
        # Build active custom tools from persistent storage (using the check state from the list).
        self.activate_selected_tools()
        
        # Now create the agent with the allowed libraries and the active custom tools.
        self.agent = create_agent(self.allowed_libs, self.custom_tools)
    
    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Prompt input area.
        prompt_layout = QHBoxLayout()
        self.prompt_input = QLineEdit()
        self.prompt_input.setPlaceholderText("Enter your prompt here...")
        self.run_button = QPushButton("Run")
        self.run_button.clicked.connect(self.run_agent)
        prompt_layout.addWidget(QLabel("Prompt:"))
        prompt_layout.addWidget(self.prompt_input)
        prompt_layout.addWidget(self.run_button)
        main_layout.addLayout(prompt_layout)
        
        # Output area.
        self.output_area = QTextEdit()
        self.output_area.setReadOnly(True)
        main_layout.addWidget(QLabel("Agent Output:"))
        main_layout.addWidget(self.output_area)
        
        # Tabbed panel for managing libraries and custom tools.
        tab_widget = QTabWidget()
        main_layout.addWidget(tab_widget)
        
        # Allowed Libraries Tab.
        lib_tab = QWidget()
        lib_layout = QVBoxLayout()
        lib_tab.setLayout(lib_layout)
        self.lib_list = QListWidget()
        self.lib_list.addItems(self.allowed_libs)
        add_lib_button = QPushButton("Add Library")
        add_lib_button.clicked.connect(self.add_library)
        remove_lib_button = QPushButton("Remove Selected Library")
        remove_lib_button.clicked.connect(self.remove_library)
        lib_layout.addWidget(QLabel("Allowed Python Libraries:"))
        lib_layout.addWidget(self.lib_list)
        lib_layout.addWidget(add_lib_button)
        lib_layout.addWidget(remove_lib_button)
        tab_widget.addTab(lib_tab, "Allowed Libraries")
        
        # Custom Tools Tab.
        tool_tab = QWidget()
        tool_layout = QVBoxLayout()
        tool_tab.setLayout(tool_layout)
        self.tool_list = QListWidget()
        # Items in this list will be checkable.
        add_tool_button = QPushButton("Add New Tool")
        add_tool_button.clicked.connect(self.add_custom_tool)
        delete_tool_button = QPushButton("Delete Selected Tool")
        delete_tool_button.clicked.connect(self.delete_custom_tool)
        activate_button = QPushButton("Activate Selected Tools")
        activate_button.clicked.connect(self.activate_selected_tools)
        tool_layout.addWidget(QLabel("Stored Custom Tools (check to activate):"))
        tool_layout.addWidget(self.tool_list)
        tool_layout.addWidget(add_tool_button)
        tool_layout.addWidget(delete_tool_button)
        tool_layout.addWidget(activate_button)
        tab_widget.addTab(tool_tab, "Custom Tools")
    
    def populate_tool_list(self):
        """Populate the QListWidget with stored custom tools as checkable items."""
        self.tool_list.clear()
        for tool_def in self.persistent_tools:
            item = QListWidgetItem(tool_def.get("name", "Unnamed Tool"))
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked)  # By default, mark as active.
            self.tool_list.addItem(item)
    
    def build_tools_from_defs(self, tool_defs, active_only=True):
        """Given a list of tool definitions (each a dict with 'name' and 'code'),
        execute the code and return a list of tool instances.
        If active_only is True, only include tools whose corresponding list widget item is checked.
        """
        tools = []
        active_names = set()
        if active_only:
            for i in range(self.tool_list.count()):
                item = self.tool_list.item(i)
                if item.checkState() == Qt.Checked:
                    active_names.add(item.text())
        for tool_def in tool_defs:
            name = tool_def.get("name")
            code = tool_def.get("code")
            if active_only and name not in active_names:
                continue
            local_ns = {}
            try:
                exec(code, globals(), local_ns)
                # Look for a class that subclasses Tool and whose name matches (case-insensitive).
                for obj in local_ns.values():
                    if inspect.isclass(obj) and issubclass(obj, Tool) and obj.__name__.lower() == name.lower():
                        tool_instance = obj()
                        tools.append(tool_instance)
                        break
            except Exception as e:
                print(f"Error loading tool '{name}': {e}")
        return tools
    
    def activate_selected_tools(self):
        """Rebuild the active custom tools list based on the checked items in the tool list."""
        self.custom_tools = self.build_tools_from_defs(self.persistent_tools, active_only=True)
        self.agent = create_agent(self.allowed_libs, self.custom_tools)
        QMessageBox.information(self, "Success", "Activated selected custom tools for this session.")
    
    def run_agent(self):
        prompt = self.prompt_input.text().strip()
        if not prompt:
            QMessageBox.warning(self, "Input Error", "Please enter a prompt.")
            return
        self.output_area.append("Running agent...")
        try:
            response = self.agent.run(prompt)
            self.output_area.append("Agent Response:\n" + str(response) + "\n")
        except Exception as e:
            self.output_area.append("Error: " + str(e) + "\n")
    
    def add_library(self):
        lib, ok = QInputDialog.getText(self, "Add Library", "Enter library name (e.g., matplotlib):")
        if ok and lib:
            if lib not in self.allowed_libs:
                self.allowed_libs.append(lib)
                self.lib_list.addItem(lib)
                self.agent = create_agent(self.allowed_libs, self.custom_tools)
            else:
                QMessageBox.information(self, "Info", "Library already exists.")
    
    def remove_library(self):
        for item in self.lib_list.selectedItems():
            self.allowed_libs.remove(item.text())
            self.lib_list.takeItem(self.lib_list.row(item))
        self.agent = create_agent(self.allowed_libs, self.custom_tools)
    
    def add_custom_tool(self):
        # Ask for the tool name.
        tool_name, ok = QInputDialog.getText(self, "Add Custom Tool", "Enter tool name:")
        if not ok or not tool_name:
            return
        # Ask for the Python code that defines the tool.
        tool_code, ok = QInputDialog.getMultiLineText(
            self, "Add Custom Tool",
            "Enter Python code for your custom tool.\n"
            "The code must define a class that subclasses smolagents.Tool with the following attributes:\n"
            "  - name (e.g., \"test\")\n"
            "  - description (string)\n"
            "  - inputs (dict with keys: type, description, and optionally nullable)\n"
            "  - output_type (string)\n"
            "and it must implement a forward() method.\n\n"
            "Example:\n"
            "-----------------------------------------------------\n"
            "from smolagents import Tool\n\n"
            "class TestTool(Tool):\n"
            "    name = \"test\"\n"
            "    description = \"Returns the square of an integer.\"\n"
            "    inputs = {\"x\": {\"type\": \"integer\", \"description\": \"The integer to square.\", \"nullable\": False}}\n"
            "    output_type = \"integer\"\n\n"
            "    def forward(self, x: int):\n"
            "        return x * x\n"
            "-----------------------------------------------------\n"
        )
        if not ok or not tool_code:
            return
        
        try:
            normalized_code = tool_code.replace('\r\n', '\n').strip()
            local_ns = {}
            exec(normalized_code, globals(), local_ns)
            # Find a class that subclasses Tool with a name matching tool_name.
            found_tool_class = None
            for obj in local_ns.values():
                if inspect.isclass(obj) and issubclass(obj, Tool) and obj.__name__.lower() == tool_name.lower():
                    found_tool_class = obj
                    break
            if not found_tool_class:
                QMessageBox.warning(self, "Error", f"No class subclassing Tool named '{tool_name}' found in the provided code.")
                return
            # Add the new tool definition to persistent storage.
            new_tool_def = {"name": tool_name, "code": normalized_code}
            self.persistent_tools.append(new_tool_def)
            save_persistent_tools(self.persistent_tools)
            self.populate_tool_list()
            QMessageBox.information(self, "Success", f"Tool '{tool_name}' added and saved persistently.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to add custom tool: {e}")
    
    def delete_custom_tool(self):
        items_to_delete = []
        for i in range(self.tool_list.count()):
            item = self.tool_list.item(i)
            if item.checkState() == Qt.Checked:
                items_to_delete.append(item.text())
        if not items_to_delete:
            QMessageBox.information(self, "Info", "No tool selected for deletion.")
            return
        self.persistent_tools = [td for td in self.persistent_tools if td.get("name") not in items_to_delete]
        save_persistent_tools(self.persistent_tools)
        self.populate_tool_list()
        QMessageBox.information(self, "Success", "Selected tools deleted from storage.")
        # Rebuild active tools in case any deleted ones were active.
        self.activate_selected_tools()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
