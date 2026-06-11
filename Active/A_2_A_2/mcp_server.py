# mcp_server.py
import sys
from mcp.server.fastmcp import FastMCP
from pydantic_ai import Agent

# 1. Create the MCP server
server = FastMCP("PydanticAI Server")

# 2. Embed a PydanticAI Agent inside a tool
server_agent = Agent(
    "openai:gpt-4o", 
    system_prompt="You are a helpful assistant that always replies in rhyme."
)

@server.tool()
async def poet(theme: str) -> str:
    """Generate a short poem about the given theme."""
    resp = await server_agent.run(f"Write a four‑line poem about {theme}.")
    return resp.output

if __name__ == "__main__":
    # default transport is 'stdio'
    transport = sys.argv[1] if len(sys.argv) > 1 else "stdio"
    print(f"[Server] Listening on {transport!r}", file=sys.stderr)
    server.run(transport)
