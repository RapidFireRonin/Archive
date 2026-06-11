import tkinter as tk
from tkinter import ttk, scrolledtext
import os
import subprocess
import sys

def install_package(package_name):
    """Install a package if it's not already installed."""
    try:
        __import__(package_name)
        print(f"{package_name} is already installed.")
    except ImportError:
        print(f"Installing {package_name}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package_name])
        print(f"{package_name} installed successfully.")

# Check and install required packages (tkinter is built-in, so no need to install)
# For this script, we only need tkinter which comes with Python

def get_directory_contents():
    """Get the contents of the current directory."""
    current_dir = os.getcwd()
    
    try:
        # Get list of files and directories
        items = os.listdir(current_dir)
        
        # Sort items (directories first, then files)
        dirs = sorted([item for item in items if os.path.isdir(item)])
        files = sorted([item for item in items if os.path.isfile(item)])
        
        return current_dir, dirs, files
    except Exception as e:
        return current_dir, [], [f"Error: {str(e)}"]

def create_gui():
    """Create and display the GUI window."""
    # Create main window
    root = tk.Tk()
    root.title("Directory Contents Viewer")
    root.geometry("700x500")
    
    # Get directory contents
    current_dir, dirs, files = get_directory_contents()
    
    # Create frame for current directory label
    dir_frame = tk.Frame(root, bg="#2c3e50", padx=10, pady=10)
    dir_frame.pack(fill=tk.X)
    
    # Current directory label
    dir_label = tk.Label(
        dir_frame, 
        text=f"Current Directory: {current_dir}",
        font=("Arial", 10, "bold"),
        bg="#2c3e50",
        fg="white",
        wraplength=680,
        justify=tk.LEFT
    )
    dir_label.pack(anchor=tk.W)
    
    # Create notebook for tabs
    notebook = ttk.Notebook(root)
    notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    # Create frame for all items
    all_frame = tk.Frame(notebook)
    notebook.add(all_frame, text=f"All Items ({len(dirs) + len(files)})")
    
    # Create scrolled text widget for all items
    all_text = scrolledtext.ScrolledText(
        all_frame,
        wrap=tk.WORD,
        width=80,
        height=20,
        font=("Consolas", 10)
    )
    all_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    # Add directories
    if dirs:
        all_text.insert(tk.END, "DIRECTORIES:\n", "header")
        all_text.tag_config("header", font=("Arial", 10, "bold"), foreground="blue")
        all_text.insert(tk.END, "-" * 70 + "\n")
        for directory in dirs:
            all_text.insert(tk.END, f"📁 {directory}\n", "dir")
        all_text.tag_config("dir", foreground="#2980b9")
        all_text.insert(tk.END, "\n")
    
    # Add files
    if files:
        all_text.insert(tk.END, "FILES:\n", "header")
        all_text.insert(tk.END, "-" * 70 + "\n")
        for file in files:
            file_size = os.path.getsize(file) if os.path.isfile(file) else 0
            size_str = format_size(file_size)
            all_text.insert(tk.END, f"📄 {file} ({size_str})\n", "file")
        all_text.tag_config("file", foreground="#27ae60")
    
    all_text.config(state=tk.DISABLED)
    
    # Create frame for directories only
    dirs_frame = tk.Frame(notebook)
    notebook.add(dirs_frame, text=f"Directories ({len(dirs)})")
    
    dirs_text = scrolledtext.ScrolledText(
        dirs_frame,
        wrap=tk.WORD,
        width=80,
        height=20,
        font=("Consolas", 10)
    )
    dirs_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    for directory in dirs:
        dirs_text.insert(tk.END, f"📁 {directory}\n")
    
    dirs_text.config(state=tk.DISABLED)
    
    # Create frame for files only
    files_frame = tk.Frame(notebook)
    notebook.add(files_frame, text=f"Files ({len(files)})")
    
    files_text = scrolledtext.ScrolledText(
        files_frame,
        wrap=tk.WORD,
        width=80,
        height=20,
        font=("Consolas", 10)
    )
    files_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    for file in files:
        file_size = os.path.getsize(file) if os.path.isfile(file) else 0
        size_str = format_size(file_size)
        files_text.insert(tk.END, f"📄 {file} ({size_str})\n")
    
    files_text.config(state=tk.DISABLED)
    
    # Status bar
    status_bar = tk.Label(
        root,
        text=f"Total: {len(dirs)} directories, {len(files)} files",
        bd=1,
        relief=tk.SUNKEN,
        anchor=tk.W,
        bg="#ecf0f1",
        padx=10
    )
    status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    # Center window on screen
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')
    
    # Run the GUI
    root.mainloop()

def format_size(size):
    """Format file size in human-readable format."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"

if __name__ == "__main__":
    print("Starting Directory Contents Viewer...")
    print("=" * 70)
    
    # Display current directory in console
    current_dir = os.getcwd()
    print(f"Current Directory: {current_dir}")
    print("=" * 70)
    
    # Create and show GUI
    create_gui()