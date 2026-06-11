def shell(cmd: str) -> str:
    """
    Safely installs Python packages via pip.

    Only 'pip install <package>' is permitted.

    Args:
      cmd (str): The pip install command.

    Returns:
      str: The stdout or stderr of the pip install.
    """
    import sys, subprocess
    parts = cmd.strip().split()
    if len(parts) < 3 or parts[0] != 'pip' or parts[1] != 'install':
        return "Error: only 'pip install <package>' commands are permitted."
    proc = subprocess.run(
        [sys.executable, '-m', 'pip', 'install'] + parts[2:],
        capture_output=True,
        text=True
    )
    return proc.stdout or proc.stderr
