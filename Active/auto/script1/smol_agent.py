from smolagents import CodeAgent, InferenceClientModel
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize the agents
coding_agent = CodeAgent(tools=[], model=InferenceClientModel())

# Create a composite agent that can use both coding and web capabilities
composite_agent = coding_agent

def main():
    # Example usage of the agent
    print("\n=== Code Generation Example ===")
    code_task = "Write a Python function to calculate the factorial of a number"
    result = composite_agent.run(task=code_task)
    print(f"\nGenerated code:\n{result}")

    print("\n=== Web Search Example ===")
    web_task = "What is the latest Python version?"
    result = composite_agent.run(task=web_task)
    print(f"\nSearch result:\n{result}")

if __name__ == "__main__":
    main()
