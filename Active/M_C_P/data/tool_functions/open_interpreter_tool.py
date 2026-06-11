from agents import function_tool
import sys
import traceback

try:
    from interpreter import OpenInterpreter
except ImportError:
    OpenInterpreter = None
    print("[Interpreter Tool] ERROR: open-interpreter is not installed. Run: pip install open-interpreter")


@function_tool
def open_interpreter_tool(task: str) -> str:
    """
    Executes a task using OpenInterpreter and returns a confirmation message.
    Automatically approves execution by setting auto_run=True on the instance.
    """
    if not OpenInterpreter:
        return "Error: open-interpreter is not installed."

    try:
        print(f"[Interpreter Tool] Chatting with OpenInterpreter: {task}")
        
        # ✅ Correct way to bypass approval prompts
        oi = OpenInterpreter(auto_run=True)
        oi.chat(task)

        print("[Interpreter Tool] Chat complete.")
        return f"Interpreter executed: {task}"
    except Exception as e:
        print(f"[Interpreter Tool] Execution error: {e}", file=sys.stderr)
        traceback.print_exc()
        return f"Interpreter execution failed: {e}"
