"""
Project Manager Plugin

This plugin provides a full framework for managing Python virtual environments
and Git repositories. It supports the following functions:

Virtual Environment Management:
  • venv_create: Create a new virtual environment with a specified Python version and an optional requirements file.
     Example: "projmanager venv_create myproject-env 3.9 requirements.txt"
  • venv_switch: Mark an existing virtual environment as active for the current project (by writing a config file).
     Example: "projmanager venv_switch data-science-env"
  • venv_inspect: Display details of the current virtual environment (Python version and installed packages).
     Example: "projmanager venv_inspect"
  • venv_update: Update or install dependencies in the current virtual environment from a requirements file.
     Example: "projmanager venv_update requirements.txt"
  • venv_export: Export the current virtual environment's packages to a requirements file.
     Example: "projmanager venv_export requirements.txt"

Repository Management:
  • repo_init: Initialize a new Git repository in a given directory with an initial commit and common files.
     Example: "projmanager repo_init /path/to/repo flask"
  • repo_template: Scaffold a new repository using a predefined template.
     Example: "projmanager repo_template data-science /path/to/new_project"
  • repo_clone: Clone an existing repository from a URL and set up a virtual environment from its requirements.
     Example: "projmanager repo_clone https://github.com/user/repo.git /path/to/clone requirements.txt"
"""

PLUGIN_NAME = "projmanager"
PLUGIN_DESCRIPTION = (
    "Project Manager Plugin\n\n"
    "This plugin provides a full framework for managing Python virtual environments "
    "and Git repositories. It supports the following functions:\n\n"
    "Virtual Environment Management:\n"
    "  • venv_create: Create a new virtual environment with a specified Python version and an optional requirements file.\n"
    "     Example: 'projmanager venv_create myproject-env 3.9 requirements.txt'\n"
    "  • venv_switch: Mark an existing virtual environment as active for the current project (by writing a config file).\n"
    "     Example: 'projmanager venv_switch data-science-env'\n"
    "  • venv_inspect: Display details of the current virtual environment (Python version and installed packages).\n"
    "     Example: 'projmanager venv_inspect'\n"
    "  • venv_update: Update or install dependencies in the current virtual environment from a requirements file.\n"
    "     Example: 'projmanager venv_update requirements.txt'\n"
    "  • venv_export: Export the current virtual environment's packages to a requirements file.\n"
    "     Example: 'projmanager venv_export requirements.txt'\n\n"
    "Repository Management:\n"
    "  • repo_init: Initialize a new Git repository in a given directory with an initial commit and common files.\n"
    "     Example: 'projmanager repo_init /path/to/repo flask'\n"
    "  • repo_template: Scaffold a new repository using a predefined template.\n"
    "     Example: 'projmanager repo_template data-science /path/to/new_project'\n"
    "  • repo_clone: Clone an existing repository from a URL and set up a virtual environment from its requirements.\n"
    "     Example: 'projmanager repo_clone https://github.com/user/repo.git /path/to/clone requirements.txt'\n"
)

import sys, os, subprocess, shutil

# ================================
# Virtual Environment Functions
# ================================

def venv_create(env_name, python_version, requirements_file=None):
    """
    Create a new virtual environment named env_name using the specified Python version.
    Optionally, install packages from requirements_file.
    """
    # Determine the python executable to use.
    py_exe = f"python{python_version}" if python_version else sys.executable
    try:
        result = subprocess.run([py_exe, "-m", "venv", env_name],
                                capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error creating venv: {result.stderr}"
        msg = f"Virtual environment '{env_name}' created successfully using Python {python_version}."
        # Install dependencies from the requirements file if provided.
        if requirements_file and os.path.exists(requirements_file):
            pip_path = os.path.join(env_name, "Scripts", "pip.exe") if os.name == "nt" else os.path.join(env_name, "bin", "pip")
            install_result = subprocess.run([pip_path, "install", "-r", requirements_file],
                                            capture_output=True, text=True)
            if install_result.returncode != 0:
                return msg + f"\nVenv created, but error installing requirements: {install_result.stderr}"
            msg += f"\nPackages installed from {requirements_file}."
        return msg
    except Exception as e:
        return f"Exception in venv_create: {e}"

def venv_switch(env_name):
    """
    Switch to a virtual environment by verifying its existence and writing its name
    to a config file (active_venv.txt) for later reference.
    """
    if os.path.isdir(env_name):
        try:
            with open("active_venv.txt", "w", encoding="utf-8") as f:
                f.write(env_name)
            return f"Virtual environment switched to '{env_name}'. Please activate it manually in your terminal."
        except Exception as e:
            return f"Error switching virtual environment: {e}"
    else:
        return f"Virtual environment '{env_name}' not found."

def venv_inspect():
    """
    Display details of the current virtual environment.
    Uses sys.executable and pip freeze to list installed packages.
    """
    try:
        python_version = sys.version
        result = subprocess.run([sys.executable, "-m", "pip", "freeze"],
                                capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error fetching package list: {result.stderr}"
        packages = result.stdout.strip()
        return f"Python Version:\n{python_version}\n\nInstalled Packages:\n{packages}"
    except Exception as e:
        return f"Exception in venv_inspect: {e}"

def venv_update(requirements_file):
    """
    Update or install packages in the current virtual environment from a requirements file.
    """
    if not os.path.exists(requirements_file):
        return f"Requirements file '{requirements_file}' not found."
    try:
        result = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "-r", requirements_file],
                                capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error updating dependencies: {result.stderr}"
        return f"Dependencies updated successfully from {requirements_file}."
    except Exception as e:
        return f"Exception in venv_update: {e}"

def venv_export(output_file):
    """
    Export the current virtual environment's installed packages to a requirements file.
    """
    try:
        result = subprocess.run([sys.executable, "-m", "pip", "freeze"],
                                capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error exporting dependencies: {result.stderr}"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(result.stdout)
        return f"Dependencies exported to {output_file}."
    except Exception as e:
        return f"Exception in venv_export: {e}"

# ================================
# Repository Management Functions
# ================================

def repo_init(directory, project_type="python"):
    """
    Initialize a new Git repository in the specified directory.
    Automatically adds a README.md, a .gitignore (based on project_type), and a LICENSE file (MIT).
    """
    try:
        if not os.path.exists(directory):
            os.makedirs(directory)
        cwd = os.getcwd()
        os.chdir(directory)
        subprocess.run(["git", "init"], capture_output=True, text=True)
        with open("README.md", "w", encoding="utf-8") as f:
            f.write(f"# {os.path.basename(directory)}\n\nInitialized by projectmanager plugin.\n")
        gitignore_content = ""
        if project_type.lower() == "python":
            gitignore_content = """__pycache__/
*.py[cod]
env/
venv/
*.egg-info/
dist/
build/
"""
        elif project_type.lower() == "flask":
            gitignore_content = """instance/
.webassets-cache
*.py[cod]
env/
venv/
"""
        with open(".gitignore", "w", encoding="utf-8") as f:
            f.write(gitignore_content)
        license_text = """MIT License

Copyright (c) [YEAR] [OWNER]

Permission is hereby granted, free of charge, to any person obtaining a copy...
"""
        with open("LICENSE", "w", encoding="utf-8") as f:
            f.write(license_text)
        subprocess.run(["git", "add", "."], capture_output=True, text=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], capture_output=True, text=True)
        os.chdir(cwd)
        return f"Repository initialized at '{directory}' with project type '{project_type}'."
    except Exception as e:
        return f"Error in repo_init: {e}"

def repo_template(template_name, directory):
    """
    Scaffold a new repository in the specified directory using a basic template.
    For example, a 'data-science' template creates subdirectories for data, notebooks, scripts, and reports.
    """
    try:
        if not os.path.exists(directory):
            os.makedirs(directory)
        if template_name.lower() == "data-science":
            subdirs = ["data", "notebooks", "scripts", "reports"]
            for sub in subdirs:
                os.makedirs(os.path.join(directory, sub), exist_ok=True)
            with open(os.path.join(directory, "README.md"), "w", encoding="utf-8") as f:
                f.write(f"# Data Science Project: {os.path.basename(directory)}\n\nScaffolded by projectmanager plugin.\n")
        else:
            with open(os.path.join(directory, "README.md"), "w", encoding="utf-8") as f:
                f.write(f"# {os.path.basename(directory)}\n\nProject scaffolded by projectmanager plugin.\n")
        return f"Template '{template_name}' applied to '{directory}'."
    except Exception as e:
        return f"Error in repo_template: {e}"

def repo_clone(repo_url, directory, requirements_file=None):
    """
    Clone an existing repository from repo_url into directory.
    If a requirements file is provided, create a virtual environment in the repo and install dependencies.
    """
    try:
        cwd = os.getcwd()
        result = subprocess.run(["git", "clone", repo_url, directory],
                                capture_output=True, text=True)
        if result.returncode != 0:
            return f"Error cloning repository: {result.stderr}"
        os.chdir(directory)
        if requirements_file and os.path.exists(requirements_file):
            venv_path = os.path.join(directory, "venv")
            venv_result = subprocess.run([sys.executable, "-m", "venv", venv_path],
                                         capture_output=True, text=True)
            if venv_result.returncode != 0:
                return f"Error creating virtual environment: {venv_result.stderr}"
            pip_path = os.path.join(venv_path, "Scripts", "pip.exe") if os.name == "nt" else os.path.join(venv_path, "bin", "pip")
            install_result = subprocess.run([pip_path, "install", "-r", requirements_file],
                                            capture_output=True, text=True)
            if install_result.returncode != 0:
                return f"Error installing dependencies: {install_result.stderr}"
        os.chdir(cwd)
        return f"Repository cloned into '{directory}' with virtual environment setup (if applicable)."
    except Exception as e:
        return f"Error in repo_clone: {e}"

# ================================
# Main Dispatcher (run function)
# ================================

def run(interpreter, args):
    """
    Dispatch the requested subcommand.
    
    Plugin Description:
    {desc}
    
    Available subcommands:
      venv_create: Create a new virtual environment with a specified Python version and optional requirements file.
      venv_switch: Mark an existing virtual environment as active for the current project.
      venv_inspect: Display details of the current virtual environment.
      venv_update: Update/install dependencies in the current virtual environment from a requirements file.
      venv_export: Export the current virtual environment's packages to a requirements file.
      repo_init: Initialize a new Git repository with an initial commit and common files.
      repo_template: Scaffold a new repository using a predefined template.
      repo_clone: Clone an existing repository from a URL and set up a virtual environment with its dependencies.
      
    Usage Examples:
      "projmanager venv_create myproject-env 3.9 requirements.txt"
      "projmanager repo_init /path/to/repo flask"
    """.format(desc=PLUGIN_DESCRIPTION)
    
    if not args:
        return ("No command provided.\n" + run.__doc__)
    
    command = args[0].lower()
    params = args[1:]
    
    if command == "venv_create":
        if len(params) < 2:
            return "Usage: venv_create <env_name> <python_version> [requirements_file]"
        env_name = params[0]
        python_version = params[1]
        req_file = params[2] if len(params) >= 3 else None
        return venv_create(env_name, python_version, req_file)
    
    elif command == "venv_switch":
        if not params:
            return "Usage: venv_switch <env_name>"
        return venv_switch(params[0])
    
    elif command == "venv_inspect":
        return venv_inspect()
    
    elif command == "venv_update":
        if not params:
            return "Usage: venv_update <requirements_file>"
        return venv_update(params[0])
    
    elif command == "venv_export":
        if not params:
            return "Usage: venv_export <output_file>"
        return venv_export(params[0])
    
    elif command == "repo_init":
        if not params:
            return "Usage: repo_init <directory> [project_type]"
        directory = params[0]
        project_type = params[1] if len(params) >= 2 else "python"
        return repo_init(directory, project_type)
    
    elif command == "repo_template":
        if len(params) < 2:
            return "Usage: repo_template <template_name> <directory>"
        return repo_template(params[0], params[1])
    
    elif command == "repo_clone":
        if len(params) < 2:
            return "Usage: repo_clone <repo_url> <directory> [requirements_file]"
        repo_url = params[0]
        directory = params[1]
        req_file = params[2] if len(params) >= 3 else None
        return repo_clone(repo_url, directory, req_file)
    
    else:
        return ("Unknown command: " + command +
                ". Available commands: venv_create, venv_switch, venv_inspect, venv_update, "
                "venv_export, repo_init, repo_template, repo_clone")
