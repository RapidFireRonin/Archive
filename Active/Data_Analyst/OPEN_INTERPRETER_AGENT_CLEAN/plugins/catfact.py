"""Plugin Template"""

PLUGIN_NAME = "new_plugin"
PLUGIN_DESCRIPTION = "Describe your plugin here."
PLUGIN_ARGS = "arg1, arg2"

def run(interpreter, args):
    # Your plugin code here
    print("Running new plugin with args:", args)
    return "Plugin executed."
