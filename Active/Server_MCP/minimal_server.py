from fastmcp import FastMCP

mcp = FastMCP("Minimal Test")

@mcp.tool()
def ping() -> str:
    return "pong"

if __name__ == "__main__":
    mcp.run()