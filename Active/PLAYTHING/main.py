import os
import json
import tkinter as tk
from tkinter import scrolledtext, messagebox
from langchain_community.chat_models import ChatOpenAI
from langchain.chains import LLMChain
from langchain.prompts import ChatPromptTemplate
import importlib.util

# --- Config ---
CONFIG_FILE = "config.json"
TOOLS_FOLDER = "tools"
os.makedirs(TOOLS_FOLDER, exist_ok=True)

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"system_prompt": "You are a helpful assistant."}

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

config = load_config()

# --- OpenAI API ---
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("Set OPENAI_API_KEY in environment variables.")

# --- Default tool ---
def windows_popup_tool(message: str):
    import ctypes
    ctypes.windll.user32.MessageBoxW(0, message, "Popup Tool", 0x40)
    return f"Windows popup shown with message: {message}"

TOOLS = {
    "popup": windows_popup_tool,
}

# --- Load saved tools ---
def load_saved_tools():
    for filename in os.listdir(TOOLS_FOLDER):
        if filename.endswith(".py"):
            tool_name = filename[:-3]
            path = os.path.join(TOOLS_FOLDER, filename)
            try:
                spec = importlib.util.spec_from_file_location(tool_name, path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                TOOLS[tool_name] = getattr(module, "tool_function")
            except Exception as e:
                print(f"Failed loading tool {tool_name}: {e}")

load_saved_tools()

# --- Agentic multi-tool logic ---
def run_agentic_tools(user_input, selected_tools, system_prompt, max_uses=3):
    tool_usage_counter = {tool: 0 for tool in selected_tools}
    tool_outputs = ""
    iteration = 0
    while any(count < max_uses for count in tool_usage_counter.values()):
        iteration += 1
        # LLM decides which tools to run next
        prompt = f"{system_prompt}\nUser input: {user_input}\nPrevious tool outputs:\n{tool_outputs}\nSelect which tools to run next from {selected_tools} (format 'tool_name: input text'). Only tools not exceeding max uses."
        llm = ChatOpenAI(model_name="gpt-4o", temperature=0.7, openai_api_key=OPENAI_API_KEY)
        try:
            llm_response = llm(prompt)
        except Exception as e:
            tool_outputs += f"LLM ERROR: {e}\n"
            break

        any_run = False
        for line in llm_response.splitlines():
            if ":" not in line:
                continue
            tool_name, tool_input = line.split(":", 1)
            tool_name = tool_name.strip()
            tool_input = tool_input.strip()
            if tool_name in selected_tools and tool_usage_counter[tool_name] < max_uses:
                try:
                    result = TOOLS[tool_name](tool_input)
                    tool_usage_counter[tool_name] += 1
                    tool_outputs += f"[Tool: {tool_name} Run {tool_usage_counter[tool_name]}/{max_uses}]\n{result}\n"
                    any_run = True
                except Exception as e:
                    tool_outputs += f"[Tool: {tool_name} ERROR] {e}\n"
                    tool_usage_counter[tool_name] = max_uses
        if not any_run or iteration > 10:  # safety stop
            break

    # Final LLM reasoning
    final_prompt = f"{system_prompt}\nUser input: {user_input}\nTool outputs:\n{tool_outputs}\nProvide final reasoning and answer."
    chain = LLMChain(
        llm=ChatOpenAI(model_name="gpt-4o", temperature=0.7, openai_api_key=OPENAI_API_KEY),
        prompt=ChatPromptTemplate.from_template("{input}")
    )
    try:
        final_answer = chain.run(final_prompt)
    except Exception as e:
        final_answer = f"LLM final reasoning ERROR: {e}"

    return tool_outputs + "\nFinal Answer:\n" + final_answer

# --- GUI ---
class AgentGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Agentic LangChain App")
        self.geometry("1200x900")

        # Frames
        self.left_frame = tk.Frame(self)
        self.left_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.right_frame = tk.Frame(self)
        self.right_frame.pack(side="right", fill="both", expand=True, padx=5, pady=5)

        # User Prompt
        tk.Label(self.left_frame, text="User Prompt:").pack(anchor="w")
        self.prompt_box = scrolledtext.ScrolledText(self.left_frame, height=10)
        self.prompt_box.pack(fill="x", padx=5, pady=5)

        # System Prompt
        tk.Label(self.left_frame, text="System Prompt:").pack(anchor="w")
        self.system_prompt_box = scrolledtext.ScrolledText(self.left_frame, height=6)
        self.system_prompt_box.pack(fill="x", padx=5, pady=5)
        self.system_prompt_box.insert(tk.END, config.get("system_prompt", ""))

        # Tool Name
        tk.Label(self.left_frame, text="Tool Name:").pack(anchor="w")
        self.tool_name_entry = tk.Entry(self.left_frame)
        self.tool_name_entry.pack(fill="x", padx=5, pady=5)

        # Dynamic Tool Code
        tk.Label(self.left_frame, text="Dynamic Tool Code (define 'tool_function(input_str)')").pack(anchor="w")
        self.dynamic_tool_box = scrolledtext.ScrolledText(self.left_frame, height=12)
        self.dynamic_tool_box.insert(tk.END, "# Template:\n# def tool_function(input_str):\n#     \"\"\"Describe what this tool does\"\"\"\n#     return 'Output'")
        self.dynamic_tool_box.pack(fill="x", padx=5, pady=5)

        # Max Tool Uses
        tk.Label(self.left_frame, text="Max Tool Uses Per Request:").pack(anchor="w")
        self.max_tool_uses_var = tk.IntVar(value=1)
        self.max_tool_spinbox = tk.Spinbox(self.left_frame, from_=1, to=10, textvariable=self.max_tool_uses_var)
        self.max_tool_spinbox.pack(fill="x", padx=5, pady=5)

        # Tool Selection Multi-list
        tk.Label(self.left_frame, text="Select Tools (multi-select allowed):").pack(anchor="w")
        self.tool_listbox = tk.Listbox(self.left_frame, selectmode="multiple", exportselection=False)
        self.tool_listbox.pack(fill="x", padx=5, pady=5)
        self.update_tool_listbox()

        # Buttons
        button_frame = tk.Frame(self.left_frame)
        button_frame.pack(fill="x", pady=10)
        tk.Button(button_frame, text="Run", command=self.run_agent).pack(side="left", padx=5)
        tk.Button(button_frame, text="Save System Prompt", command=self.save_system_prompt).pack(side="left", padx=5)
        tk.Button(button_frame, text="Save Tool", command=self.save_dynamic_tool).pack(side="left", padx=5)
        tk.Button(button_frame, text="Load Tool", command=self.load_tool_code).pack(side="left", padx=5)
        tk.Button(button_frame, text="Delete Tool", command=self.delete_tool).pack(side="left", padx=5)

        # Output
        tk.Label(self.right_frame, text="Output (train-of-thought + tool outputs):").pack(anchor="w")
        self.output_box = scrolledtext.ScrolledText(self.right_frame, height=40)
        self.output_box.pack(fill="both", expand=True, padx=5, pady=5)

    # --- Button Functions ---
    def save_system_prompt(self):
        system_prompt = self.system_prompt_box.get("1.0", tk.END).strip()
        config["system_prompt"] = system_prompt
        save_config(config)
        messagebox.showinfo("Saved", "System prompt saved successfully.")

    def save_dynamic_tool(self):
        tool_name = self.tool_name_entry.get().strip()
        dynamic_tool_code = self.dynamic_tool_box.get("1.0", tk.END).strip()
        if not tool_name:
            messagebox.showwarning("Warning", "Please enter a tool name!")
            return
        if not dynamic_tool_code:
            messagebox.showwarning("Warning", "Dynamic tool code is empty!")
            return

        tool_file = os.path.join(TOOLS_FOLDER, f"{tool_name}.py")
        with open(tool_file, "w", encoding="utf-8") as f:
            f.write(dynamic_tool_code)

        try:
            spec = importlib.util.spec_from_file_location(tool_name, tool_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            TOOLS[tool_name] = getattr(module, "tool_function")
            self.update_tool_listbox()
            messagebox.showinfo("Saved", f"Tool '{tool_name}' saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load tool: {e}")

    def load_tool_code(self):
        selection = self.tool_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a tool to load!")
            return
        selected_tool = self.tool_listbox.get(selection[0])
        tool_file = os.path.join(TOOLS_FOLDER, f"{selected_tool}.py")
        if os.path.exists(tool_file):
            with open(tool_file, "r", encoding="utf-8") as f:
                self.dynamic_tool_box.delete("1.0", tk.END)
                self.dynamic_tool_box.insert(tk.END, f.read())
            self.tool_name_entry.delete(0, tk.END)
            self.tool_name_entry.insert(0, selected_tool)

    def delete_tool(self):
        selection = self.tool_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a tool to delete!")
            return
        selected_tool = self.tool_listbox.get(selection[0])
        tool_file = os.path.join(TOOLS_FOLDER, f"{selected_tool}.py")
        if os.path.exists(tool_file):
            os.remove(tool_file)
        if selected_tool in TOOLS:
            del TOOLS[selected_tool]
        self.update_tool_listbox()
        messagebox.showinfo("Deleted", f"Tool '{selected_tool}' deleted successfully.")

    def update_tool_listbox(self):
        self.tool_listbox.delete(0, tk.END)
        for tool in TOOLS.keys():
            self.tool_listbox.insert(tk.END, tool)

    def run_agent(self):
        user_input = self.prompt_box.get("1.0", tk.END).strip()
        system_prompt = self.system_prompt_box.get("1.0", tk.END).strip()
        selection = self.tool_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one tool!")
            return
        selected_tools = [self.tool_listbox.get(i) for i in selection]
        max_uses = self.max_tool_uses_var.get()
        self.output_box.delete("1.0", tk.END)
        self.output_box.insert(tk.END, "Running tools...\n")
        output = run_agentic_tools(user_input, selected_tools, system_prompt, max_uses)
        self.output_box.insert(tk.END, output)

# --- Run App ---
if __name__ == "__main__":
    app = AgentGUI()
    app.mainloop()
