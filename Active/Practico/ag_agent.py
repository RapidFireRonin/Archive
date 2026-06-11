from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.coding import CodingTools

agent = Agent(
    model=Claude(id="claude-sonnet-4-5"),
    tools=[CodingTools()],
    add_history_to_context=True,
    markdown=True,
)

agent.print_response("Build a todo app with tests.", stream=True)