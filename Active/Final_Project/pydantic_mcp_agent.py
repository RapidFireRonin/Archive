# pydantic_mcp_agent.py
# (Using Agent's 'system_prompt' parameter)

from rich.markdown import Markdown
from rich.console import Console
from rich.live import Live
from dotenv import load_dotenv
import asyncio
import pathlib
import sys
import os
import json
import logging
import traceback
from pathlib import Path

# --- Import Pydantic AI Components ---
# No need to import SystemMessage manually
try:
    from pydantic_ai import Agent
    from pydantic_ai.models.openai import OpenAIModel
except ImportError:
    print("Error: Failed to import 'pydantic-ai' or its components. Please install it (`pip install pydantic-ai`).")
    sys.exit(1)

# Import your modified MCPClient class
try:
    from mcp_client import MCPClient
except ImportError:
     print("Error: Failed to import 'MCPClient' from 'mcp_client'. Ensure mcp_client.py is accessible and correct.")
     sys.exit(1)


# --- Configuration ---
SCRIPT_DIR = pathlib.Path(__file__).parent.resolve()
CONFIG_FILE = SCRIPT_DIR / "mcp_config.json"
AGENT_CONFIG_FILE = SCRIPT_DIR / "agents_config.json"

# Configure basic logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
log = logging.getLogger(__name__)
load_dotenv()

# --- Helper Functions ---

def get_model(model_name: str | None = None) -> OpenAIModel | None:
    """Creates an OpenAIModel instance."""
    llm = model_name or os.getenv('MODEL_CHOICE', 'gpt-4o-mini')
    base_url = os.getenv('BASE_URL', 'https://api.openai.com/v1')
    api_key = os.getenv('LLM_API_KEY')
    log.info(f"Attempting to configure LLM: '{llm}' using base URL: '{base_url}'")
    if not api_key: log.warning("LLM_API_KEY not found.")
    if not llm: log.error("No LLM name specified."); return None
    try:
        model_instance = OpenAIModel(llm, base_url=base_url, api_key=api_key or "no-api-key-provided")
        log.info(f"Successfully created OpenAIModel for '{llm}'.")
        return model_instance
    except Exception as e:
        log.error(f"Error creating OpenAIModel for '{llm}': {e}", exc_info=True)
        return None

async def setup_agent_environment():
    """Loads configs, starts MCP servers, selects agent, filters tools."""
    log.info(f"Loading agent configurations from: {AGENT_CONFIG_FILE}")
    agent_configs = {}
    if not AGENT_CONFIG_FILE.exists(): log.error(f"Agent config file not found: {AGENT_CONFIG_FILE}"); return None, None, None, None, None
    try:
        with open(AGENT_CONFIG_FILE, "r", encoding="utf-8") as f: agent_configs = json.load(f)
        if not agent_configs or not isinstance(agent_configs, dict): log.error(f"Invalid agent configs in {AGENT_CONFIG_FILE}"); return None, None, None, None, None
        log.info(f"Loaded {len(agent_configs)} agent definitions.")
    except Exception as e: log.error(f"Error reading agent config {AGENT_CONFIG_FILE}: {e}", exc_info=True); return None, None, None, None, None

    log.info("Initializing MCPClient...")
    mcp_client_instance = MCPClient()
    all_tools_by_server = {}
    try:
        mcp_client_instance.load_servers(str(CONFIG_FILE))
        log.info("Starting MCP servers...")
        all_tools_by_server = await mcp_client_instance.start()
        if not all_tools_by_server: log.warning("No MCP servers/tools loaded.")
        else:
            log.info("\n--- Available MCP Tools (Grouped by Server) ---")
            for server_name, tools in all_tools_by_server.items():
                tool_names = [t.name for t in tools if hasattr(t, 'name')]
                log.info(f"  Server '{server_name}': {tool_names if tool_names else 'No named tools'}")
            log.info("--- End Available Tools ---")
    except Exception as e:
        log.error(f"MCP client/tool loading error: {e}", exc_info=True)
        if mcp_client_instance: await mcp_client_instance.cleanup()
        return None, None, None, None, None

    print("\n--- Select an Agent ---")
    agent_keys = list(agent_configs.keys())
    for i, key in enumerate(agent_keys): print(f"{i+1}. {agent_configs[key].get('display_name', key)}")
    selected_agent_config = None
    selected_agent_key = None
    while selected_agent_config is None:
        try:
            choice = input(f"Enter agent number (1-{len(agent_keys)}): ")
            index = int(choice) - 1
            if 0 <= index < len(agent_keys):
                selected_agent_key = agent_keys[index]
                selected_agent_config = agent_configs[selected_agent_key]
                display_name = selected_agent_config.get('display_name', selected_agent_key)
                log.info(f"Selected Agent: '{display_name}' (Key: '{selected_agent_key}')")
            else: print("Invalid selection.")
        except ValueError: print("Invalid input.")
        except KeyboardInterrupt: log.info("\nSelection cancelled."); await mcp_client_instance.cleanup(); return None, None, None, None, None

    agent_tools = []
    allowed_server_names = selected_agent_config.get("mcp_servers", [])
    log.info(f"Filtering tools for agent '{selected_agent_key}'. Required servers: {allowed_server_names}")
    if not isinstance(allowed_server_names, list): log.warning(f"'mcp_servers' not a list for '{selected_agent_key}'. No tools.");
    elif not all_tools_by_server: log.warning("No MCP tools available.");
    else:
        for server_name in allowed_server_names:
            if server_name in all_tools_by_server:
                tools_from_server = all_tools_by_server[server_name]
                if tools_from_server: agent_tools.extend(tools_from_server); log.info(f"-> Added tools from '{server_name}': {[t.name for t in tools_from_server if hasattr(t, 'name')]}")
                else: log.warning(f"-> Server '{server_name}' provided no tools.")
            else: log.warning(f"-> Server '{server_name}' not found/loaded.")
    if not agent_tools: log.warning(f"No tools assigned to agent '{selected_agent_key}'.")
    else: log.info(f"Final toolset for agent '{selected_agent_key}': {[t.name for t in agent_tools if hasattr(t, 'name')]}")


    # --- Get system prompt text and model name ---
    system_prompt_text = selected_agent_config.get("system_prompt") # Retrieve the text
    model_name = selected_agent_config.get("model")
    display_name = selected_agent_config.get('display_name', selected_agent_key)
    log.info(f"Agent '{selected_agent_key}' configured with model '{model_name}'.")
    # Return the system prompt text separately to pass to Agent constructor
    return mcp_client_instance, agent_tools, system_prompt_text, display_name, model_name

# ~~~~~~~~~~~~~~~~~~~~ Main Execution Function ~~~~~~~~~~~~~~~~~~~~~~~~~

async def main():
    """Main function."""
    print("--- Pydantic AI MCP Agent Chat ---")

    setup_results = await setup_agent_environment()
    if setup_results is None: log.error("Agent setup failed."); return
    # Unpack the system prompt text
    mcp_client_instance, agent_tools, system_prompt_text, agent_display_name, model_name = setup_results

    mcp_agent = None
    try:
        agent_model_instance = get_model(model_name=model_name)
        if agent_model_instance is None: raise ValueError(f"Model instance creation failed for '{model_name}'.")

        log.info(f"Creating Pydantic AI Agent for '{agent_display_name}'...")
        # --- MODIFICATION: Use 'system_prompt' parameter ---
        mcp_agent = Agent(
            model=agent_model_instance,
            tools=agent_tools,
            system_prompt=system_prompt_text # Use system_prompt instead of instructions
            
        )
        # --- End Modification ---
        log.info("Pydantic AI Agent created.")

    except Exception as e:
        log.error(f"Error creating Agent '{agent_display_name}': {e}", exc_info=True)
        if mcp_client_instance: await mcp_client_instance.cleanup()
        return

    console = Console()
    # --- Initialize empty message history ---
    # System prompt is handled by the agent's parameter.
    messages = []
    log.info("Initialized empty message history (system prompt handled by Agent parameter).")
    # --- End Modification ---

    print("-" * 30); print(f"Chatting with Agent: '{agent_display_name}'"); print("Type 'exit' or 'quit'."); print("-" * 30)

    try:
        while True:
            try: user_input = input("\n[You] ")
            except KeyboardInterrupt: print("\nInterrupt."); break
            if user_input.lower().strip() in ['exit', 'quit', 'bye', 'goodbye']: log.info("Exit command."); break
            if not user_input.strip(): continue
            try:
                print("\n[Assistant]")
                with Live(console=console, vertical_overflow='visible', auto_refresh=False) as live:
                    full_response = ""; live.update(Markdown("Thinking..."), refresh=True)

                    # Pass the conversation history (without the system prompt manually added)
                    async with mcp_agent.run_stream(user_input, message_history=messages) as result:
                        async for delta in result.stream_text(delta=True):
                            full_response += delta; live.update(Markdown(full_response + "▍"), refresh=True)
                        live.update(Markdown(full_response), refresh=True)

                    # Update history with the full conversation turn (user, assistant, tools)
                    messages = result.all_messages()
                    log.debug(f"History length: {len(messages)}")

            except Exception as e:
                log.error(f"Agent execution error: {e}", exc_info=False)
                print(f"\n[Error] Sorry, an error occurred.")
                traceback.print_exc() # Show full traceback for debugging
    except EOFError: log.info("EOF detected.");
    finally:
        log.info("Chat ended. Cleaning up...")
        if mcp_client_instance: await mcp_client_instance.cleanup()
        log.info("Cleanup complete.")

# --- Script Entry Point ---
if __name__ == "__main__":
    if ".venv" not in sys.prefix: log.warning("WARNING: Not running in .venv? MCP server dependencies might fail.")
    try: asyncio.run(main())
    except KeyboardInterrupt: print("\nInterrupted. Exiting.")
    except Exception as e: log.critical(f"Unexpected critical error: {e}", exc_info=True)