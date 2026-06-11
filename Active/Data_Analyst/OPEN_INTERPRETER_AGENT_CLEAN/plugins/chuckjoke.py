"""
A plugin to fetch a random Chuck Norris joke from a free API.
"""

PLUGIN_NAME = "chuckjoke"
PLUGIN_DESCRIPTION = "Fetches a random Chuck Norris joke from the free API at api.chucknorris.io."
PLUGIN_ARGS = "none"  # This plugin does not require any arguments.

def run(interpreter, args):
    import requests
    try:
        # Fetch a random Chuck Norris joke.
        response = requests.get("https://api.chucknorris.io/jokes/random")
        if response.status_code == 200:
            data = response.json()
            joke = data.get("value", "No joke found.")
            # Print the joke to the console (optional).
            print(f"Chuck Norris Joke: {joke}")
            return joke
        else:
            error_msg = f"Failed to fetch joke. Status code: {response.status_code}"
            print(error_msg)
            return error_msg
    except Exception as e:
        error_msg = f"Error fetching joke: {e}"
        print(error_msg)
        return error_msg
