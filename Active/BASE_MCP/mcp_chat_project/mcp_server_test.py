# mcp_server_test.py
import sys
import json
import time
import traceback

def log_stderr(*args, **kwargs):
    """ Helper to print debug messages to stderr """
    print(*args, file=sys.stderr, flush=True, **kwargs)

def main():
    # 1. Send the MCP Handshake immediately
    handshake = {"mcp": "1.0"}
    print(json.dumps(handshake), flush=True)
    log_stderr("TEST SERVER: Sent handshake:", handshake)

    # 2. Define our simple tool
    tools = [
        {
            "name": "test_echo",
            "description": "A simple echo tool for testing.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "The message to echo back."
                    }
                },
                "required": ["message"]
            }
        }
    ]

    # 3. Main loop reading requests from stdin
    log_stderr("TEST SERVER: Waiting for requests on stdin...")
    while True:
        line = sys.stdin.readline()
        if not line:
            log_stderr("TEST SERVER: Stdin closed, exiting.")
            break

        log_stderr(f"TEST SERVER: Received line: {line.strip()}")
        request = None
        req_id = None
        try:
            request = json.loads(line)
            req_id = request.get("id")

            # --- NEW: Handle initialize ---
            if request.get("method") == "initialize":
                 log_stderr("TEST SERVER: Handling initialize request")
                 # Respond with minimal successful initialization result
                 initialize_result = {
                     "protocolVersion": "2024-11-05", # Echo back requested version or state supported one
                     "capabilities": {}, # Echo back empty capabilities for simplicity
                     "serverInfo": {
                         "name": "MCP Test Server",
                         "version": "0.0.1"
                     }
                 }
                 response = {
                     "jsonrpc": "2.0",
                     "id": req_id,
                     "result": initialize_result
                 }
            # --- End NEW ---
            elif request.get("method") == "list_tools":
                log_stderr("TEST SERVER: Handling list_tools request")
                response = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"tools": tools}
                }
            elif request.get("method") == "call_tool":
                log_stderr("TEST SERVER: Handling call_tool request")
                tool_name = request.get("params", {}).get("name")
                arguments = request.get("params", {}).get("arguments", {})

                if tool_name == "test_echo":
                    message = arguments.get("message", "No message provided")
                    result = {"echo_response": f"You said: {message}"}
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": result
                    }
                    log_stderr(f"TEST SERVER: Echoing '{message}'")
                else:
                    log_stderr(f"TEST SERVER: Unknown tool '{tool_name}' requested")
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32601, "message": f"Method not found: Unknown tool '{tool_name}'"}
                    }
            elif request.get("method") == "shutdown":
                 log_stderr("TEST SERVER: Received shutdown request.")
                 break
            else:
                log_stderr(f"TEST SERVER: Unknown method '{request.get('method')}'")
                response = {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": "Method not found"}
                }

            print(json.dumps(response), flush=True)
            log_stderr("TEST SERVER: Sent response:", response)

        except json.JSONDecodeError:
            log_stderr("TEST SERVER: Failed to decode JSON:", line.strip())
            error_response = {
                "jsonrpc": "2.0",
                "id": None, 
                "error": {"code": -32700, "message": "Parse error"}
            }
            print(json.dumps(error_response), flush=True)
        except Exception as e:
            log_stderr(f"TEST SERVER: Error handling request: {e}")
            log_stderr(traceback.format_exc())
            error_response = {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": f"Internal error: {e}"}
            }
            print(json.dumps(error_response), flush=True)

if __name__ == "__main__":
    main()
