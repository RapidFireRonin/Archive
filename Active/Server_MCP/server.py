from mcp.server.fastmcp import FastMCP, Context
from contextlib import asynccontextmanager
from dataclasses import dataclass
from dotenv import load_dotenv
import asyncio
import json
import os

# Import or define your client here (e.g., Memory, OpenInterpreter, etc.)
# from utils import get_mem0_client

def get_mem0_client():
    # TODO: Replace this with your actual Mem0 or Open Interpreter client
    class DummyMemory:
        def add(self, messages, user_id=None):
            print(f"[DummyMemory] add: {messages} for user {user_id}")
        def get_all(self, user_id=None):
            return ["Memory 1", "Memory 2"]
        def search(self, query, user_id=None, limit=3):
            return [f"Result for '{query}' #{i+1}" for i in range(limit)]
    return DummyMemory()

load_dotenv()

DEFAULT_USER_ID = "user"

@dataclass
class Mem0Context:
    """Context for the Mem0 MCP server."""
    mem0_client: object

@asynccontextmanager
async def mem0_lifespan(server: FastMCP):
    mem0_client = get_mem0_client()
    try:
        yield Mem0Context(mem0_client=mem0_client)
    finally:
        pass

mcp = FastMCP(
    "mcp-mem0",
    description="MCP server for long term memory storage and retrieval with Mem0",
    lifespan=mem0_lifespan,
    host=os.getenv("HOST", "0.0.0.0"),
    port=int(os.getenv("PORT", "8050"))
)

@mcp.tool()
async def ping(ctx: Context) -> str:
    """Health check tool."""
    return "pong"

@mcp.tool()
async def save_memory(ctx: Context, text: str) -> str:
    try:
        mem0_client = ctx.request_context.lifespan_context.mem0_client
        messages = [{"role": "user", "content": text}]
        mem0_client.add(messages, user_id=DEFAULT_USER_ID)
        return f"Successfully saved memory: {text[:100]}..." if len(text) > 100 else f"Successfully saved memory: {text}"
    except Exception as e:
        return f"Error saving memory: {str(e)}"

@mcp.tool()
async def get_all_memories(ctx: Context) -> str:
    try:
        mem0_client = ctx.request_context.lifespan_context.mem0_client
        memories = mem0_client.get_all(user_id=DEFAULT_USER_ID)
        if isinstance(memories, dict) and "results" in memories:
            flattened_memories = [memory["memory"] for memory in memories["results"]]
        else:
            flattened_memories = memories
        return json.dumps(flattened_memories, indent=2)
    except Exception as e:
        return f"Error retrieving memories: {str(e)}"

@mcp.tool()
async def search_memories(ctx: Context, query: str, limit: int = 3) -> str:
    try:
        mem0_client = ctx.request_context.lifespan_context.mem0_client
        memories = mem0_client.search(query, user_id=DEFAULT_USER_ID, limit=limit)
        if isinstance(memories, dict) and "results" in memories:
            flattened_memories = [memory["memory"] for memory in memories["results"]]
        else:
            flattened_memories = memories
        return json.dumps(flattened_memories, indent=2)
    except Exception as e:
        return f"Error searching memories: {str(e)}"

async def main():
    transport = os.getenv("TRANSPORT", "sse")
    if transport == 'sse':
        await mcp.run_sse_async()
    else:
        await mcp.run_stdio_async()

if __name__ == "__main__":
    asyncio.run(main())