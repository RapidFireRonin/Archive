# Standard Library Imports
import os
import json

# --- Constants ---
CUSTOM_TOOLS_FILE = "custom_tools.json"
TTS_SAMPLE_RATE = 24000 # Sample rate for Kokoro TTS output

# Full list of Kokoro voices
KOKORO_VOICES = [
    # American English female voices
    "af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", "af_kore", "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky",
    # American English male voices
    "am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck", "am_santa",
    # British English voices
    "bf_alice", "bf_emma", "bf_isabella", "bf_lily", "bm_daniel", "bm_fable", "bm_george", "bm_lewis",
    # Japanese voices
    "jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo",
    # Mandarin Chinese voices
    "zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi", "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang",
    # Spanish voices
    "ef_dora", "em_alex", "em_santa",
    # French voice
    "ff_siwis",
    # Hindi voices
    "hf_alpha", "hf_beta", "hm_omega", "hm_psi",
    # Italian voices
    "if_sara", "im_nicola",
    # Brazilian Portuguese voices
    "pf_dora", "pm_alex", "pm_santa",
]

# Default tool definitions to be stored in the JSON file if it is empty.
DEFAULT_TOOLS = [
    {
        "code": (
            "def run_interpreter_task(task: str) -> str:\n"
            "    \"\"\"Executes a task using interpreter.chat.\"\"\"\n"
            "    try:\n"
            "        from interpreter import interpreter\n"
            "        # Ensure interpreter settings if needed\n"
            "        # interpreter.auto_run = True \n"
            "        # interpreter.model = 'gpt-4' # Example setting\n"
            "        print(f'Interpreter running task: {task}')\n"
            "        result = interpreter.chat(task)\n"
            "        # Process result if it's complex\n"
            "        output = str(result)\n"
            "        print(f'Interpreter result: {output}')\n"
            "    except ImportError:\n"
            "        output = f\"Simulated interpreter (not installed): Executed task '{task}'\"\n"
            "    except Exception as e:\n"
            "        output = f'Interpreter task failed: {str(e)}'\n"
            "    return output"
        ),
        "func_name": "run_interpreter_task",
        "name": "InterpreterTool",
        "description": "Runs Python code or shell commands via the 'interpreter' library.",
        "enabled": True
    },
    {
        "code": (
            "import asyncio\n\n"
            "def run_browser_task(task: str) -> str:\n"
            "    \"\"\"Executes a browsing task using browser_use Agent.\"\"\"\n"
            "    try:\n"
            "        from langchain_openai import ChatOpenAI\n"
            "        from browser_use import Agent as BrowserAgent # Make sure browser_use is importable\n"
            "        print(f'Browser running task: {task}')\n"
            "        # Use asyncio.run() correctly if needed, or integrate with existing loop if possible\n"
            "        result = asyncio.run(BrowserAgent(task=task, llm=ChatOpenAI(model='gpt-4o')).run())\n"
            "        output = str(result)\n"
            "        print(f'Browser result: {output}')\n"
            "    except ImportError as e:\n"
            "        output = f\"Simulated browser (Import Error: {e}): Would execute task '{task}'\"\n"
            "    except Exception as e:\n"
            "        output = f'Browser task failed: {str(e)}'\n"
            "    return output"
        ),
        "func_name": "run_browser_task",
        "name": "BrowserTool",
        "description": "Performs web browsing tasks (searching, summarizing pages) via browser_use.",
        "enabled": True
    }
]
DEFAULT_TOOL_NAMES = [tool["name"] for tool in DEFAULT_TOOLS]

# Global state placeholder for available tools (managed by tool_manager)
# This avoids circular dependencies if tool_manager needs to import constants
# and ui needs to import tool_manager AND constants.
# tool_manager will populate this.
available_tools = []
