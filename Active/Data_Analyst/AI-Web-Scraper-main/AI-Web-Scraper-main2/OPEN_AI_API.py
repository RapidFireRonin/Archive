# OPEN_AI_API.py
import os
import openai

def ask_gpt4(prompt: str) -> str:
    """
    Sends a prompt to OpenAI's GPT-4 model and returns the assistant's response text.
    Requires the OPENAI_API_KEY environment variable to be set.
    """
    # 1) Retrieve your API key from the environment
    openai.api_key = os.environ.get("OPENAI_API_KEY")
    
    if not openai.api_key:
        raise ValueError("OPENAI_API_KEY environment variable is not set.")

    # 2) Create a chat completion request to the GPT-4 model
    try:
        response = openai.chat.completions.create(
            model="gpt-4o",  # GPT-4 model endpoint
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7
        )
    except Exception as e:
        print("[ERROR] Failed to query GPT-4:", e)
        raise

    # 3) Extract the assistant's reply
    return response.choices[0].message.content

def main():
    """
    Minimal demo usage of ask_gpt4. Run this file directly:
      python OPEN_AI_API.py
    """
    test_prompt = "Hello GPT-4! Can you summarize the current state of AI in a few sentences?"
    print("[DEBUG] Sending prompt:\n", test_prompt)
    
    try:
        reply = ask_gpt4(test_prompt)
        print("\n=== GPT-4 Response ===")
        print(reply)
    except Exception as ex:
        print("[ERROR] Something went wrong:", ex)

if __name__ == "__main__":
    main()
