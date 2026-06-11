#!/usr/bin/env python
import subprocess
import tempfile

from langchain.chat_models import ChatOpenAI
from langchain.prompts.chat import ChatPromptTemplate, SystemMessagePromptTemplate

def generate_code(problem: str, error_history: str = "") -> str:
    """
    Generates Python code to solve the given problem.
    If previous error messages exist, they are included in the prompt.
    """
    if error_history:
        prompt_text = (
            f"Generate Python code to solve the problem: {problem}\n\n"
            f"Previous errors:\n{error_history}"
        )
    else:
        prompt_text = f"Generate Python code to solve the problem: {problem}"

    # Build a chat prompt from a system message template
    prompt_template = ChatPromptTemplate.from_messages([
        SystemMessagePromptTemplate.from_template(prompt_text)
    ])
    
    chat = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0)
    
    # Format the prompt and get the list of messages
    messages = prompt_template.format_prompt().to_messages()
    
    # Get the response from the model
    response = chat(messages)
    
    # Return the content of the first response
    return response.choices[0].message.content

def execute_code(code: str) -> str:
    """
    Executes the given Python code by writing it to a temporary file
    and running it with the system Python interpreter.
    """
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as tmp:
        tmp.write(code)
        tmp_filename = tmp.name

    try:
        result = subprocess.run(
            ["python", tmp_filename],
            capture_output=True,
            text=True,
            timeout=10  # seconds
        )
        return result.stdout + result.stderr
    except Exception as e:
        return str(e)

def check_error(result: str) -> dict:
    """
    Checks if the execution result contains an error by searching for 'Traceback'.
    Returns a dict with the output or error and a success flag.
    """
    if "Traceback" in result:
        return {"error": result, "success": False}
    else:
        return {"output": result, "success": True}

def retry_code_execution(problem: str, max_retries: int = 3) -> str:
    """
    Attempts to generate and execute code for the problem up to max_retries times.
    It appends error messages to the prompt on subsequent attempts.
    """
    error_history = ""
    for _ in range(max_retries):
        code = generate_code(problem, error_history)
        result = execute_code(code)
        check = check_error(result)
        if check["success"]:
            return check["output"]
        else:
            error_history += f"{result}\n"
    return "I don't know"

def main():
    problem = "What is 2 + 2?"
    output = retry_code_execution(problem)
    print("Final Output:")
    print(output)

if __name__ == "__main__":
    main()
