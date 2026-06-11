import dearpygui.dearpygui as dpg
from openai import OpenAI
import json
import os
import time
import importlib
import inspect
from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, Field
import pyautogui

# -----------------------------
# Define available execution functions for pyautogui control.
# -----------------------------
def move_mouse(x: int, y: int, duration: float):
    import pyautogui
    print(f"Moving mouse to ({x}, {y}) over {duration} seconds")
    pyautogui.moveTo(x, y, duration=duration)

def click(x: int, y: int, clicks: int, interval: float):
    import pyautogui
    print(f"Clicking at ({x}, {y}) {clicks} times with {interval} sec interval")
    pyautogui.click(x, y, clicks=clicks, interval=interval)

def write_text(text: str, interval: float):
    import pyautogui
    print(f"Writing text: {text} with {interval} sec interval")
    pyautogui.write(text, interval=interval)

def press_hotkey(keys: List[str]):
    import pyautogui
    print(f"Pressing hotkey: {keys}")
    pyautogui.hotkey(*keys)
def open_cmd():
    print("Opening Command Prompt...")
    pyautogui.hotkey("win", "r")  # Open "Run" window
    time.sleep(1)
    pyautogui.write("cmd", interval=0.1)
    pyautogui.press("enter")
    time.sleep(1)  # Wait for CMD to open

# 🔹 Change Directory in CMD
def cd(path: str):
    print(f"Changing directory to: {path}")
    pyautogui.write(f"cd {path}\n", interval=0.1)
    time.sleep(1)

# 🔹 Run a Command in CMD
def run_cmd(command: str):
    print(f"Running command: {command}")
    pyautogui.write(f"{command}\n", interval=0.1)
    time.sleep(1)

def register_bs4_functions():
    """Register BeautifulSoup functions with automatic object creation."""
    from bs4 import BeautifulSoup

    def parse_html(html: str, parser: str = "html.parser"):
        """Creates a BeautifulSoup object from HTML."""
        return BeautifulSoup(html, parser)

    function_registry.functions["bs4.parse_html"] = (None, parse_html)
def register_scrapy_functions():
    """Registers a simplified Scrapy execution method."""
    from scrapy.crawler import CrawlerProcess
    from scrapy.spiders import Spider

    class DynamicSpider(Spider):
        name = "dynamic_spider"
        custom_settings = {"LOG_LEVEL": "ERROR"}
        html_content = ""

        def __init__(self, url, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.start_urls = [url]

        def parse(self, response):
            self.html_content = response.text

    def fetch_html(url: str):
        """Run a Scrapy spider dynamically and fetch the page HTML."""
        process = CrawlerProcess()
        spider = DynamicSpider(url)
        process.crawl(spider)
        process.start()
        return spider.html_content

    function_registry.functions["scrapy.fetch_html"] = (None, fetch_html)
def register_playwright_functions():
    """Register Playwright browser automation functions."""
    from playwright.sync_api import sync_playwright

    def open_browser():
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(headless=False)
        return browser.new_page()

    function_registry.functions["playwright.open_browser"] = (None, open_browser)

# -----------------------------
# Dynamic Function Discovery & Execution
# -----------------------------
class DynamicFunctionRegistry:
    """Registry for dynamically discovering and executing functions from various libraries."""
    
    def __init__(self):
        self.functions = {}  # Maps function_name -> (module, func)
        self.imported_modules = {}  # Cache for imported modules
        
    def import_module(self, module_name):
        """Dynamically import a module if not already imported."""
        if module_name in self.imported_modules:
            return self.imported_modules[module_name]
        
        try:
            module = importlib.import_module(module_name)
            self.imported_modules[module_name] = module
            return module
        except ImportError as e:
            raise ImportError(f"Could not import module {module_name}: {e}")

    def auto_discover_module_functions(self, module_name):
        """Automatically discover standalone functions and class methods in a module."""
        module = self.import_module(module_name)
        discovered = []

        # Detect standalone functions
        for name, member in inspect.getmembers(module, inspect.isfunction):
            if not name.startswith('_'):
                self.functions[f"{module_name}.{name}"] = (module, member)
                discovered.append(f"{module_name}.{name}")

        # Detect class methods inside the module
        for class_name, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ == module_name:  # Ensure the class belongs to the module
                for method_name, method in inspect.getmembers(cls, inspect.isfunction):
                    if not method_name.startswith('_'):
                        function_path = f"{module_name}.{class_name}.{method_name}"
                        self.functions[function_path] = (cls, method)
                        discovered.append(function_path)

        return discovered

    def register_function(self, module_name, function_name):
        """Register a function from a module."""
        module = self.import_module(module_name)
        
        if not hasattr(module, function_name):
            raise AttributeError(f"Module {module_name} has no function {function_name}")
        
        func = getattr(module, function_name)
        if not callable(func):
            raise TypeError(f"{module_name}.{function_name} is not callable")
        
        self.functions[f"{module_name}.{function_name}"] = (module, func)
        return func
    
    def execute_function(self, function_path, **kwargs):

        """Execute a function by its full path (module.function or module.Class.method)."""
        
        if function_path in function_registry.functions:
            module_or_class, func = function_registry.functions[function_path]

            # If func is a class method, instantiate the class first
            if inspect.isclass(module_or_class):
                instance = module_or_class(**kwargs)  # Create instance with provided parameters
                return func(instance)  # Call method with instance
            else:
                return func(**kwargs)  # Execute standalone function

        else:
            try:
                module_name, function_name = function_path.rsplit('.', 1)
                func = function_registry.register_function(module_name, function_name)
                return func(**kwargs)
            except Exception as e:
                raise ValueError(f"Could not find or execute function {function_path}: {e}")

    
    def get_registered_functions(self):
        """Return list of all registered function paths."""
        return list(self.functions.keys())
    
    

# Initialize the function registry
function_registry = DynamicFunctionRegistry()

def classify_module(module_name):
    """Classifies a module as either FUNCTION-BASED or OBJECT-BASED."""
    module = function_registry.import_module(module_name)

    if hasattr(module, "__dict__"):
        # Check if module contains mostly classes
        class_count = len([m for m in module.__dict__.values() if inspect.isclass(m)])
        function_count = len([m for m in module.__dict__.values() if inspect.isfunction(m)])

        if class_count > function_count:
            return "object-based"
        else:
            return "function-based"

    return "unknown"

# -----------------------------
# Define Pydantic models for sequential execution
# -----------------------------
class ExecutionStep(BaseModel):
    function: str = Field(..., description="Function to execute in format 'module.function'")
    parameters: Dict[str, Any] = Field(
        default_factory=dict, description="Parameters for the function"
    )

class SequentialActions(BaseModel):
    steps: List[ExecutionStep] = Field(..., description="A sequence of actions to execute")

# -----------------------------
# Agent Storage and Management
# -----------------------------
agents_file = "agents.json"
agents = {}  # Each agent: { "name": str, "system_prompt": str, "pydantic_model": str, "registered_modules": List[str] }

def load_agents_from_file():
    global agents
    if os.path.exists(agents_file):
        with open(agents_file, "r") as f:
            try:
                data = json.load(f)
                agents = data if isinstance(data, dict) else {}
                
                # Register any modules from loaded agents
                for agent_data in agents.values():
                    for module_name in agent_data.get("registered_modules", []):
                        try:
                            function_registry.auto_discover_module_functions(module_name)
                            log_debug(f"Auto-discovered functions in {module_name}")
                        except Exception as e:
                            log_debug(f"Error loading module {module_name}: {e}")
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
    
    # Get registered modules
    registered_modules = []
    modules_text = dpg.get_value("registered_modules").strip()
    if modules_text:
        registered_modules = [m.strip() for m in modules_text.split(',')]
    
    if not name:
        dpg.set_value("output_text", "Agent name is required.")
        return
    
    # Register new modules
    for module_name in registered_modules:
        try:
            discovered = function_registry.auto_discover_module_functions(module_name)
            log_debug(f"Auto-discovered {len(discovered)} functions in {module_name}")
        except Exception as e:
            log_debug(f"Error registering module {module_name}: {e}")
    
    agents[name] = {
        "system_prompt": system_prompt, 
        "pydantic_model": model_code,
        "registered_modules": registered_modules
    }
    save_agents_to_file()
    update_agents_list()
    dpg.set_value("selected_agent", name)
    dpg.set_value("output_text", f"Agent '{name}' saved successfully.")
    update_available_functions()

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
        dpg.set_value("registered_modules", "")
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
        dpg.set_value("registered_modules", ",".join(agent_data.get("registered_modules", [])))
        dpg.set_value("output_text", f"Agent '{selected_agent}' loaded.")
        update_available_functions()
    else:
        dpg.set_value("output_text", "Selected agent not found.")

def update_available_functions():
    functions_list = function_registry.get_registered_functions()
    dpg.set_value("available_functions", "\n".join(functions_list))

# -----------------------------
# Model Builder Functions
# -----------------------------
field_rows = []   # List to track field row IDs
next_field_id = 1  # Unique id counter for each new field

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
    generate_model_code()

def remove_field_callback(sender, app_data, user_data):
    field_id = user_data
    if field_id in field_rows:
        field_rows.remove(field_id)
        if dpg.does_item_exist(f"field_row_{field_id}"):
            dpg.delete_item(f"field_row_{field_id}", children_only=False)
        generate_model_code()
        dpg.configure_item("fields_group", height=149)
        dpg.configure_item("fields_group", height=150)

def generate_model_code():
    # Generate model code without any defaults
    class_name = dpg.get_value("model_class_name").strip() or "UserModel"
    code_lines = [
        "from pydantic import BaseModel, Field",
        "from typing import List, Dict, Any",
        "",
        "# Define the individual step model",
        "class ExecutionStep(BaseModel):",
        "    function: str = Field(..., description=\"Function to execute in format 'module.function'\")",
        "    parameters: Dict[str, Any] = Field(default_factory=dict, description=\"Parameters for the function\")",
        "",
        "# Define the sequential actions wrapper",
        "class SequentialActions(BaseModel):",
        "    steps: List[ExecutionStep] = Field(..., description=\"A sequence of actions to execute\")",
        "",
        f"# Alias for SequentialActions",
        f"{class_name} = SequentialActions",
    ]
    generated_code = "\n".join(code_lines)
    dpg.set_value("model_preview", generated_code)

# -----------------------------
# Debug Logging
# -----------------------------
debug_messages = []
def log_debug(message: str):
    global debug_messages
    timestamp = time.strftime("%H:%M:%S")
    formatted_message = f"[{timestamp}] {message}"
    debug_messages.append(formatted_message)
    if len(debug_messages) > 100:  # Limit the number of messages
        debug_messages = debug_messages[-100:]
    dpg.set_value("debug_output", "\n".join(debug_messages))
    print(formatted_message)

# -----------------------------
# Custom OpenAI Client
# -----------------------------
client = OpenAI()  # Assumes your custom client supports text_format in parse

# -----------------------------
# Generate Response and Execute Sequential Steps
# -----------------------------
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

    # Execute the model code in an isolated namespace
    model_namespace = {}
    try:
        exec(model_code, model_namespace)
        log_debug("Executed model code. Namespace keys: " + str(list(model_namespace.keys())))
    except Exception as e:
        dpg.set_value("output_text", f"Error in model code:\n{e}")
        return

    # Retrieve the model class; fall back to 'SequentialActions' if needed
    model_name = dpg.get_value("model_class_name").strip() or "UserModel"
    if model_name not in model_namespace:
        if "SequentialActions" in model_namespace:
            log_debug(f"Model '{model_name}' not found. Falling back to 'SequentialActions'.")
            model_class = model_namespace["SequentialActions"]
        else:
            dpg.set_value("output_text", f"Model '{model_name}' not found in executed code. Available: {list(model_namespace.keys())}")
            return
    else:
        model_class = model_namespace[model_name]

    # Enhance system prompt with available functions
    available_functions = function_registry.get_registered_functions()
    enhanced_prompt = (
        f"{system_prompt}\n\n"
        f"Available functions: {', '.join(available_functions)}\n\n"
        f"User request: {user_input}"
    )

    try:
        response = client.responses.parse(
            model="gpt-4o",
            input=enhanced_prompt,
            instructions=(
                "Output valid JSON matching the SequentialActions schema. "
                "Ensure the JSON contains a 'steps' field with a list of action objects."
            ),
            text_format=model_class
        )
        log_debug("Raw API response received successfully")
    except Exception as e:
        dpg.set_value("output_text", f"Error generating response:\n{e}")
        return

    try:
        # Expecting a sequential actions object
        sequential_actions = response.output[0].content[0].parsed
        structured_json = sequential_actions.model_dump_json(indent=2)
        dpg.set_value("output_text", f"Structured Response:\n{structured_json}")

        # Execute each action in sequence
        for idx, step in enumerate(sequential_actions.steps):
            try:
                function_path = step.function
                parameters = step.dict(exclude={"function"})  # Extract all function arguments

                log_debug(f"Executing step {idx+1}: {function_path} with parameters {parameters}")

                # 🔥 FIX: Check if function exists before executing
                if function_path in function_registry.functions:
                    result = function_registry.execute_function(function_path, **parameters)
                    log_debug(f"Step {idx+1} executed successfully. Result: {result}")
                else:
                    log_debug(f"⚠️ Error: Function '{function_path}' is not registered.")
                
                time.sleep(0.5)  # Optional delay between steps

            except Exception as e:
                log_debug(f"❌ Error executing step {idx+1}: {e}")

        
    except Exception as e:
        dpg.set_value("output_text", f"Error parsing structured response:\n{e}")

def register_new_module():

    
    """Automatically classify and register a module."""
    module_name = dpg.get_value("new_module_name").strip()
    if not module_name:
        log_debug("No module name provided")
        return

    try:
        module_type = classify_module(module_name)

        if module_type == "function-based":
            discovered = function_registry.auto_discover_module_functions(module_name)
            log_debug(f"Registered {len(discovered)} functions from {module_name}")

        elif module_type == "object-based":
            log_debug(f"Module {module_name} is object-based. Registering manually...")
            if module_name == "bs4":
                register_bs4_functions()
            elif module_name == "scrapy":
                register_scrapy_functions()
            elif module_name == "playwright":
                register_playwright_functions()
            else:
                log_debug(f"No manual registration found for {module_name}")

        update_available_functions()

    except Exception as e:
        log_debug(f"Error registering module {module_name}: {e}")


# -----------------------------
# Setup DearPyGui UI
# -----------------------------
dpg.create_context()

with dpg.window(label="Dynamic Function Execution UI", width=980, height=980):
    with dpg.tab_bar():
        with dpg.tab(label="Agent Management"):
            dpg.add_text("Agent Configuration")
            dpg.add_combo(list(agents.keys()), tag="selected_agent", callback=load_agent, width=300)
            dpg.add_input_text(label="Agent Name", tag="agent_name", width=300)
            dpg.add_input_text(label="System Prompt", tag="agent_prompt", multiline=True, width=600, height=80)
            
            dpg.add_text("Registered Modules (comma-separated)")
            dpg.add_input_text(tag="registered_modules", width=600)
            
            with dpg.group(horizontal=True):
                dpg.add_input_text(label="New Module", tag="new_module_name", width=300)
                dpg.add_button(label="Register Module", callback=register_new_module)
            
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
        
        with dpg.tab(label="Execution"):
            dpg.add_text("Available Functions:")
            dpg.add_input_text(tag="available_functions", multiline=True, width=600, height=150, readonly=True)
            
            dpg.add_separator()
            
            dpg.add_input_text(label="Enter your prompt:", tag="input_prompt", multiline=True, width=600, height=80)
            with dpg.group(horizontal=True):
                dpg.add_button(label="Generate Response", callback=generate_response)
                dpg.add_checkbox(label="Stop on Error", tag="stop_on_error", default_value=True)
            
            dpg.add_text("Response Output:", color=(200, 200, 200))
            dpg.add_input_text(tag="output_text", readonly=True, multiline=True, width=600, height=200)
        
        with dpg.tab(label="Debug"):
            dpg.add_text("Debug Output:")
            dpg.add_input_text(tag="debug_output", multiline=True, readonly=True, width=600, height=400)
            dpg.add_button(label="Clear Debug Log", callback=lambda: dpg.set_value("debug_output", ""))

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

# Initialize with some common libraries
try:
    function_registry.auto_discover_module_functions("pyautogui")
except ImportError:
    log_debug("pyautogui not installed. Install with 'pip install pyautogui' if needed.")

try:
    function_registry.auto_discover_module_functions("time")
except ImportError:
    log_debug("Error importing time module.")
# Initialize the function registry
function_registry = DynamicFunctionRegistry()

# 🔥 Explicitly Register Core Execution Functions
function_registry.functions["move_mouse"] = (None, move_mouse)
function_registry.functions["click"] = (None, click)
function_registry.functions["write_text"] = (None, write_text)
function_registry.functions["press_hotkey"] = (None, press_hotkey)
function_registry.functions["open_cmd"] = (None, open_cmd)
function_registry.functions["cd"] = (None, cd)
function_registry.functions["run_cmd"] = (None, run_cmd)
log_debug("✅ Registered built-in execution functions: move_mouse, click, write_text, press_hotkey")

# Debug: Print registered functions to verify
log_debug(f"📌 Registered Functions: {function_registry.get_registered_functions()}")

# Load agents from file (keep this after registering functions)
load_agents_from_file()
update_available_functions()

# Start DearPyGUI UI
dpg.create_viewport(title="Dynamic Function Execution UI", width=980, height=980)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()

load_agents_from_file()
update_available_functions()

dpg.create_viewport(title="Dynamic Function Execution UI", width=980, height=980)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()