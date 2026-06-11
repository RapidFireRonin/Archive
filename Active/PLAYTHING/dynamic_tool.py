import os

def tool_function(input_str):
    """
    Creates a folder on the current user's desktop.
    `input_str` is the folder name you want to create.
    """
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    folder_path = os.path.join(desktop, input_str.strip())

    if not input_str.strip():
        return "Error: Please provide a folder name."

    try:
        os.makedirs(folder_path, exist_ok=True)
        return f"Folder created on Desktop: {folder_path}"
    except Exception as e:
        return f"Error creating folder: {e}"