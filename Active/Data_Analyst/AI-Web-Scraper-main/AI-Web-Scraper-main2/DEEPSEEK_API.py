# DEEPSEEK_API.py

import os
import requests
import json
import time
import random

def ask_deepseek(prompt: str) -> str:
    """
    Sends a prompt to DeepSeek's API and returns the assistant's response text.
    Implements response validation and retry logic to handle intermittent API issues.
    Requires the DEEPSEEK_API_KEY environment variable to be set.
    """
    # Retrieve API key from environment variables
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY environment variable is not set.")

    # Define the DeepSeek API endpoint
    api_url = "https://api.deepseek.com/v1/chat/completions"  # Replace with actual endpoint

    # Set up headers
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    # Define the payload
    payload = {
        "model": "deepseek-chat",  # Ensure this is the correct model name as per DeepSeek's documentation
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7
    }

    max_retries = 5
    backoff_factor = 0.5  # Initial delay of 0.5 seconds
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(api_url, headers=headers, json=payload, timeout=60)
            print(f"[DEBUG] DeepSeek API Response Status Code: {response.status_code}")
            print(f"[DEBUG] DeepSeek API Response Headers: {response.headers}")
            print(f"[DEBUG] DeepSeek API Response Body: {response.text}")  # Raw response

            # Raise an HTTPError if the response was unsuccessful
            response.raise_for_status()

            # Read and strip the response text
            response_text = response.text.strip()

            # Handle empty responses
            if not response_text:
                raise ValueError("Received empty response from DeepSeek API.")

            # Handle SSE keep-alive comments
            if response_text.startswith(':'):
                raise ValueError("Received SSE keep-alive comment from DeepSeek API.")

            # Attempt to parse JSON
            response_json = response.json()
            print(f"[DEBUG] Parsed DeepSeek Response JSON: {response_json}")

            # Extract the assistant's reply
            return response_json['choices'][0]['message']['content']

        except (requests.exceptions.RequestException, ValueError) as e:
            print(f"[ERROR] Attempt {attempt} - {e}")
            if attempt == max_retries:
                print(f"[ERROR] Max retries reached. Failed to get a valid response from DeepSeek API.")
                raise
            else:
                # Calculate exponential backoff delay with some jitter
                delay = backoff_factor * (2 ** (attempt - 1)) + random.uniform(0, 0.1)
                print(f"[INFO] Retrying in {delay:.2f} seconds...")
                time.sleep(delay)
        except json.JSONDecodeError as json_err:
            print(f"[ERROR] JSON decode error: {json_err}")
            print(f"[ERROR] Response Body: {response.text}")
            raise
        except Exception as err:
            print(f"[ERROR] Other error occurred: {err}")
            raise

def main():
    """
    Minimal demo usage of ask_deepseek. Run this file directly:
      python DEEPSEEK_API.py
    """
    test_prompt = "Hello DeepSeek! Can you summarize the current state of AI in a few sentences?"
    print("[DEBUG] Sending prompt:\n", test_prompt)

    try:
        reply = ask_deepseek(test_prompt)
        print("\n=== DeepSeek Response ===")
        print(reply)
    except Exception as ex:
        print("[ERROR] Something went wrong:", ex)

if __name__ == "__main__":
    main()
