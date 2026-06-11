import json
import os

AGENTS_FILE = os.path.join(os.path.dirname(__file__), 'agents.json')

def load_agents():
    if not os.path.exists(AGENTS_FILE):
        return []
    with open(AGENTS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_agents(agents):
    with open(AGENTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(agents, f, indent=2)

def add_agent(agent):
    agents = load_agents()
    agents.append(agent)
    save_agents(agents)

def update_agent(index, new_agent):
    agents = load_agents()
    agents[index] = new_agent
    save_agents(agents)

def delete_agent(index):
    agents = load_agents()
    agents.pop(index)
    save_agents(agents)
