# client_1.py
import asyncio, shutil, sys
from pydantic_ai import Agent
from pydantic_ai.mcp import MCPServerStdio

# Locate the Python executable in your venv
python_exe = shutil.which("python") or sys.executable

# Configure the stdio transport to launch our server
stdio_server = MCPServerStdio(
    command=python_exe,
    args=["mcp_server.py", "stdio"],
)

# Create an Agent that knows about our MCP server
agent = Agent(
    "openai:gpt-4o",
    mcp_servers=[stdio_server],
    system_prompt="You are a dispatcher: decide if you should call the poet tool, then emit its output."
)

async def main():
    async with agent.run_mcp_servers():
        result = await agent.run("Compose a poem about socks for a gift card.")
    print("\n🎉 Final Output:\n")
    print(result.output)

if __name__ == "__main__":
    asyncio.run(main())
