"""
A plugin to fetch current weather information for a given location using wttr.in.
"""

PLUGIN_NAME = "weather"
PLUGIN_DESCRIPTION = "Fetches current weather for a specified location using wttr.in (no API key required)."
PLUGIN_ARGS = "location (optional)"  # Expects a location name (e.g., London). Defaults to 'London'.

def run(interpreter, args):
    import requests
    # Determine the location to query. Default is "London" if none provided.
    if args and len(args) > 0:
        location = args[0]
    else:
        location = "London"
    
    # wttr.in returns a concise weather summary when using format=3.
    url = f"https://wttr.in/{location}?format=3"
    
    try:
        response = requests.get(url)
        if response.status_code == 200:
            weather_info = response.text.strip()
            message = f"Weather for {location}: {weather_info}"
            print(message)
            return message
        else:
            error_msg = f"Failed to fetch weather info. Status code: {response.status_code}"
            print(error_msg)
            return error_msg
    except Exception as e:
        error_msg = f"Error fetching weather info: {e}"
        print(error_msg)
        return error_msg
