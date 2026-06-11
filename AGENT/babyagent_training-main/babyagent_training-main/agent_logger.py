import logging
import os
import traceback
import functools
import datetime
from pathlib import Path
from logging.handlers import RotatingFileHandler

# --- Configuration ---
# Create a 'logs' folder in the same directory as the script
LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "agent.log"

# Setup Standard Logging
logger = logging.getLogger("PCAgent")
logger.setLevel(logging.DEBUG)

# File Handler: Keeps up to 5 files of 1MB each before rotating
file_handler = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=5)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - [%(name)s] %(message)s')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

def log_info(msg: str):
    """Log a standard informational message."""
    logger.info(msg)

def log_warn(msg: str):
    """Log a warning message."""
    logger.warning(msg)

def log_error(msg: str, exc: Exception = None):
    """Logs an error and a full stack trace if an exception is provided."""
    if exc:
        err_detail = traceback.format_exc()
        logger.error(f"{msg}\n{err_detail}")
    else:
        logger.error(msg)

def tool_monitor(func):
    """
    A decorator to wrap Agent Tools. 
    
    1. It logs inputs/outputs to the log file.
    2. It catches crashes in background scripts and returns them as a string to the AI.
    3. @functools.wraps(func) is CRITICAL: it ensures the function keeps its original
       name (e.g., 'web_search') so that Pydantic-AI doesn't see a name conflict.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        tool_name = func.__name__
        arg_str = f"args={args} kwargs={kwargs}"
        log_info(f"🔧 CALLING TOOL [{tool_name}] | {arg_str}")
        
        try:
            result = func(*args, **kwargs)
            log_info(f"✅ TOOL SUCCESS [{tool_name}]")
            return result
        except Exception as e:
            err_msg = f"❌ TOOL ERROR [{tool_name}]: {str(e)}"
            # Log the full stack trace for the developer
            log_error(err_msg, e)
            # Return a helpful string to the LLM so it can try to fix the error
            return f"Error executing {tool_name}: {str(e)}"
    return wrapper

def get_last_logs(lines=20) -> str:
    """
    Reads the last N lines of the log file.
    The 'lines' parameter is cast to int because LLMs often send numbers as strings.
    """
    try:
        # Cast to int to prevent list slice errors if the LLM sends a string
        n = int(lines) 
        
        if not LOG_FILE.exists():
            return "No log file found."
            
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            content = f.readlines()
            # Return the last N lines requested
            return "".join(content[-n:])
            
    except Exception as e:
        log_error("Failed to read logs via check_system_logs", e)
        return f"Failed to read logs: {str(e)}"