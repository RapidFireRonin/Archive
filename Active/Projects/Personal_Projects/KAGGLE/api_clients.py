### **api_clients.py**
import os
import logging
import openai
from dotenv import load_dotenv
load_dotenv()

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')

# OpenAI API Client
def generate_content_chatgpt(prompt, system_message=None, max_tokens=500):
    openai.api_key = OPENAI_API_KEY

    logging.info(f"Generating content with OpenAI for prompt: {prompt[:50]}...")

    # Define the model
    MODEL = 'gpt-4o'

    try:
        # Log inputs
        logging.debug(f"OpenAI API inputs - System Message: {system_message}, Max Tokens: {max_tokens}")

        # Make the API call
        response = openai.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system_message or ""},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=max_tokens
        )
        # Return the response
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error generating content: {str(e)}"

# Anthropic API Client
def generate_content_claude(prompt, system_message=None, max_tokens=500):
    import anthropic
    client = anthropic.Client(api_key=ANTHROPIC_API_KEY)

    try:
        # Set default system message if none provided
        if not system_message:
            system_message = "You are a helpful assistant that generates plain text content based on user prompts. Do not include any emojis, icons, or special formatting."

        # Define the model and make the API call
        full_prompt = f"{anthropic.HUMAN_PROMPT} {system_message}\n{prompt}{anthropic.AI_PROMPT}"

        response = client.completions.create(
            model='claude-v1',
            prompt=full_prompt,
            max_tokens_to_sample=max_tokens,
            temperature=0.7
        )
        # Return the response
        return response.completion.strip()
    except Exception as e:
        return f"Error generating content: {str(e)}"