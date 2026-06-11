import subprocess
import json
import os
from PyQt5.QtCore import QThread, pyqtSignal
from dotenv import load_dotenv
import traceback

# Import from refactored modules
from agent_types import Agent, Runner, OpenAI
from agent_logic import build_agent
from tts_utils import initialize_tts
from tool_manager import load_custom_tools, available_tools
from constants import CUSTOM_TOOLS_FILE

load_dotenv()

# --- Agent Worker ---
class AgentWorker(QThread):
    """Worker thread for processing agent queries."""
    agent_response = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, query: str):
        super().__init__()
        self.query = query
        self.agent = None
        self.result = None

    def run(self):
        try:
            import asyncio
            # Create a new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            # Build the agent
            self.agent = build_agent()
            if self.agent is None:
                raise RuntimeError("Failed to build agent")

            # Run the query using the agent
            # Use run_sync since we're in a separate thread
            self.result = Runner.run_sync(self.agent, self.query)
            
            # Emit the response
            self.agent_response.emit(self.result.final_output)
        except Exception as e:
            error_msg = f"Agent processing error: {str(e)}"
            print(error_msg)
            print(traceback.format_exc())
            self.error_occurred.emit(error_msg)
        finally:
            # Clean up the event loop
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.stop()
            loop.close()

    def get_result(self):
        """Returns the result object if available."""
        return self.result


# --- PIP Install Worker ---
class PipInstallThread(QThread):
    """Handles pip install commands in a separate thread."""
    installation_complete = pyqtSignal(str, bool)  # Package name, success status

    def __init__(self, package_name, parent=None):
        super().__init__(parent)
        self.package_name = package_name

    def run(self):
        try:
            process = subprocess.Popen(
                ['pip', 'install', self.package_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            stdout, stderr = process.communicate()

            if process.returncode == 0:
                self.installation_complete.emit(self.package_name, True)
            else:
                self.installation_complete.emit(self.package_name, False)

        except Exception as e:
            self.installation_complete.emit(self.package_name, False)


# --- AI Tool Generator Worker ---
class AIToolGenerator(QThread):
    """Uses OpenAI to generate Python tool code based on a description."""
    tool_generated = pyqtSignal(str, str, str)  # name, description, code
    error_occurred = pyqtSignal(str)

    def __init__(self, tool_description, parent=None):
        super().__init__(parent)
        self.tool_description = tool_description
        try:
            self.client = OpenAI()
        except ImportError:
             self.client = None
             self.error_occurred.emit("OpenAI library not found. Please install it (`pip install openai`).")

    def run(self):
        if not self.client:
            return

        try:
            prompt = f"""
            Generate a Python function that can be used as a tool for an AI agent.
            The function should perform the following task: {self.tool_description}.

            The function MUST:
            1. Be decorated with `@function_tool`.
            2. Have a clear function name (snake_case).
            3. Include a concise docstring explaining what the tool does, its arguments, and what it returns.
            4. Have type hints for arguments and the return value.
            5. Include necessary imports WITHIN the function if they are not standard libraries.
            6. Return a string representation of the result.
            7. Be self-contained or rely only on standard libraries.

            Example format:
            ```python
            from agent_search import function_tool

            @function_tool
            def example_tool(param1: str, param2: int) -> str:
                \"\"\"This is an example tool.
                Args:
                    param1 (str): Description of first parameter.
                    param2 (int): Description of second parameter.
                Returns:
                    str: Description of the return value.
                \"\"\"
                try:
                    result = f"Processed {param1} and {param2}"
                    return result
                except Exception as e:
                    return f"Error in example_tool: {e}"
            ```

            Generate ONLY the Python code block for the tool based on the description: "{self.tool_description}"
            """

            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an expert Python developer creating tools for AI agents."},
                    {"role": "user", "content": prompt}
                ]
            )

            generated_code = response.choices[0].message.content.strip()
            code_block = generated_code.replace("```python", "").replace("```", "").strip()

            tool_name = "generated_tool"
            tool_description_from_code = "Generated tool"

            try:
                lines = code_block.split('\n')
                func_def_line = ""
                docstring_lines = []
                in_docstring = False

                for line in lines:
                    if line.strip().startswith("def "):
                        func_def_line = line
                        try:
                            tool_name = func_def_line.split("def ")[1].split("(")[0].strip()
                        except:
                            pass

                    if '"""' in line:
                        in_docstring = not in_docstring
                        if in_docstring:
                            docstring_lines.append(line.split('"""')[1])
                        else:
                             docstring_lines.append(line.split('"""')[0])
                             break
                    elif in_docstring:
                         docstring_lines.append(line)

                if docstring_lines:
                    tool_description_from_code = "\n".join(docstring_lines).strip()

            except Exception as parse_error:
                 print(f"Could not parse name/description from generated code: {parse_error}")

            self.tool_generated.emit(tool_name, tool_description_from_code, code_block)

        except ImportError:
             self.error_occurred.emit("OpenAI library not found. Please install it (`pip install openai`) and set the OPENAI_API_KEY environment variable.")
        except Exception as e:
            self.error_occurred.emit(f"Failed to generate tool: {e}")
