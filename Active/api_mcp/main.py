# test_mcp.py
from fastapi_mcp import FastApiMCP
from fastapi import FastAPI
import inspect
import sys

print(f"Python executable: {sys.executable}") # Show which python is running this
print(f"Inspecting FastApiMCP from: {FastApiMCP.__file__}") # Show where the class is loaded from
print(f"\nInspecting FastApiMCP.__init__ parameters:")
try:
    sig = inspect.signature(FastApiMCP.__init__)
    params = sig.parameters.keys()
    print(params)
    if 'base_url' in params:
        print("\n>>> 'base_url' IS a valid parameter for __init__.")
    else:
        print("\n>>> 'base_url' IS NOT a valid parameter for __init__.")
except Exception as e:
     print(f"Could not inspect __init__: {e}")

# Try instantiating with base_url
print("\nAttempting instantiation with base_url...")
try:
    app = FastAPI()
    mcp = FastApiMCP(app, base_url="http://example.com")
    print(">>> Instantiation with base_url SUCCEEDED.")
except TypeError as e:
    print(f">>> Instantiation with base_url FAILED: {e}")
except Exception as e:
    print(f">>> Other error during instantiation: {e}")