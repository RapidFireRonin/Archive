# =============================================================
# chat_app.py — Pydantic‑AI + MCP + Flet (single‑file) - FIXED
# =============================================================
# Quick run:
#   0. Create 'mcp_config.json' (see example below).
#   1. Activate your virtual‑env.
#   2. pip install "flet>=0.27" "mcp[cli]" pydantic_ai python-dotenv
#   3. python chat_app.py
#   4. Browse to http://localhost:8550/#/
# =============================================================

from __future__ import annotations

import asyncio
import json
import logging
import os
import pathlib
import shutil
import sys
from contextlib import AsyncExitStack
from typing import Any, Dict, List, Optional

import flet as ft
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters, Tool as MCPTool
from mcp.client.stdio import stdio_client
from mcp.client.sse import sse_client
from mcp.exceptions import MCPError  # Import for specific error handling
from pydantic_ai import Agent, RunContext, Tool as PydanticTool
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai.tools import ToolDefinition

# ───────────────────────── Configuration & Logging ──────────────────────────

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

APP_DIR = pathlib.Path(__file__).parent.resolve()
CONFIG_FILE = APP_DIR / "mcp_config.json"
load_dotenv()

# Windows: Proactor loop for subprocess I/O
if sys.platform.startswith("win"):
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except AttributeError:
        logger.warning("WindowsProactorEventLoopPolicy not available on this Python version/OS setup.")


# Example mcp_config.json:
"""
{
  "mcpServers": {
    "example_stdio_server": {
      "command": "python",
      "args": ["path/to/your/mcp_server_script.py"],
      "cwd": "path/to/your/server/working/directory"
    },
    "example_sse_server": {
       "sseUrl": "http://localhost:8000/events",
       "url": "http://localhost:8000"
    }
  }
}
"""
# Ensure you create mcp_config.json in the same directory as chat_app.py!

# ─────────────────────────  MCP Plumbing  ────────────────────────────

class _ServerCtx:
    """Async context manager that yields an initialised `ClientSession`."""

    def __init__(self, name: str, spec: Dict[str, Any]):
        self.name, self.spec = name, spec
        self._cm = None  # chosen transport context manager
        self.session: ClientSession | None = None
        logger.info(f"Preparing MCP context for server: {self.name}")

    async def __aenter__(self) -> ClientSession:
        try:
            if "command" in self.spec:  # STDIO
                cmd_path = shutil.which(self.spec["command"]) or self.spec["command"]
                logger.info(f"[{self.name}] Using STDIO command: {cmd_path} {self.spec.get('args', [])}")
                params = StdioServerParameters(
                    command=cmd_path,
                    args=self.spec.get("args", []),
                    env=self.spec.get("env"),
                    cwd=self.spec.get("cwd"),
                )
                self._cm = stdio_client(params)
            elif self.spec.get("url") or self.spec.get("sseUrl"):  # SSE
                url = self.spec.get("url") or self.spec["sseUrl"]
                logger.info(f"[{self.name}] Using SSE URL: {url}")
                self._cm = sse_client(
                    url=url,
                    headers=self.spec.get("headers"),
                    timeout=self.spec.get("timeout", 5),
                    sse_read_timeout=self.spec.get("sse_read_timeout", 300),
                )
            else:
                raise ValueError(f"Unsupported server spec for '{self.name}'. Must contain 'command' or 'url'/'sseUrl'.")

            read, write = await self._cm.__aenter__()
            self.session = ClientSession(read, write)
            await self.session.initialize()
            logger.info(f"[{self.name}] MCP session initialized successfully.")
            return self.session
        except Exception as e:
            logger.error(f"Failed to connect to MCP server '{self.name}': {e}", exc_info=True)
            # Ensure cleanup happens if __aenter__ fails partially
            if self.session:
                await self.session.aclose()
            if self._cm:
                await self._cm.__aexit__(type(e), e, getattr(e, '__traceback__', None))
            raise  # Re-raise the exception

    async def __aexit__(self, exc_type, exc, tb):
        logger.info(f"Closing MCP context for server: {self.name}")
        if self.session:
            try:
                await self.session.aclose()
                logger.info(f"[{self.name}] MCP session closed.")
            except Exception as e:
                logger.error(f"Error closing MCP session for '{self.name}': {e}", exc_info=True)
        if self._cm:
            try:
                await self._cm.__aexit__(exc_type, exc, tb)
                logger.info(f"[{self.name}] MCP transport closed.")
            except Exception as e:
                logger.error(f"Error closing MCP transport for '{self.name}': {e}", exc_info=True)


class MCPClient:
    """Aggregates tools from every server listed in *mcp_config.json*."""

    def __init__(self, cfg_path: pathlib.Path):
        self.cfg_path = cfg_path
        self._stack = AsyncExitStack()
        self.tools: List[PydanticTool] = []
        self.initialized = False
        self.error_message: Optional[str] = None

    async def start(self):
        if self.initialized:
            logger.warning("MCPClient already initialized.")
            return

        logger.info(f"Starting MCPClient, reading config from: {self.cfg_path}")
        if not self.cfg_path.is_file():
            self.error_message = f"MCP configuration file not found: {self.cfg_path}"
            logger.error(self.error_message)
            raise FileNotFoundError(self.error_message)

        try:
            cfg_dict = json.loads(self.cfg_path.read_text())
            mcp_servers = cfg_dict.get("mcpServers")
            if not mcp_servers:
                self.error_message = f"'mcpServers' key not found or empty in {self.cfg_path}"
                logger.error(self.error_message)
                raise ValueError(self.error_message)

            if not isinstance(mcp_servers, dict):
                 self.error_message = f"'mcpServers' value in {self.cfg_path} must be a dictionary/object."
                 logger.error(self.error_message)
                 raise TypeError(self.error_message)


        except json.JSONDecodeError as e:
            self.error_message = f"Error decoding JSON from {self.cfg_path}: {e}"
            logger.error(self.error_message, exc_info=True)
            raise ValueError(self.error_message) from e
        except Exception as e:
             self.error_message = f"Unexpected error reading config {self.cfg_path}: {e}"
             logger.error(self.error_message, exc_info=True)
             raise ValueError(self.error_message) from e

        collected_tools = []
        try:
            async with self._stack as stack:
                server_contexts = [
                    _ServerCtx(name, spec) for name, spec in mcp_servers.items()
                ]
                # Enter all contexts concurrently (or sequentially if preferred)
                sessions: List[ClientSession] = await asyncio.gather(
                     *(stack.enter_async_context(ctx) for ctx in server_contexts)
                )

                # Fetch tools from all sessions
                tool_lists = await asyncio.gather(
                    *(session.list_tools() for session in sessions),
                    return_exceptions=True # Allow fetching tools even if one server fails listing
                )

                for i, result in enumerate(tool_lists):
                    session = sessions[i]
                    server_name = server_contexts[i].name
                    if isinstance(result, Exception):
                         logger.error(f"Failed to list tools from MCP server '{server_name}': {result}", exc_info=result)
                         # Optionally skip this server or raise an error depending on requirements
                         continue # Skip tools from this server
                    elif hasattr(result, 'tools'):
                        logger.info(f"Found {len(result.tools)} tools on server '{server_name}'")
                        for tool in result.tools:
                            logger.info(f"  - Registering tool: {tool.name}")
                            collected_tools.append(self._to_pydantic(session, tool, server_name))
                    else:
                        logger.warning(f"Unexpected result when listing tools from '{server_name}': {result}")


            self.tools = collected_tools
            self.initialized = True
            logger.info(f"MCPClient initialized successfully with {len(self.tools)} tools.")

        except Exception as e:
            # Catch errors during connection/initialization
            self.error_message = f"Failed to initialize MCP connections: {e}"
            logger.error(self.error_message, exc_info=True)
            # Ensure stack is cleaned up even if initialization fails mid-way
            await self._stack.aclose()
            raise RuntimeError(self.error_message) from e


    async def close(self):
        logger.info("Closing MCPClient connections...")
        await self._stack.aclose()
        self.initialized = False
        logger.info("MCPClient connections closed.")

    # helpers --------------------------------------------------------
    @staticmethod
    def _to_pydantic(session: ClientSession, tool: MCPTool, server_name: str) -> PydanticTool:
        tool_fqn = f"{server_name}__{tool.name}" # Create a unique name if tools have same name across servers
        logger.debug(f"Creating PydanticTool wrapper for '{tool_fqn}' (Original: '{tool.name}' on '{server_name}')")

        async def exec_tool(**kwargs):
            logger.info(f"Executing tool '{tool_fqn}' via MCP server '{server_name}' with args: {kwargs}")
            try:
                # Use the captured session and tool name
                result = await session.call_tool(tool.name, arguments=kwargs)
                logger.info(f"Tool '{tool_fqn}' execution successful.")
                # Ensure result is JSON serializable if needed downstream, MCP usually handles this
                return result
            except MCPError as e:
                logger.error(f"MCPError calling tool '{tool_fqn}': {e}", exc_info=True)
                # Re-raise or return an error message string
                raise RuntimeError(f"Error executing tool '{tool.name}' on server '{server_name}': {e}") from e
            except Exception as e:
                logger.error(f"Unexpected error calling tool '{tool_fqn}': {e}", exc_info=True)
                raise RuntimeError(f"Unexpected error during execution of tool '{tool.name}' on server '{server_name}': {e}") from e


        async def prepare(_: RunContext, td: ToolDefinition):
            logger.debug(f"Preparing schema for tool '{tool_fqn}'")
            # Dynamically assign the schema obtained from the MCP server
            td.parameters_json_schema = tool.inputSchema
            return td

        return PydanticTool(
            exec_tool,
            name=tool_fqn, # Use the unique name
            description=tool.description or f"MCP tool '{tool.name}' provided by server '{server_name}'",
            takes_ctx=False,
            prepare=prepare,
        )

# ─────────────────────────  LLM model  ───────────────────────────────

def get_model() -> OpenAIModel:
    api_key = os.getenv("OPENAI_API_KEY") or os.getenv("LLM_API_KEY")
    if not api_key:
        logger.error("OPENAI_API_KEY or LLM_API_KEY environment variable not set.")
        raise RuntimeError("API key not configured. Set OPENAI_API_KEY or LLM_API_KEY.")

    model_name = os.getenv("MODEL_CHOICE", "gpt-4o-mini")
    base_url = os.getenv("BASE_URL", "https://api.openai.com/v1").rstrip("/")
    logger.info(f"Using LLM model: {model_name} at {base_url}")

    return OpenAIModel(
        model_name,
        base_url=base_url,
        api_key=api_key,
    )

# ─────────────────────────  Flet UI State Management ──────────────────

# Use a dictionary to store shared MCPClient and Agent instances.
# In a more complex scenario, you might manage this differently (e.g., dependency injection).
APP_STATE = {
    "mcp_client": None,
    "agent": None,
    "init_error": None,
    "lock": asyncio.Lock(), # Lock for initializing shared resources
}

async def initialize_shared_resources():
    """Initializes MCPClient and Agent if not already done."""
    async with APP_STATE["lock"]:
        if APP_STATE["agent"] is None and APP_STATE["init_error"] is None:
            logger.info("Initializing shared MCPClient and Agent...")
            try:
                mcp_client = MCPClient(CONFIG_FILE)
                await mcp_client.start()
                APP_STATE["mcp_client"] = mcp_client

                agent = Agent(model=get_model(), tools=mcp_client.tools)
                APP_STATE["agent"] = agent
                logger.info("Shared Agent initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize shared resources: {e}", exc_info=True)
                APP_STATE["init_error"] = f"Initialization Failed: {e}"
                # Clean up partially initialized client if start failed
                if APP_STATE["mcp_client"] and not APP_STATE["mcp_client"].initialized:
                     await APP_STATE["mcp_client"].close()
                     APP_STATE["mcp_client"] = None

# ─────────────────────────  Flet UI Handlers ──────────────────────────

async def stream_chat(page: ft.Page, user_msg: str, output_md: ft.Markdown):
    """Handles streaming the agent response to the UI, using session history."""
    agent = APP_STATE.get("agent")
    if not agent:
        output_md.value = "**Error:** Agent not initialized. Check server logs."
        page.update()
        return

    # --- FIX: Use page.session for history ---
    if page.session.get("chat_history") is None:
        page.session.set("chat_history", [])
    session_history: List[dict] = page.session.get("chat_history")
    # -----------------------------------------

    logger.info(f"User message: {user_msg}")
    logger.debug(f"Using chat history (length {len(session_history)}): {session_history}")

    try:
        async with agent.run_stream(user_msg, message_history=session_history) as res:
            buff = ""
            async for delta in res.stream_text(delta=True):
                buff += delta
                output_md.value = f"**Assistant:**\n{buff}"
                # Throttle updates slightly if needed, but often Flet handles this well
                page.update()

            # --- FIX: Update session history ---
            final_messages = res.all_messages()
            page.session.set("chat_history", final_messages)
            logger.debug(f"Updated chat history (length {len(final_messages)}).")
            # ------------------------------------

            # Final update in case the last chunk didn't trigger one
            output_md.value = f"**Assistant:**\n{buff}"
            page.update()
            logger.info("Assistant response streaming finished.")

    except Exception as e:
        logger.error(f"Error during agent streaming: {e}", exc_info=True)
        error_msg = f"**Error:** An error occurred while generating the response: {e}"
        # Append error to buffer or replace content
        output_md.value += f"\n\n{error_msg}"
        page.update()


async def send_handler(e: ft.ControlEvent, page: ft.Page, inp: ft.TextField, chat: ft.Column):
    """Handles sending a message from the input field."""
    msg = inp.value.strip()
    if not msg:
        return

    # Clear input and disable temporarily
    inp.value = ""
    inp.disabled = True
    # Find the send button to disable it (assuming it's the last element in the row)
    send_button = page.controls[-1].controls[-1] # Get Row -> Get Button
    send_button.disabled = True
    page.update()

    # Add user message to chat
    chat.controls.append(ft.Markdown(f"**You:** {msg}", selectable=True))

    # Add placeholder for bot response
    bot_md = ft.Markdown("**Assistant:** Thinking...", selectable=True)
    chat.controls.append(bot_md)
    # Scroll to bottom
    chat.scroll_to(offset=-1, duration=300)
    page.update()

    # Start streaming the response
    try:
        await stream_chat(page, msg, bot_md)
    finally:
        # Re-enable input and button regardless of success/failure
        inp.disabled = False
        send_button.disabled = False
        inp.focus() # Put focus back to input field
        page.update()

async def load_history(page: ft.Page, chat: ft.Column):
    """Loads chat history from session when page loads/reloads."""
    session_history = page.session.get("chat_history")
    if session_history:
        logger.info(f"Loading {len(session_history)} messages from session history.")
        for msg in session_history:
            role = msg.get("role")
            content = msg.get("content")
            if role == "user":
                chat.controls.append(ft.Markdown(f"**You:** {content}", selectable=True))
            elif role == "assistant":
                chat.controls.append(ft.Markdown(f"**Assistant:**\n{content}", selectable=True))
        chat.scroll_to(offset=-1) # Scroll to bottom after loading
        page.update()


async def ui_main(page: ft.Page):
    page.title = "Pydantic‑AI Chat with MCP"
    page.scroll = ft.ScrollMode.ADAPTIVE # Let the Column handle scrolling

    # --- Ensure shared resources are initialized ---
    await initialize_shared_resources()
    # ---------------------------------------------

    # --- Display initialization errors ---
    init_error = APP_STATE.get("init_error")
    if init_error:
        page.add(ft.Column([
            ft.Text("Application Initialization Failed", size=20, weight=ft.FontWeight.BOLD, color=ft.colors.ERROR),
            ft.Text(f"Could not initialize MCP Agents or LLM. Please check the configuration (`{CONFIG_FILE.name}`) and console logs for details.", selectable=True),
            ft.Markdown(f"```\n{init_error}\n```", selectable=True)
        ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER))
        logger.error("Halting UI setup due to initialization error.")
        return # Stop further UI setup
    # --------------------------------------


    # --- UI Components ---
    chat = ft.Column(
        expand=True,
        spacing=10,
        scroll=ft.ScrollMode.ADAPTIVE,
        auto_scroll=False # We handle scroll manually after adding messages
    )
    inp = ft.TextField(
        expand=True,
        hint_text="Type your message...",
        shift_enter=True,
        multiline=True,
        min_lines=1,
        max_lines=5,
        # Filled prevents overlap with border below
        filled=True,
        border_radius=5,
        border_width=0, # Handled by filled background
    )
    send_btn = ft.IconButton(
        ft.icons.SEND_ROUNDED,
        tooltip="Send message"
    )

    input_row = ft.Row(
        [inp, send_btn],
        alignment=ft.MainAxisAlignment.START, # Align items to start
        vertical_alignment=ft.CrossAxisAlignment.END # Align based on bottom of elements
    )

    # --- Event Handlers ---
    # Use create_task for fire-and-forget async operations from sync handlers
    send_btn.on_click = lambda e: asyncio.create_task(send_handler(e, page, inp, chat))
    inp.on_submit = lambda e: asyncio.create_task(send_handler(e, page, inp, chat))

    # --- Page Layout ---
    page.add(
        ft.Container(chat, expand=True, padding=ft.padding.only(bottom=10)), # Container for chat area
        input_row # Input row at the bottom
    )

    # --- Load History ---
    # Load history after adding chat column to the page
    await load_history(page, chat)

    # --- Initial Focus ---
    inp.focus()
    page.update()

    # --- Cleanup Handler ---
    # Note: This might only run when the *last* connection closes in some Flet modes.
    async def on_disconnect(_: ft.ControlEvent):
        logger.info("A client disconnected.")
        # Decide if cleanup is needed here. If resources are shared, maybe not.
        # If you need per-session cleanup, Flet might require different patterns.
        # Closing the shared client here might disrupt other users.
        # For this example, we'll rely on process exit for final cleanup.
        # mcp_client = APP_STATE.get("mcp_client")
        # if mcp_client:
        #     logger.info("Potentially closing shared MCP client on disconnect (may affect others)")
        #     # await mcp_client.close() # Avoid closing shared client here usually
    page.on_disconnect = on_disconnect  # type: ignore[attr-defined]

# ─────────────────────────  Entrypoint  ──────────────────────────────

if __name__ == "__main__":
    logger.info("Starting Flet application...")
    # Consider adding host='0.0.0.0' if you need to access it from other devices on your network
    ft.app(
        target=ui_main,
        view=ft.WEB_BROWSER,
        port=8550,
        route_url_strategy="hash" # Hash routing is generally easier for single-page apps
    )
    logger.info("Flet application stopped.")
    # Optional: Explicit cleanup if needed after ft.app finishes (might not run on abrupt exit)
    if APP_STATE.get("mcp_client"):
        logger.info("Performing final cleanup of MCP client...")
        # Run async cleanup in a new loop if the main one is closed
        try:
            asyncio.run(APP_STATE["mcp_client"].close())
        except RuntimeError as e:
             logger.warning(f"Could not run final async cleanup: {e}")