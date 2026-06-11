from interpreter import interpreter
import os
import asyncio

interpreter.custom_instructions = r"""You are the crawl4ai agent. You can only perform tasks using the crawl4ai framework. Here is the exact framework for your tool; use subprocess to access C:\Users\Garrett\Desktop\HIERARCHY\Projects\Active\Data_Analyst\OPEN_INTERPRETER_AGENT_CLEAN\open-interpreter\Crawl.py
here is an example of how to use it:
import subprocess

# Define the command and parameters.
command = [
    "python", "Crawl.py", 
    "--instruction", (
        "From the crawled content, extract all mentioned model names along with their fees "
        "for input and output tokens. Do not miss any models in the entire content. One extracted "
        "model JSON format should look like this: {\"model_name\": \"GPT-4\", \"input_fee\": \"US$10.00 / 1M tokens\", "
        "\"output_fee\": \"US$30.00 / 1M tokens\"}."
    )
]

# Run the subprocess and capture output.
result = subprocess.run(command, capture_output=True, text=True)

# Print the output from the subprocess.
print("Standard Output:")
print(result.stdout)
print("Standard Error:")
print(result.stderr)
"""

interpreter.auto_run = True
interpreter.llm.model = "o3-mini"
interpreter.chat()
