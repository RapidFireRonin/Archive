from smolagents import CodeAgent, LiteLLMModel, DuckDuckGoSearchTool, ManagedAgent
import os

api_key = os.getenv("OPENAI_API_KEY")
if api_key:
    print("API Key retrieved successfully.")
else:
    print("Error: API Key not found. Make sure it's set in the environment variables.")

model = LiteLLMModel(model_id="o3-mini", api_key=api_key)

web_agent = CodeAgent(tools=[DuckDuckGoSearchTool()], model=model)

managed_web_agent = ManagedAgent(
    agent=web_agent,
    name="web_search",
    description="Runs web searches for you. Give it your query as an argument."
)

manager_agent = CodeAgent(
    tools=[], model=model, managed_agents=[managed_web_agent]
)

manager_agent.run("what tax changes are there in 2025?")