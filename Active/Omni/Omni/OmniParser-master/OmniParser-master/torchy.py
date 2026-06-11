import os
import sys
import re
import tkinter as tk
from tkinter import filedialog
import dearpygui.dearpygui as dpg
from litellm import completion  # Using litellm's completion interface
import win32com.client as win32

# Monkey-patch win32com.client to add an RGB function if not present.
if not hasattr(win32, "RGB"):
    win32.RGB = lambda r, g, b: r + (g << 8) + (b << 16)

def modern_browse_file():
    """Uses Tkinter's filedialog to get a file path."""
    # Create a hidden Tkinter root window.
    root = tk.Tk()
    root.withdraw()
    file_path = filedialog.askopenfilename(
        title="Select an Excel file",
        filetypes=[("Excel Files", "*.xlsx *.xls"), ("All Files", "*.*")]
    )
    root.destroy()
    return file_path

def extract_code(text):
    """
    Extracts Python code from the given text.
    Replaces literal "\n" with actual newlines,
    removes code fences if present, and fixes stray escape sequences.
    """
    # Replace literal "\n" with actual newline characters.
    text = text.replace("\\n", "\n")
    # Remove any leading/trailing whitespace or stray backslashes.
    text = text.lstrip("\n\\").rstrip("\\")
    # Look for code fenced with ```python ... ```
    match = re.search(r"```python(.*?)```", text, re.DOTALL)
    if match:
        code = match.group(1).strip()
    else:
        code = text.strip()
    # Replace escaped single quotes (\\') with a single quote (')
    code = code.replace("\\'", "'")
    return code

def process_callback(sender, app_data):
    # Retrieve the agent prompt and the file path (if any) from the GUI.
    agent_prompt = dpg.get_value("prompt_input")
    imported_file = dpg.get_value("file_input")
    
    # Construct task details.
    task_details = (f"Excel file to modify: {imported_file}"
                    if imported_file.strip() else "No input file provided, create a new workbook.")
    
    # System instructions to guide the code generation.
    system_instructions = (
        "You are an expert Python developer specializing in Excel automation using pywin32 COM. "
        "Write a complete, self-contained Python script that creates an Excel document with malaria data. "
        "The script must open Excel in visible mode (excel.Visible = True) so that changes are visible, "
        "create (or modify) a workbook, autofit columns, and save the file to "
        "'C:\\Users\\Garrett\\Desktop\\EXCELL\\output.xlsx'. When saving, use FileFormat=51 to ensure the file is saved as XLSX. "
        "Do not include any commentary or explanation—only the Python code."
    )
    
    full_prompt = (
        f"{system_instructions}\n\n"
        f"User prompt: {agent_prompt}\n"
        f"Task details: {task_details}\n"
    )
    
    # Retrieve the API key.
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        dpg.set_value("status_text", "Error: OPENAI_API_KEY environment variable is not set.")
        return
    
    try:
        # Call litellm's completion function with the GPT-4o model and increased token limit.
        generated_response = completion(
            model="openai/gpt-4o",
            messages=[{"role": "user", "content": full_prompt}],
            max_tokens=16384
        )
        # Extract the generated text.
        generated_text = getattr(generated_response, "content", str(generated_response))
    except Exception as e:
        dpg.set_value("status_text", f"Agent error: {e}")
        return

    # Clean the generated code.
    generated_code = extract_code(generated_text)
    print("Generated Code:\n", generated_code)
    
    # Prepare an isolated namespace; inject the patched win32 module.
    exec_namespace = {"win32": win32}
    try:
        exec(generated_code, exec_namespace)
        dpg.set_value("status_text", 
                      "Excel file successfully generated at:\nC:\\Users\\Garrett\\Desktop\\EXCELL\\output.xlsx\nExcel remains open for viewing.")
    except Exception as e:
        dpg.set_value("status_text", f"Error executing generated code: {e}")
        print("Execution error:", e)

def main():
    dpg.create_context()
    
    with dpg.window(label="Excel Automation Agent", width=700, height=500):
        dpg.add_text("Enter your prompt to instruct the agent to create Excel automation code:")
        dpg.add_input_text(tag="prompt_input", label="Agent Prompt", multiline=True, height=100, width=650,
                           default_value="Create an Excel document with malaria data.")
        dpg.add_spacer(height=10)
        # Instead of a built-in file browser, we use a button that launches Tkinter's file dialog.
        dpg.add_input_text(tag="file_input", label="Excel File (optional)", default_value="", width=400)
        dpg.add_button(label="Browse (Modern File Browser)", callback=lambda: dpg.set_value("file_input", modern_browse_file()))
        dpg.add_spacer(height=10)
        dpg.add_button(label="Generate & Execute Code", callback=process_callback)
        dpg.add_spacer(height=10)
        dpg.add_text(tag="status_text", default_value="Status messages will appear here.", wrap=600)
    
    dpg.create_viewport(title="Excel Automation Agent", width=720, height=520)
    dpg.setup_dearpygui()
    dpg.show_viewport()
    dpg.start_dearpygui()
    dpg.destroy_context()

if __name__ == "__main__":
    main()
