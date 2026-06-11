#!/usr/bin/env python
import os
import sys
from interpreter import interpreter

def run_agent(prompt, agent_id, debug_mode=False):
    # Set up API key and model.
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        interpreter.llm.api_key = api_key
    else:
        print("Warning: OPENAI_API_KEY environment variable is not set.", flush=True)
    interpreter.llm.model = "o3-mini"
    
    # Reset conversation history.
    interpreter.messages = []
    
    try:
        # Generate the complete output (non-streaming mode).
        output = interpreter.chat(prompt, display=False, stream=False)
        
        if debug_mode:
            print(f"[Agent {agent_id}] {output}", flush=True)
        else:
            # If the output is a list, join only the 'content' fields from messages where role is 'assistant'
            if isinstance(output, list):
                final_text = " ".join(
                    item.get("content", "").strip()
                    for item in output
                    if isinstance(item, dict) and item.get("role") == "assistant" and "content" in item
                )
            elif isinstance(output, dict) and "content" in output:
                final_text = output["content"]
            else:
                final_text = str(output)
            print(f"[Agent {agent_id}] {final_text}", flush=True)
    except Exception as e:
        print(f"[Agent {agent_id}] Error: {str(e)}", flush=True)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python agent_runner.py <prompt> <agent_id> [debug_mode]", flush=True)
        sys.exit(1)
    prompt = sys.argv[1]
    agent_id = sys.argv[2]
    debug_mode = False
    if len(sys.argv) >= 4 and sys.argv[3].lower() == "true":
        debug_mode = True
    run_agent(prompt, agent_id, debug_mode)
