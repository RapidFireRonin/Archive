from langchain.chat_models import ChatOpenAI
from browser_use import Agent
from dotenv import load_dotenv
import asyncio
import sys

load_dotenv()

async def main():
    # Get natural language prompt from command-line, or use default task
    if len(sys.argv) > 1:
        prompt_task = " ".join(sys.argv[1:])
    else:
        prompt_task = "Go to Reddit, search for 'browser-use', click on the first post and return the first comment."
    
    llm = ChatOpenAI(model="gpt-4o")
    agent = Agent(task=prompt_task, llm=llm)
    result = await agent.run()
    print(result)

if __name__ == "__main__":
    asyncio.run(main())