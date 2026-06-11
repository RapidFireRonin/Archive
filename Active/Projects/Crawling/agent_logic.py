# Standard Library Imports
import traceback

# Local Imports
from agent_types import Agent, Runner # Import the potentially dummy Agent and Runner
from tool_manager import available_tools # Import the managed list of tools

# --- Agent Building ---

def build_agent(system_prompt_override: str = None):
    """
    Builds an Agent instance with currently enabled tools.

    Args:
        system_prompt_override: If provided, uses this system prompt.
                                Otherwise, generates one based on enabled tools.

    Returns:
        An initialized Agent instance, or None if Agent class is unavailable or build fails.
    """
    # Check if Agent class is available (due to potential import error)
    if Agent is None or not callable(Agent):
        print("Error: Agent class is not available. Cannot build agent.")
        return None

    enabled_tools_funcs = []
    for t in available_tools:
        if t.get("enabled", True):
            tool_func = t.get("func")
            if callable(tool_func):
                # Ensure the function has the 'name' attribute expected by the agent framework
                if not hasattr(tool_func, 'name') or not tool_func.name:
                    print(f"Warning: Tool function for '{t.get('name')}' is missing the 'name' attribute. Setting it to display name.")
                    setattr(tool_func, 'name', t.get('name'))
                enabled_tools_funcs.append(tool_func)
            else:
                print(f"Warning: Tool '{t.get('name')}' enabled but function is not callable or missing. Skipping.")

    if system_prompt_override:
        system_prompt = system_prompt_override
    else:
        # Generate system prompt based on available tools
        descriptions = []
        for t in available_tools:
            if t.get("enabled", True) and callable(t.get("func")):
                descriptions.append(f"- {t.get('description', 'No description')}")
        
        system_prompt = f"""
        You are a helpful assistant with the following tools:
        {'\n'.join(descriptions)}
        
        Follow these rules:
        1. Use tools only when they are relevant to the task
        2. Provide clear explanations for your actions
        3. If unsure, ask for clarification
        """

    try:
        # Create the agent with the system prompt and tools
        agent = Agent(
            name="Assistant",
            instructions=system_prompt,
            tools=enabled_tools_funcs
        )
        print(f"Successfully built agent with {len(enabled_tools_funcs)} enabled tools.")
        return agent
    except Exception as e:
        print(f"Error building agent: {e}")
        print(traceback.format_exc())
        return None
