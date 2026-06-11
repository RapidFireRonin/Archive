from fastapi import FastAPI
from fastapi.responses import StreamingResponse, JSONResponse
import os
import sys
import importlib.util
import importlib
from interpreter import interpreter

app = FastAPI()

def load_local_extensions():
    """
    Dynamically load local extension commands from a file named 'local_extensions.py'
    located in the same directory. The module should define a register() function that returns
    a dictionary mapping command strings to callable functions.
    """
    ext_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "local_extensions.py")
    if os.path.exists(ext_path):
        spec = importlib.util.spec_from_file_location("local_extensions", ext_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        # Reload module to reflect any changes made to the file
        module = importlib.reload(module)
        if hasattr(module, "register"):
            return module.register()
    return {}

@app.get("/chat")
def chat_endpoint(message: str = ""):
    """
    Chat endpoint that processes incoming messages. If the message starts with a command
    recognized by a local extension (loaded dynamically), it executes that function.
    Otherwise, it falls back to using interpreter.chat() with streaming.
    """
    # Dynamically load local extension commands from local_extensions.py
    extensions = load_local_extensions()
    lower_msg = message.lower().strip()
    if lower_msg:
        # Check if the message starts with any registered command
        for cmd, func in extensions.items():
            if lower_msg.startswith(cmd.lower()):
                try:
                    result = func(message)
                    return JSONResponse(content={"result": result})
                except Exception as e:
                    return JSONResponse(content={"error": str(e)}, status_code=500)
    # Fall back to interpreter chat streaming if no extension command applies
    def event_stream():
        for result in interpreter.chat(message, stream=True):
            yield f"data: {result}\n\n"
    return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.get("/history")
def history_endpoint():
    """
    Returns the conversation history from the interpreter.
    """
    return JSONResponse(content=interpreter.messages)