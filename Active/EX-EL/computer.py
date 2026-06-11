import base64
import io
import time
from openai import OpenAI
from PIL import ImageGrab
import pyautogui # For controlling mouse and keyboard

# --- IMPORTANT SAFETY WARNING ---
# This script gives an AI model control over your mouse and keyboard.
# It is strongly recommended to run this in a sandboxed environment
# or a virtual machine to prevent any unintended actions.
# Review the model's planned actions carefully.
# You can stop the script at any time by pressing Ctrl+C in the terminal.
# ---

# --- Helper Functions ---

def take_screenshot(resize_dims=(1280, 720)):
    """Takes a screenshot, resizes it, and returns it as a base64 encoded string."""
    print("Taking a screenshot...")
    try:
        screenshot = ImageGrab.grab()
        screenshot = screenshot.resize(resize_dims)
        buffer = io.BytesIO()
        screenshot.save(buffer, format="PNG")
        b64_string = base64.b64encode(buffer.getvalue()).decode("utf-8")
        print("Screenshot successful.")
        return b64_string
    except Exception as e:
        print(f"Error taking screenshot: {e}")
        return None

def execute_action(action):
    """Executes a computer action provided by the model."""
    action_type = action.type
    print(f"Executing action: {action_type}")
    
    try:
        if action_type == 'click':
            x, y = action.x, action.y
            click_description = getattr(action, 'text', 'No description')
            print(f"Clicking at ({x}, {y}) - Description: {click_description}")
            pyautogui.click(x, y)
        
        elif action_type == 'type':
            text_to_type = action.text
            print(f"Typing: '{text_to_type}'")
            pyautogui.typewrite(text_to_type, interval=0.05)
            
        elif action_type == 'scroll':
            x, y = action.x, action.y
            scroll_x, scroll_y = action.scroll_x, action.scroll_y
            print(f"Scrolling at ({x}, {y}) with offsets (x={scroll_x}, y={scroll_y})")
            pyautogui.moveTo(x, y)
            pyautogui.scroll(int(scroll_y)) # PyAutoGUI scroll is vertical
            
        elif action_type == 'keypress':
            # This is a simplified handler. You may need to map more keys.
            key_name = action.key.lower()
            print(f"Pressing key: '{key_name}'")
            pyautogui.press(key_name)
        
        else:
            print(f"Unhandled action type: {action_type}")
            
        time.sleep(1) # Wait a moment for the UI to update after an action
        
    except Exception as e:
        print(f"Error executing action {action_type}: {e}")

# --- Main Script ---

def main():
    """Main function to run the computer agent loop."""
    client = OpenAI()
    
    # Get user's command
    user_prompt = input("Please enter the command for the computer agent: ")
    if not user_prompt:
        print("No command entered. Exiting.")
        return

    # The conversation history. We will modify this list in place.
    conversation = [{
        "role": "user",
        "content": [
            {
                "type": "input_text",
                "text": user_prompt
            }
        ]
    }]

    # Define the tool for the API call
    tools = [{
        "type": "computer_use_preview",
        "display_width": 1280,
        "display_height": 720,
        "environment": "windows" # Change to "mac" or "linux" if needed
    }]
    
    # Safety countdown
    print("\nStarting agent in 5 seconds. Press Ctrl+C to cancel.")
    for i in range(5, 0, -1):
        print(f"{i}...", end="", flush=True)
        time.sleep(1)
    print("\nAgent started.")

    MAX_STEPS = 15

    for i in range(MAX_STEPS):
        print(f"\n--- Step {i + 1} ---")
        
        response = client.responses.create(
            model="computer-use-preview",
            input=conversation,
            tools=tools,
            truncation="auto"
        )

        if not response.output:
            print("Model finished without providing an action. Exiting.")
            break

        has_action = False
        for item in response.output:
            if item.type == 'reasoning':
                summary = item.summary[0].text if item.summary else "No summary"
                print(f"Model reasoning: {summary}")
            
            elif item.type == 'computer_call':
                has_action = True
                execute_action(item.action)
                
                # After any action, provide the visual result
                screenshot_b64 = take_screenshot()
                if not screenshot_b64:
                    has_action = False # End the loop if screenshot fails
                    break
                
                new_screenshot_message = {
                    "role": "user",
                    "content": [{
                        "type": "input_image",
                        "image_url": f"data:image/png;base64,{screenshot_b64}",
                    }]
                }
                
                # Find and replace the last image message, or append if none exists
                last_image_index = -1
                for j, msg in enumerate(conversation):
                    if msg["role"] == "user" and msg["content"][0]["type"] == "input_image":
                        last_image_index = j
                
                if last_image_index != -1:
                    conversation[last_image_index] = new_screenshot_message
                else:
                    conversation.append(new_screenshot_message)

            elif item.type == 'output_text':
                 print(f"Model provided final text: {item.text}")
                 has_action = False # Task is complete
        
        if not has_action:
            print("Loop finished as no further action was provided.")
            break

    print("\n--- Interaction Finished ---")

if __name__ == "__main__":
    main()