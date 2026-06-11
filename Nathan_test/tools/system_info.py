"""
tools/system_info.py — Returns basic system info. Good for testing tool loading.
"""

TOOL_NAME   = "system_info"
TOOL_DESC   = "Returns basic system information: CPU, RAM, disk usage, and uptime."
TOOL_PARAMS = {}

def execute(args: dict) -> str:
    try:
        import platform, subprocess
        lines = []

        # OS
        lines.append(f"OS: {platform.system()} {platform.release()} ({platform.version()})")

        # CPU + RAM via PowerShell
        ps = lambda cmd: subprocess.run(
            ["powershell", "-Command", cmd],
            capture_output=True, text=True, timeout=5
        ).stdout.strip()

        cpu   = ps("(Get-CimInstance Win32_Processor).Name")
        ram   = ps("(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory")
        avail = ps("(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory")
        disk  = ps("(Get-PSDrive C).Used")
        free  = ps("(Get-PSDrive C).Free")
        up    = ps("(Get-Date) - (gcim Win32_OperatingSystem).LastBootUpTime | Select -Exp TotalHours")

        if cpu:   lines.append(f"CPU: {cpu}")
        if ram:
            total_gb = int(ram) / 1024**3
            avail_gb = int(avail) * 1024 / 1024**3 if avail else 0
            lines.append(f"RAM: {total_gb:.1f} GB total, {avail_gb:.1f} GB free")
        if disk and free:
            used_gb = int(disk) / 1024**3
            free_gb = int(free) / 1024**3
            lines.append(f"Disk C: {used_gb:.1f} GB used, {free_gb:.1f} GB free")
        if up:
            lines.append(f"Uptime: {float(up.strip()):.1f} hours")

        return "\n".join(lines)

    except Exception as e:
        return f"Error getting system info: {e}"