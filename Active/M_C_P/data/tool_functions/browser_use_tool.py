from agents import function_tool
from browser_use import Agent as BrowserAgent
from langchain_openai import ChatOpenAI
import os
import asyncio
import traceback
from dotenv import load_dotenv

load_dotenv()  # Load keys like OPENAI_API_KEY

@function_tool
async def browser_use_tool(task: str) -> str:
    """
    Executes a web automation task using browser-use (Playwright + LLM).
    Example: 'Search Wikipedia for Indiana Jones Legos'
    """
    try:
        print(f"[Browser Tool] Task received: {task}")
        llm = ChatOpenAI(
            model="gpt-4o",
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )

        agent = BrowserAgent(
            task=task,
            llm=llm,
        )

        await agent.run()
        return "Browser task completed. Check browser or logs for result."

    except Exception as e:
        err = f"[Browser Tool] ERROR: {e}\n{traceback.format_exc()}"
        print(err)
        return f"Browser automation failed: {e}"
