# core/sdk_runner.py
import sys
import os
import asyncio
import traceback
import threading
from typing import Optional, List, Dict, Any, Union, Tuple, Callable
from agents import Agent, Runner, FunctionTool, handoff, ModelSettings, RunResult
from agents.exceptions import AgentsException
from PyQt6.QtCore import QObject, pyqtSignal
from colorama import init, Fore

# Initialize colorama
init()

from .agent_manager import AgentManager
from .tool_manager import ToolManager
from .models import AgentDefinition, ToolDefinition
from utils.config import get_openai_api_key

api_key = get_openai_api_key()
if not api_key:
    print("FATAL: OpenAI API key not found. Please set the OPENAI_API_KEY environment variable.")

def run_async_in_sync(coro):
    result = None
    exception = None
    event_loop = None

    def run_in_loop():
        nonlocal result, exception, event_loop
        try:
            event_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(event_loop)
            result = event_loop.run_until_complete(coro)
        except Exception as e:
            exception = e
        finally:
            if event_loop:
                event_loop.close()

    thread = threading.Thread(target=run_in_loop)
    thread.start()
    thread.join()

    if exception:
        raise exception
    return result


class SDKRunner(QObject):
    agent_finished = pyqtSignal(bool, str, str)

    def __init__(self):
        super().__init__()
        self.agent_manager = AgentManager()
        self.tool_manager = ToolManager()
        self.constructed_agents: Dict[str, Agent] = {}
        self.current_agent: Optional[Agent] = None
        self.current_result: Optional[str] = None
        self.current_error: Optional[str] = None

    def _construct_agent(self, agent_name: str, agent_defs: Dict[str, AgentDefinition], tool_defs: Dict[str, ToolDefinition]) -> Optional[Agent]:
        if agent_name in self.constructed_agents:
            return self.constructed_agents[agent_name]

        agent_def = agent_defs.get(agent_name)
        if not agent_def:
            print(f"Error: Definition for agent '{agent_name}' not found.")
            return None

        sdk_tools = []
        for tool_name in agent_def.tool_names:
            if tool_name not in tool_defs:
                print(f"Warning: Tool definition '{tool_name}' for agent '{agent_name}' not found. Skipping.")
                continue
            sdk_tool_obj = self.tool_manager.get_sdk_tool(tool_name)
            if sdk_tool_obj:
                sdk_tools.append(sdk_tool_obj)
            else:
                print(f"Warning: Could not load SDK tool '{tool_name}'. Skipping.")

        sdk_handoffs = []
        for handoff_name in agent_def.handoff_agent_names:
            if handoff_name == agent_name:
                print(f"Warning: Agent '{agent_name}' cannot handoff to itself. Skipping.")
                continue
            if handoff_name not in agent_defs:
                print(f"Warning: Handoff target '{handoff_name}' not found. Skipping.")
                continue
            handoff_agent = self._construct_agent(handoff_name, agent_defs, tool_defs)
            if handoff_agent:
                sdk_handoffs.append(handoff_agent)

        try:
            model_name = agent_def.model_config.get("model", "o3-mini")
            temp = agent_def.model_config.get("temperature", 0.7)
            top_p = agent_def.model_config.get("top_p", 1.0)

            model_settings = ModelSettings(
                model=model_name,
                temperature=float(temp),
                top_p=float(top_p)
            )

            agent = Agent(
                name=agent_def.name,
                instructions=agent_def.instructions,
                model=model_name,
                model_settings=model_settings,
                tools=sdk_tools,
                handoffs=sdk_handoffs,
            )
            self.constructed_agents[agent_name] = agent
            print(f"Successfully constructed SDK Agent: {agent_name}")
            return agent
        except Exception as e:
            print(f"Error constructing SDK Agent '{agent_name}': {e}")
            traceback.print_exc()
            return None

    def prepare_run(self, start_agent_name: str) -> Optional[Agent]:
        self.constructed_agents = {}
        self.agent_manager = AgentManager()
        agent_defs = {a.name: a for a in self.agent_manager.get_all_agent_definitions()}
        tool_defs = {t.name: t for t in self.tool_manager.get_all_tool_definitions()}

        if start_agent_name not in agent_defs:
            print(f"Error: Start agent '{start_agent_name}' not found.")
            return None

        return self._construct_agent(start_agent_name, agent_defs, tool_defs)

    def get_agent_by_name(self, agent_name: str) -> Optional[Agent]:
        try:
            print(f"SDKRunner: Attempting to get definition for agent '{agent_name}'")
            agent_def = self.agent_manager.get_agent_definition(agent_name)
            if not agent_def:
                print(f"SDKRunner: Agent definition not found for '{agent_name}'")
                return None

            print(f"SDKRunner: Found definition for '{agent_name}'. Preparing tools...")
            selected_tools = []
            for tool_name in agent_def.tool_names:
                print(f"SDKRunner: Attempting to load tool '{tool_name}'")
                tool = self.tool_manager.get_sdk_tool(tool_name)
                if tool:
                    selected_tools.append(tool)
                    print(f"SDKRunner: Successfully loaded tool '{tool_name}'")
                else:
                    print(f"SDKRunner: Warning - Tool '{tool_name}' could not be loaded.")

            model_settings = None
            if isinstance(agent_def.model_config, dict) and agent_def.model_config:
                print(f"SDKRunner: Found model_config: {agent_def.model_config}, bypassing custom ModelSettings for now.")
            else:
                print(f"SDKRunner: No model settings found. Using defaults.")

            agent = Agent(
                name=agent_def.name,
                instructions=agent_def.instructions,
                tools=selected_tools,
                model_settings=model_settings
            )
            print(f"SDKRunner: Agent instance '{agent_name}' created successfully.")
            return agent
        except Exception as e:
            print(f"SDKRunner: Error getting agent '{agent_name}': {e}")
            return None

    async def run_agent(self, agent_name: str, user_input: str, output_callback: Optional[Callable[[str], None]] = None):
        print(f"SDKRunner: Preparing to run agent '{agent_name}'")
        agent = self.get_agent_by_name(agent_name)

        if agent is None:
            error_msg = f"Agent '{agent_name}' not found or could not be initialized."
            print(f"SDKRunner: {error_msg}")
            return None, error_msg

        print(f"SDKRunner: Found agent '{agent_name}', proceeding to _run_agent_async")
        return await self._run_agent_async(agent_name, user_input)


    async def _run_agent_async(self, agent_name: str, input_text: str) -> Tuple[Optional[str], Optional[str]]:
        try:
            print(f"\n{Fore.WHITE}--- Running Agent: {agent_name} ---")
            print(f"{Fore.WHITE}Input: {input_text}")
            print(f"{Fore.WHITE}SDKRunner: Using Runner.run")

            agent = self.get_agent_by_name(agent_name)
            if not agent:
                raise ValueError(f"Agent '{agent_name}' not found or could not be initialized.")

            self.current_agent = agent
            runner = Runner()

            if not agent.model_settings:
                agent.model_settings = ModelSettings(temperature=0.7, top_p=1.0)

            result = await runner.run(agent, input_text)
            self.current_result = result

            print(f"\n{Fore.WHITE}--- Agent {agent_name} Finished ---")
            print(f"{Fore.WHITE}Final output (str):\n    {getattr(result, 'final_output', '[None]')}")
            print(f"{Fore.WHITE}Raw responses:\n    {getattr(result, 'raw_responses', '[]')}")
            print(f"{Fore.WHITE}RunResult object:\n    {result}")

            # Extract output safely
            if isinstance(result, RunResult) and result.final_output:
                output = result.final_output
            elif hasattr(result, 'raw_response') and result.raw_response:
                output = str(result.raw_response)
            else:
                output = str(result) or "No output received from agent."

            # Emit signal for connected UI
            self.agent_finished.emit(True, output, None)
            return output, None

        except Exception as e:
            error_msg = f"Unexpected Error during agent run: {str(e)}"
            print(f"{Fore.WHITE}{error_msg}")
            print(f"{Fore.WHITE}{traceback.format_exc()}")
            self.current_error = str(e)
            self.agent_finished.emit(True, None, str(e))
            return None, str(e)

        finally:
            self.current_agent = None
            self.current_result = None
            self.current_error = None


    def run_agent_sync(self, start_agent_name: str, user_input: Union[str, List[Dict[str, Any]]]) -> Tuple[Optional[str], Optional[str]]:
        start_agent_obj = self.prepare_run(start_agent_name)
        if not start_agent_obj:
            return None, f"Failed to prepare agent '{start_agent_name}' for run."

        coro = self._run_agent_async(start_agent_name, user_input)
        output, error = None, None
        try:
            output, error = run_async_in_sync(coro)
        except Exception as e:
            print(f"Error running async code in sync: {e}")
            error = f"Threading/Async Error: {e}"

        return output, error
