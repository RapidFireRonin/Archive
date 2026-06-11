
import asyncio, os
from dotenv import load_dotenv
load_dotenv()
if not os.getenv("OPENAI_API_KEY"): print("FATAL ERROR: OPENAI_API_KEY is not set.")
else:
    from browser_use import Agent
    from browser_use.llm import ChatOpenAI
    async def main():
        agent = Agent(task="Search for 'eBay' and gather information about the site.", llm=ChatOpenAI(model="gpt-4o", temperature=0.0))
        await agent.run()
    if __name__ == "__main__": asyncio.run(main())
