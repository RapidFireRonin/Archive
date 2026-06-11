import os
import requests

def get_api_key():
    # Try both 'openai_api_key' and 'GPT4O_API_KEY' for compatibility
    return os.environ.get('openai_api_key') or os.environ.get('GPT4O_API_KEY')


def chat_with_character(character, scene, player_message, tells=None):
    """
    Sends a prompt to GPT-4o for the character's response.
    :param character: dict with keys 'name', 'relationship', 'infected', 'tells'
    :param scene: dict with scene context
    :param player_message: string, what the player said
    :param tells: optional list of tells for this character
    :return: string, character's reply
    """
    api_key = get_api_key()
    if not api_key:
        return "[Error: No API key found. Please set the environment variable 'openai_api_key' or 'GPT4O_API_KEY'.]"
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    system_prompt = f"You are roleplaying as {character['name']}, the protagonist's {character['relationship']}.\n"
    if character.get('description'):
        system_prompt += f"Character description: {character['description']}\n"
    if character.get('infected'):
        system_prompt += "You are secretly infected by aliens.\n"
    if tells:
        system_prompt += f"Your 'tells': {', '.join(tells)}.\n"
    # Add protagonist info if present
    protagonist = scene.get('protagonist') or ''
    protagonist_desc = scene.get('protagonist_description') or ''
    if protagonist:
        system_prompt += f"Protagonist: {protagonist}. "
    if protagonist_desc:
        system_prompt += f"Protagonist description: {protagonist_desc}. "
    # Add scene context
    system_prompt += f"Scene: {scene.get('name', '')}. {scene.get('description', '')}\n"
    if scene.get('choices'):
        system_prompt += f"Choices available to the player: {', '.join(scene['choices'])}.\n"
    system_prompt += "Respond in character, keeping your secret if infected."

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": player_message}
    ]
    payload = {
        "model": "gpt-4o",
        "messages": messages,
        "max_tokens": 120,
        "temperature": 0.8
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=20)
        if resp.status_code == 200:
            data = resp.json()
            return data['choices'][0]['message']['content'].strip()
        else:
            return f"[Error: {resp.status_code} {resp.text}]"
    except Exception as e:
        return f"[Error: Exception during API call: {e}]"
