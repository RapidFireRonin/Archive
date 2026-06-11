import os
import sys
import traceback
import eel
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Union
from pydantic_ai import Agent, RunContext
from pydantic_ai.common_tools.duckduckgo import duckduckgo_search_tool
from interpreter import interpreter
from openai.types.responses import WebSearchToolParam
from pydantic_ai.models.openai import OpenAIResponsesModel, OpenAIResponsesModelSettings

# ─── Load environment ───────────────────────────────────────────────────────────
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("ERROR: OPENAI_API_KEY not set."); sys.exit(1)

# ─── Configure OpenInterpreter ─────────────────────────────────────────────────
interpreter.auto_run  = True
interpreter.llm.model = "gpt-4o"

# ─── Define I/O schema for code_exec ────────────────────────────────────────────
class CodeExec(BaseModel):
    code: str

# ─── System prompt ──────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """
You have two tools YOU MUST USE THE TOOLS TO ANSWER THE USER'S REQUEST DO NOT SIMPLY ANSWER THE QUESTION WITHOUT A TOOL CALL:
  • duckduckgo_search(query: str) → str
  • code_exec({"code": str}) → {"result": str}
IF THE REQUEST IS LITERALLY AT ALL POSSIBLE USING PYTHON THEN USE PYTHON TO SOLVE IT.
When the user requests Python execution, respond *only* with a JSON matching CodeExec:
{"code": "<their Python code here>"}
No extra text.
"""

# ─── Instantiate Agent ─────────────────────────────────────────────────────────
model_settings = OpenAIResponsesModelSettings(
    openai_builtin_tools=[WebSearchToolParam(type="web_search_preview")]
)
agent1: Agent[Union[CodeExec, str], Union[dict, str]] = Agent(
    name="orchestrator",
    model=OpenAIResponsesModel("gpt-4o"),
    model_settings=model_settings,
    api_key=OPENAI_API_KEY,
    tools=[duckduckgo_search_tool()],      # built-in search tool
    output_type=CodeExec,                  # enforce input schema
    strict_tools=True,                     # reject non-JSON responses
    system_prompt=SYSTEM_PROMPT,
)
agent1.auto_execute_tools = True

# ─── Register code_exec via decorator ─────────────────────────────────────────
@agent1.tool(name="code_exec")
def code_exec(
    ctx: RunContext,
    args: CodeExec
) -> dict:
    """
    Executes Python via OpenInterpreter and returns {"result": str}.
    """
    prompt = f"```python\n{args.code}\n```"
    try:
        out = interpreter.chat(prompt, display=True, stream=False)
    except Exception:
        out = traceback.format_exc()
    return {"result": out}

# ─── Eel web setup ─────────────────────────────────────────────────────────────
eel.init("web")
message_history = []

@eel.expose
def process_input(user_input: str) -> str:
    global message_history
    print("User input:", user_input)
    try:
        result = agent1.run_sync(user_input, message_history=message_history)
        message_history.extend(result.new_messages())
        # If code_exec ran, its returned dict is in result.output
        if isinstance(result.output, dict) and "result" in result.output:
            return result.output["result"].strip()
        return str(result.output)
    except Exception as e:
        traceback.print_exc()
        return f"Error: {e}"

# ─── Launch the UI ──────────────────────────────────────────────────────────────
eel.start("index.html", size=(700, 600))
