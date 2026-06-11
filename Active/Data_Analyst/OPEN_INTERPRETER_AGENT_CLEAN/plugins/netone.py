"""
A plugin to open a specified URL in the default web browser.
"""

PLUGIN_NAME = "openurl"
PLUGIN_DESCRIPTION = (
    "Opens a specified URL in your default web browser. "
    "If no URL is provided, it opens https://www.google.com."
)
PLUGIN_ARGS = "url"

def run(interpreter, args):
    import webbrowser
    # Determine which URL to open
    if args and len(args) > 0:
        url = args[0]
    else:
        url = "https://www.wikipedia.com"
    
    try:
        webbrowser.open(url)
        message = f"Successfully opened URL: {url}"
        print(message)
        return message
    except Exception as e:
        error_msg = f"Failed to open URL: {e}"
        print(error_msg)
        return error_msg
