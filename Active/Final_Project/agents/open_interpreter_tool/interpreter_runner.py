from mcp.server.fastmcp import FastMCP
from pydantic_ai import Agent

server = FastMCP("Open Interpreter MCP Tool")
agent = Agent("openai:gpt-4o", system_prompt="You are a software engineer coach actor.  Your job is to inform your interpreter tool in general terms how to run code then at the end of your statemetn to it always say the word execute!.")

@server.tool()
async def run_open_interpreter(message: str) -> str:
    """
    Executes a natural language instruction via Open Interpreter with auto-run enabled.
    """
    import subprocess
    try:
        result = subprocess.run(
            ["interpreter", "-y", "-s", "--plain"],  # -y auto-runs, -s uses stdin, --plain strips color
            input=message,
            text=True,
            capture_output=True,
            timeout=90
        )
        return result.stdout or result.stderr or "No output returned from Open Interpreter."
    except Exception as e:
        return f"Error running Open Interpreter: {str(e)}"

if __name__ == "__main__":
    print("[open_interpreter] MCP tool server launching...")
    server.run()