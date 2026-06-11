# core/agent_manager.py
import json
from pathlib import Path
from typing import List, Optional, Dict

from .models import AgentDefinition

DATA_DIR = Path(__file__).parent.parent / "data"
AGENTS_JSON_PATH = DATA_DIR / "agents.json"

# Ensure data directory exists
DATA_DIR.mkdir(exist_ok=True)

class AgentManager:
    def __init__(self):
        self.agents: Dict[str, AgentDefinition] = self._load_agents()

    def _load_agents(self) -> Dict[str, AgentDefinition]:
        if not AGENTS_JSON_PATH.exists():
            return {}
        try:
            with open(AGENTS_JSON_PATH, 'r') as f:
                agents_data = json.load(f)
            # Validate and reconstruct AgentDefinition objects
            valid_agents = {}
            for name, data in agents_data.items():
                 try:
                      valid_agents[name] = AgentDefinition(**data)
                 except Exception as e: # Catch Pydantic validation errors etc.
                      print(f"Warning: Could not load agent '{name}'. Invalid data: {e}")
            return valid_agents
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading agents from {AGENTS_JSON_PATH}: {e}")
            return {} # Return empty if file is corrupt or unreadable

    def _save_agents(self):
        try:
            # Serialize AgentDefinition objects back to dicts for JSON
            agents_data = {name: agent.model_dump() for name, agent in self.agents.items()}
            with open(AGENTS_JSON_PATH, 'w') as f:
                json.dump(agents_data, f, indent=4)
        except IOError as e:
            print(f"Error saving agents to {AGENTS_JSON_PATH}: {e}")

    def get_agent_definition(self, name: str) -> Optional[AgentDefinition]:
        return self.agents.get(name)

    def get_all_agent_definitions(self) -> List[AgentDefinition]:
        return list(self.agents.values())

    def add_or_update_agent(self, agent_def: AgentDefinition) -> bool:
        if not agent_def.name:
             print("Error: Agent name cannot be empty.")
             return False
        if not agent_def.name.isidentifier(): # Check if valid identifier
             print(f"Error: Agent name '{agent_def.name}' is not a valid Python identifier.")
             return False

        self.agents[agent_def.name] = agent_def
        self._save_agents()
        print(f"Agent '{agent_def.name}' added/updated successfully.")
        return True

    def delete_agent(self, name: str) -> bool:
        if name in self.agents:
            del self.agents[name]
            self._save_agents()
            print(f"Agent '{name}' deleted successfully.")
            return True
        else:
            print(f"Error: Agent '{name}' not found for deletion.")
            return False
