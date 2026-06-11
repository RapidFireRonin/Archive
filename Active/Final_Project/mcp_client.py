# mcp_client.py
# (Version corrected for PydanticTool API and grouping tools by server)

from pydantic_ai import RunContext, Tool as PydanticTool
from pydantic_ai.tools import ToolDefinition
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import Tool as MCPTool
from contextlib import AsyncExitStack
from typing import Any, List, Dict # Added Dict
import asyncio
import logging
import shutil
import json
import os
import sys # Added sys for platform check

# Configure logging - adjust level (e.g., to logging.INFO) for more detail
logging.basicConfig(
    level=logging.INFO, # Changed to INFO for better feedback during startup
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
log = logging.getLogger(__name__) # Use a specific logger

class MCPClient:
    """
    Manages connections to one or more MCP servers based on mcp_config.json.
    Loads tools and groups them by the server they originated from.
    """

    def __init__(self) -> None:
        self.servers: List[MCPServer] = []
        self.config: dict[str, Any] = {}
        self.tools_by_server: Dict[str, List[PydanticTool]] = {}

    def load_servers(self, config_path: str) -> None:
        """
        Load server configuration from a JSON file (typically mcp_config.json)
        and creates an instance of each server (no active connection until 'start' though).
        """
        try:
            with open(config_path, "r", encoding="utf-8") as config_file:
                self.config = json.load(config_file)

            if "mcpServers" not in self.config or not isinstance(self.config["mcpServers"], dict):
                log.error(f"'{config_path}' is missing 'mcpServers' dictionary or it's invalid.")
                self.servers = []
                return

            self.servers = [MCPServer(name, config) for name, config in self.config["mcpServers"].items()]
            log.info(f"Loaded {len(self.servers)} server configurations from '{config_path}'.")

        except FileNotFoundError:
            log.error(f"Configuration file not found: {config_path}")
            self.servers = []
        except json.JSONDecodeError as e:
            log.error(f"Error decoding JSON from {config_path}: {e}")
            self.servers = []
        except Exception as e:
            log.error(f"Unexpected error loading server configurations from {config_path}: {e}", exc_info=True)
            self.servers = []


    # Modified to return Dict[str, List[PydanticTool]]
    async def start(self) -> Dict[str, List[PydanticTool]]:
        """
        Starts each configured MCP server, collects its tools, and returns a dictionary
        mapping server names to their respective tools formatted for Pydantic AI.
        Handles initialization errors gracefully.
        """
        self.tools_by_server: Dict[str, List[PydanticTool]] = {}
        initialized_servers: List[MCPServer] = [] # Track successfully started servers

        current_server_name = "N/A" # For error logging context
        try:
            for server in self.servers:
                current_server_name = server.name # Update context for potential errors
                log.info(f"Initializing server '{server.name}'...")
                await server.initialize()
                initialized_servers.append(server) # Mark as initialized *after* success
                log.info(f"Server '{server.name}' initialized. Fetching tools...")
                # Pass self (MCPClient instance) to allow tools to access it if needed
                # (though not strictly necessary with current create_tool_instance)
                tools = await server.create_pydantic_ai_tools()
                self.tools_by_server[server.name] = tools # Store tools under the server's name
                tool_names = [t.name for t in tools if hasattr(t, 'name')]
                log.info(f"Server '{server.name}' provided tools: {tool_names if tool_names else 'None'}")

        except Exception as e:
            log.error(f"Failed to initialize or get tools from server '{current_server_name}': {e}", exc_info=False)
            log.warning(f"Initialization failed. Attempting cleanup of {len(initialized_servers)} successfully started servers...")
            for started_server in initialized_servers:
                try:
                    await started_server.cleanup()
                except Exception as cleanup_e:
                    log.warning(f"Warning during error-triggered cleanup of server '{started_server.name}': {cleanup_e}")

            failed_server = next((s for s in self.servers if s.name == current_server_name), None)
            if failed_server:
                 log.warning(f"Attempting cleanup of the failing server '{failed_server.name}'...")
                 try:
                     await failed_server.cleanup()
                 except Exception as cleanup_e:
                     log.warning(f"Warning during error-triggered cleanup of failing server '{failed_server.name}': {cleanup_e}")
            return {} # Return empty dictionary on failure

        log.info(f"All {len(initialized_servers)} configured servers started successfully.")
        return self.tools_by_server

    async def cleanup_servers(self) -> None:
        """Clean up all servers properly. Called by cleanup()."""
        log.info(f"Cleaning up {len(self.servers)} MCP server instances...")
        # Use asyncio.gather for potentially faster cleanup, though sequential is safer
        # await asyncio.gather(*(server.cleanup() for server in self.servers), return_exceptions=True)
        for server in self.servers:
             try:
                 await server.cleanup()
             except Exception as e:
                 log.warning(f"Warning during cleanup of server '{server.name}': {e}")


    async def cleanup(self) -> None:
        """Clean up all server resources."""
        log.info("Initiating MCPClient cleanup...")
        await self.cleanup_servers()
        log.info("MCPClient cleanup complete.")


class MCPServer:
    """
    Manages an individual MCP server connection via stdio,
    tool discovery, and execution. Handles its own resources via AsyncExitStack.
    """

    def __init__(self, name: str, config: dict[str, Any]) -> None:
        self.name: str = name
        self.config: dict[str, Any] = config
        self.session: ClientSession | None = None
        self._cleanup_lock: asyncio.Lock = asyncio.Lock()
        self.exit_stack: AsyncExitStack = AsyncExitStack()
        self.is_initialized = False

        if "command" not in config or not config["command"]:
             raise ValueError(f"Server '{name}' config missing required 'command' field.")
        if "args" not in config or not isinstance(config["args"], list):
             raise ValueError(f"Server '{name}' config missing required 'args' list.")

    async def initialize(self) -> None:
        """Initializes the stdio connection and MCP session for this server."""
        async with self._cleanup_lock:
            if self.is_initialized:
                log.warning(f"Server '{self.name}' already initialized.")
                return

            log.debug(f"Initializing connection for server '{self.name}'...")
            command_name = self.config["command"]
            args = self.config["args"]
            env = self.config.get("env")

            # Resolve command path more robustly
            resolved_command = shutil.which(command_name)
            if resolved_command is None:
                 # Special case for 'python' potentially pointing to venv
                 if command_name == "python" and ".venv" in sys.prefix: # Check if a venv seems active
                      venv_python = Path(sys.prefix) / ('Scripts/python.exe' if sys.platform == "win32" else 'bin/python')
                      if venv_python.exists():
                           resolved_command = str(venv_python)
                           log.info(f"Command 'python' resolved to active venv: {resolved_command}")
                 # Handle npx on windows potentially needing .cmd
                 elif command_name.lower() == "npx" and sys.platform == "win32":
                      npx_cmd = shutil.which("npx.cmd")
                      if npx_cmd:
                           resolved_command = npx_cmd
                           log.info(f"Command 'npx' resolved to 'npx.cmd': {resolved_command}")

            # If still not found, raise error
            if resolved_command is None:
                raise ValueError(f"Command '{command_name}' for server '{self.name}' not found in PATH or common locations.")

            log.info(f"Server '{self.name}': Using command '{resolved_command}' with args {args}")

            server_params = StdioServerParameters(
                command=resolved_command,
                args=args,
                env=env if env else None,
            )

            try:
                stdio_transport = await self.exit_stack.enter_async_context(
                    stdio_client(server_params)
                )
                log.debug(f"stdio transport established for '{self.name}'.")
                read, write = stdio_transport
                session = await self.exit_stack.enter_async_context(
                    ClientSession(read, write)
                )
                log.debug(f"ClientSession context entered for '{self.name}'. Initializing session...")
                await session.initialize()
                log.debug(f"MCP session initialized successfully for '{self.name}'.")
                self.session = session
                self.is_initialized = True

            except Exception as e:
                log.error(f"Error during initialization of server '{self.name}': {e}", exc_info=False)
                await self.cleanup() # Attempt cleanup on initialization failure
                raise

    async def create_pydantic_ai_tools(self) -> List[PydanticTool]:
        """Lists tools and converts them to Pydantic AI Tool instances."""
        if not self.session or not self.is_initialized:
            log.error(f"Cannot create tools for server '{self.name}': session not initialized.")
            return []
        try:
            log.debug(f"Listing tools for server '{self.name}'...")
            mcp_tools_response = await self.session.list_tools()
            mcp_tools = mcp_tools_response.tools
            log.debug(f"Received {len(mcp_tools)} tools from server '{self.name}'.")
            pydantic_tools = [self.create_tool_instance(tool) for tool in mcp_tools]
            return pydantic_tools
        except Exception as e:
            # *** THIS IS WHERE THE ORIGINAL ERROR OCCURRED ***
            # Log the specific error during tool listing/creation phase
            log.error(f"Error listing or creating tools for server '{self.name}': {e}", exc_info=True) # Show traceback here
            return [] # Return empty list on error


    # *** THIS METHOD IS CORRECTED ***
    def create_tool_instance(self, tool: MCPTool) -> PydanticTool:
        """Creates a Pydantic AI Tool instance from an MCP Tool definition."""
        if not self.session:
            raise RuntimeError(f"Cannot create tool instance '{tool.name}': MCP session is not active.")

        current_session = self.session
        tool_name = tool.name
        input_schema = tool.inputSchema

        async def execute_tool(**kwargs: Any) -> Any:
            """Calls the corresponding tool on the MCP server."""
            log.info(f"Executing tool '{tool_name}' on server '{self.name}' with args: {kwargs}")
            try:
                result = await current_session.call_tool(tool_name, arguments=kwargs)
                log.info(f"Tool '{tool_name}' executed successfully. Result type: {type(result)}")
                return result
            except Exception as e:
                 log.error(f"Error calling tool '{tool_name}' on server '{self.name}': {e}", exc_info=True)
                 return {"error": f"Failed to execute tool '{tool_name}': {str(e)}"}

        async def prepare_tool(ctx: RunContext, tool_def: ToolDefinition) -> ToolDefinition | None:
            """Sets the JSON schema for the tool's parameters."""
            tool_def.parameters_json_schema = input_schema
            log.debug(f"Prepared tool definition for '{tool_name}' with schema.")
            return tool_def

        log.debug(f"Creating PydanticTool instance for '{tool.name}' from server '{self.name}'.")

        # --- THE FIX ---
        # Pass execute_tool as the *first argument*, not using func=
        return PydanticTool(
            execute_tool, # <--- FIX: Callable function first
            name=tool.name,
            description=tool.description or f"Executes the '{tool.name}' tool on the {self.name} MCP server.",
            prepare=prepare_tool,
            takes_ctx=False
        )
        # --- END FIX ---


    async def cleanup(self) -> None:
        """Cleans up resources managed by this server instance."""
        async with self._cleanup_lock:
            if not self.is_initialized and not self.exit_stack._exit_callbacks:
                 log.debug(f"Cleanup called for server '{self.name}', but it was not initialized or stack is empty.")
                 return

            log.info(f"Cleaning up resources for server '{self.name}'...")
            try:
                await self.exit_stack.aclose()
                log.info(f"AsyncExitStack closed for server '{self.name}'.")
            except Exception as e:
                log.error(f"Error closing AsyncExitStack for server '{self.name}': {e}", exc_info=False)
            finally:
                 # Ensure these are reset regardless of stack closing success
                 self.session = None
                 self.is_initialized = False