import os
import subprocess
from pydantic_ai.agent import Agent

from dotenv import load_dotenv
import requests

load_dotenv()

BRAVE_API_KEY = os.getenv("BRAVE_API_KEY")

import asyncio

async def main():
    agent = Agent('openai:gpt-4o')  # Or another model you have credentials for

    @agent.tool_plain(docstring_format='google', require_parameter_descriptions=True)
    def terminal(command: str) -> str:
        """Run a shell command and return its output.

        Args:
            command: The shell command to run.
        """
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=60)
            return result.stdout + result.stderr
        except Exception as e:
            return str(e)

    @agent.tool_plain(docstring_format='google', require_parameter_descriptions=True)
    def code_execution(script_path: str) -> str:
        """Run a local Python script and return its output.

        Args:
            script_path: The path to the Python script to run.
        """
        try:
            result = subprocess.run(["python", script_path], capture_output=True, text=True, timeout=60)
            return result.stdout + result.stderr
        except Exception as e:
            return str(e)

    @agent.tool_plain(docstring_format='google', require_parameter_descriptions=True)
    def brave_search(query: str) -> str:
        """Search the web using Brave Search API.

        Args:
            query: The search query to send to Brave.
        """
        if not BRAVE_API_KEY:
            return "No BRAVE_API_KEY set."
        url = "https://api.search.brave.com/res/v1/web/search"
        headers = {"Accept": "application/json", "X-Subscription-Token": BRAVE_API_KEY}
        params = {"q": query, "count": 3}
        resp = requests.get(url, headers=headers, params=params)
        if resp.status_code == 200:
            return resp.text
        else:
            return f"Brave API error: {resp.status_code} {resp.text}"

    print("AI Agent ready. Type your message (or 'exit' to quit):")
    while True:
        user_input = input("You: ")
        if user_input.strip().lower() == "exit":
            break
        response = await agent.run(user_input)
        print(f"Agent: {getattr(response, 'output', response)}")

if __name__ == "__main__":
    asyncio.run(main())
