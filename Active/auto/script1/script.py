import os
import eel
from dotenv import load_dotenv
from smolagents import CodeAgent, DuckDuckGoSearchTool, LiteLLMModel
import inspect
from smolagents.tools import Tool as SmolToolBase
import tools

# Load environment and check API key
load_dotenv()
if not os.getenv("OPENAI_API_KEY"):
    print("ERROR: OPENAI_API_KEY not set.")
    exit()

# Initialize agent as before
model = LiteLLMModel(model_id="openai/gpt-4o")
custom_tools_list = []
for name, obj in inspect.getmembers(tools):
    if inspect.isclass(obj) and issubclass(obj, SmolToolBase) and obj is not SmolToolBase:
        custom_tools_list.append(obj())

agent = CodeAgent(
    tools=[DuckDuckGoSearchTool(), *custom_tools_list],
    model=model,
    add_base_tools=True,
    additional_authorized_imports=['requests', 'bs4', 'pyautogui', 'pywinauto','PIL.*'],
    planning_interval=1
)

# Eel setup
eel.init('web')
is_first_turn = True

@eel.expose
def process_input(user_input):
    global is_first_turn
    if is_first_turn:
        agent_message = agent.run(user_input)
        is_first_turn = False
    else:
        agent_message = agent.run(user_input, reset=False)
        
    # Ensure the return value is always a string
    return str(agent_message) if agent_message is not None else ""

# Start the Eel app
eel.start('index.html', size=(700, 600))

#print(agent.memory.steps)

