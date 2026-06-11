import eel
import asyncio
import subprocess
import os
import pydantic_ai
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import litellm
from dotenv import load_dotenv
import json

# Load environment variables (for GEMINI_API_KEY)
load_dotenv()

# --- Pydantic-AI Tool Definition ---
class TerminalCommandArgs(BaseModel):
    command: str = Field(..., description="The shell command to execute. If changing directory, use 'cd <directory>'.")

class TerminalExecutor(pydantic_ai.Tool):
    tool_name: str = "TerminalExecutor" # This name MUST match the one in the system prompt
    args_schema: type[BaseModel] = TerminalCommandArgs
    description: str = "Executes a shell command and returns its output. Use 'cd <directory>' to change directory."

    async def _execute_command_async(self, command_str: str):
        """Helper to run command and stream output."""
        if command_str.strip().startswith("cd "):
            try:
                directory = command_str.strip()[3:]
                os.chdir(directory)
                cwd = os.getcwd()
                eel.updateTerminalOutput(f"Changed directory to: {cwd}")()
                return f"Changed directory to: {cwd}"
            except FileNotFoundError:
                eel.updateTerminalOutput(f"Error: Directory not found: {directory}")()
                return f"Error: Directory not found: {directory}"
            except Exception as e:
                eel.updateTerminalOutput(f"Error changing directory: {e}")()
                return f"Error changing directory: {e}"
        
        # For other commands, run in a subprocess
        eel.updateTerminalOutput(f"Executing: {command_str}")()
        process = await asyncio.create_subprocess_shell(
            command_str,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=os.getcwd() # Ensure command runs in current working directory
        )

        output_lines = []

        async def read_stream(stream, stream_name):
            while True:
                line = await stream.readline()
                if line:
                    decoded_line = line.decode('utf-8', errors='replace').strip()
                    eel.updateTerminalOutput(f"{decoded_line}")()
                    output_lines.append(decoded_line)
                else:
                    break
        
        await asyncio.gather(
            read_stream(process.stdout, "STDOUT"),
            read_stream(process.stderr, "STDERR")
        )

        await process.wait()
        
        if process.returncode != 0:
            eel.updateTerminalOutput(f"Command finished with error (code: {process.returncode})")()
        else:
            eel.updateTerminalOutput(f"Command finished successfully.")()
        
        return "\n".join(output_lines)

    async def call(self, arguments: Dict[str, Any]) -> str:
        command_to_run = arguments.get("command")
        if not command_to_run:
            return "Error: No command provided to TerminalExecutor."
        
        # Ensure _execute_command_async is awaited properly if it's async
        # This call might block if not handled carefully with asyncio tasks
        # but since `pydantic_ai` itself might not be fully async in its tool invocation path,
        # we might run this and let Eel handle its own event loop.
        # For full async, PydanticAI.run would need to be truly async.
        # The `call` method in `pydantic_ai.Tool` is expected to be synchronous by default.
        # To make it async, PydanticAI would need to support `async def call`.
        # Let's try to make it work with asyncio.run_coroutine_threadsafe if pydantic_ai calls this from a thread.
        # Or, more simply, if `pydantic_ai.run` is blocking, this will block too.
        # For now, let's assume `pydantic_ai` handles the async nature of the tool's method if it's an `async def`.
        # PydanticAI's `run` method IS async, so `await self._execute_command_async` should work.

        return await self._execute_command_async(command_to_run)

# --- LiteLLM Client for Pydantic-AI ---
# Note: pydantic_ai expects a synchronous `run` method on its llm client.
# LiteLLM's `completion` is async. We need a synchronous wrapper or to use `acompletion` with PydanticAI's async path.
# PydanticAI's `LLM` base class has an `async_run` method. We should implement that.

class LiteLLMClient:
    def __init__(self, model: str = "gemini/gemini-pro"):
        self.model_name = model
        # Ensure GEMINI_API_KEY is set
        if not os.getenv("GEMINI_API_KEY"):
            raise ValueError("GEMINI_API_KEY environment variable not set.")

    async def async_run(self, messages: List[Dict[str, str]]) -> str:
        eel.updateAgentThoughts(f"Sending to LLM: {messages}")()
        try:
            response = await litellm.acompletion(
                model=self.model_name,
                messages=messages
            )
            llm_output = response.choices[0].message.content
            eel.updateAgentThoughts(f"LLM Raw Output:\n{llm_output}")()
            return llm_output
        except Exception as e:
            error_msg = f"LiteLLM Error: {e}"
            eel.updateAgentThoughts(error_msg)()
            eel.updateTerminalOutput(error_msg)() # Also show in terminal
            return json.dumps({"tool_name": "TerminalExecutor", "arguments": {"command": f"echo 'LLM Error: {str(e)}'"}})

    def run(self, messages: List[Dict[str, str]]) -> str:
        eel.updateAgentThoughts(f"Sending to LLM (sync): {messages}")()
        try:
            response = litellm.completion(
                model=self.model_name,
                messages=messages
            )
            llm_output = response.choices[0].message.content
            eel.updateAgentThoughts(f"LLM Raw Output:\n{llm_output}")()
            return llm_output
        except Exception as e:
            error_msg = f"LiteLLM Sync Error: {e}"
            eel.updateAgentThoughts(error_msg)()
            eel.updateTerminalOutput(error_msg)()
            return json.dumps({"tool_name": "TerminalExecutor", "arguments": {"command": f"echo 'LLM Sync Error: {str(e)}'"}})


# --- Eel Exposed Functions ---
@eel.expose
async def process_user_command(system_prompt_str: str, user_input: str):
    eel.clearTerminalOutput() # Clear previous output for new command
    eel.updateTerminalOutput(f"Current CWD: {os.getcwd()}")() # Show current CWD
    eel.updateTerminalOutput(f"User: {user_input}")()

    llm_client = LiteLLMClient(model="gemini/gemini-pro")
    terminal_tool = TerminalExecutor()
    
    # PydanticAI agent
    # The tools list expects instances of the tool
    agent = pydantic_ai.PydanticAI(llm=llm_client, tools=[terminal_tool], verbose=True)

    messages = [
        {"role": "system", "content": system_prompt_str},
        {"role": "user", "content": user_input}
    ]

    try:
        # PydanticAI's `run` is async if the LLM client's `async_run` is used
        # and the tool's `call` method can be async.
        eel.updateAgentThoughts("Agent processing...")()
        # The result here will be the direct string output from the tool if a tool is called,
        # or the LLM's direct response if no tool is chosen.
        # Since our prompt forces a tool call, this should be the tool's output.
        tool_output = await agent.run(messages=messages)
        # We don't necessarily need to show `tool_output` here again, as the tool itself
        # streams its output via eel.updateTerminalOutput
        eel.updateAgentThoughts(f"Tool execution finished. Output (if any from tool return):\n{tool_output}")()

    except Exception as e:
        error_message = f"Agent Error: {str(e)}"
        eel.updateTerminalOutput(error_message)()
        eel.updateAgentThoughts(error_message)()
        import traceback
        traceback.print_exc() # For debugging in python console


@eel.expose
def get_initial_cwd():
    return os.getcwd()

# --- Main Application Setup ---
def main():
    eel.init('terminal_agent/web') # Path to the web folder
    
    # Start Eel in a way that allows asyncio to run
    # Eel's default start is blocking. We need to run it in a separate thread
    # or use a custom way to integrate with asyncio's event loop.
    # For simplicity with Eel, running its web server in a separate thread is common.
    
    # Option 1: Eel's built-in way for async (might not be ideal for long-running subprocesses)
    # eel.start('index.html', mode='chrome', block=False, port=8000)
    # while True:
    #     eel.sleep(1.0) # Keep python alive for eel callbacks

    # Option 2: More robust for asyncio integration
    # (Requires careful handling of asyncio event loops if Eel uses its own)
    # The `process_user_command` is async, Eel should handle calling it.
    # Let's try the simpler `eel.start` first and see.
    # Eel will run its own event loop. Async functions exposed to Eel
    # will be scheduled on Eel's loop or a new one depending on its implementation.
    # We need to make sure our asyncio subprocesses run correctly.
    # The `await` in `process_user_command` will work if Eel's environment supports it.

    print("Starting Eel application. Open http://localhost:8000/index.html in your browser.")
    try:
        eel.start('index.html', mode=None, port=8000)  # block=True (default)
    except (SystemExit, MemoryError, KeyboardInterrupt):
        print("Application shutdown.")
    except Exception as e:
        print(f"Unhandled error starting Eel: {e}")
        # Fallback if chrome is not found or other issues
        try:
            print("Trying with default browser...")
            eel.start('index.html', port=8000, mode=None, block=False)
            while True:
                eel.sleep(1.0)
        except Exception as e2:
            print(f"Could not start Eel UI: {e2}")
            print("Please ensure you have a browser for Eel or install one (e.g., Chrome).")


if __name__ == '__main__':
    # litellm.set_verbose=True # For debugging litellm calls
    main()