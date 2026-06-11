# utils/config.py
import os
from dotenv import load_dotenv

# Load environment variables from a .env file if it exists
load_dotenv()

def get_openai_api_key():
    """Retrieves the OpenAI API key from environment variables."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Warning: OPENAI_API_KEY environment variable not set.")
        # In a real app, you might raise an error or prompt the user
    return api_key

# You could add other configuration settings here if needed
