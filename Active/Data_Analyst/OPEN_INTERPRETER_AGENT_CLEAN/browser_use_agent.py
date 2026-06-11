import sys
import asyncio
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from browser_use import Agent

load_dotenv()

def main():
    if len(sys.argv) < 2:
        print("Usage: python browser_use_agent.py '<task>'")
        sys.exit(1)
    task = sys.argv[1]  # Require a natural language task from the user.
    # Create the agent with exactly what you provide.
    agent = Agent(
        task=task,
        llm=ChatOpenAI(model="gpt-4o"),
    )
    # Await the asynchronous run() method using asyncio.run
    result = asyncio.run(agent.run())
    print(result)
    return result

if __name__ == '__main__':
    main()
