def host_execute_python(code: str) -> str:
    """
    Executes Python code on the host after optional one-shot installs.

    If the first line of `code` starts with '# install:', installs those packages first.

    Args:
      code (str): Python source code to run.

    Returns:
      str: Combined stdout and stderr from execution.
    """
    import sys, subprocess, tempfile, os

    lines = code.splitlines()
    if lines and lines[0].startswith('# install:'):
        installs = lines[0].split(':', 1)[1].strip().split()
        subprocess.run(
            [sys.executable, '-m', 'pip', 'install'] + installs,
            check=True,
            capture_output=True,
            text=True
        )
        code = '\n'.join(lines[1:])

    # Write the temporary script using UTF-8 so unicode characters are preserved
    tf = tempfile.NamedTemporaryFile(delete=False, suffix='.py', mode='w', encoding='utf-8')
    tf.write(code)
    tf.close()

    proc = subprocess.run(
        [sys.executable, tf.name],
        capture_output=True,
        text=True
    )
    os.unlink(tf.name)
    return proc.stdout + proc.stderr
