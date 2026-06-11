import os
import threading
import json
import tempfile
import dearpygui.dearpygui as dpg
from litellm import completion, _turn_on_debug  # Debug helper from litellm
from kokoro import KPipeline
import soundfile as sf
import simpleaudio as sa

# Retrieve API keys from environment variables (ensure they are set in your OS)
openai_api_key = os.environ.get("OPENAI_API_KEY")
anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY")

if openai_api_key is None:
    raise ValueError("OPENAI_API_KEY environment variable is not set!")
if anthropic_api_key is None:
    raise ValueError("ANTHROPIC_API_KEY environment variable is not set!")

# Optionally, enable debug mode for detailed litellm logs
_turn_on_debug()

# Initialize the Kokoro TTS pipeline with the specified language code.
pipeline = KPipeline(lang_code='a')

def get_gpt4o_response(prompt: str, model: str = "openai/gpt-4o") -> str:
    """
    Calls litellm's completion function to get a GPT-4o response.
    """
    messages = [{"role": "user", "content": prompt}]
    try:
        response = completion(model=model, messages=messages)
        assistant_message = response["choices"][0]["message"]["content"]
        return assistant_message
    except Exception as e:
        return f"Error calling GPT-4o: {str(e)}"

def process_prompt():
    # Retrieve the prompt from the input widget and update the chat log.
    prompt = dpg.get_value("input_text")
    chat_log = dpg.get_value("chat_log")
    chat_log += f"\nYou: {prompt}\n"
    dpg.set_value("chat_log", chat_log)
    
    # Get GPT-4o response via litellm.
    response_text = get_gpt4o_response(prompt)
    chat_log += f"GPT-4o: {response_text}\n"
    dpg.set_value("chat_log", chat_log)
    
    # Generate audio using the Kokoro TTS pipeline.
    generator = pipeline(response_text, voice='af_heart')
    audio_clip = None
    for i, (gs, ps, audio) in enumerate(generator):
        audio_clip = audio
        break  # Use only the first audio clip.
    
    if audio_clip is not None:
        # Create a temporary file using mkstemp.
        fd, temp_filename = tempfile.mkstemp(suffix=".wav")
        os.close(fd)  # Close the file descriptor immediately.
        
        # Write the audio clip to the temporary file.
        sf.write(temp_filename, audio_clip, 24000)
        try:
            # Load and play the audio using simpleaudio.
            wave_obj = sa.WaveObject.from_wave_file(temp_filename)
            play_obj = wave_obj.play()
            play_obj.wait_done()  # Wait until playback is finished.
        except Exception as e:
            chat_log += f"Error playing audio: {str(e)}\n"
            dpg.set_value("chat_log", chat_log)
        finally:
            # Remove the temporary file.
            try:
                os.remove(temp_filename)
            except Exception as remove_error:
                print(f"Error removing temp file: {remove_error}")
    else:
        chat_log += "Error: Audio generation failed.\n"
        dpg.set_value("chat_log", chat_log)

def submit_callback(sender, app_data, user_data):
    # Process the prompt in a separate thread to keep the UI responsive.
    threading.Thread(target=process_prompt, daemon=True).start()

# Set up Dear PyGui context and viewport.
dpg.create_context()
dpg.create_viewport(title='Kokoro TTS with GPT-4o', width=600, height=400)

with dpg.window(label="Chat Interface", width=580, height=380):
    dpg.add_input_text(tag="input_text", label="Enter your prompt:", multiline=False, width=500)
    dpg.add_button(label="Submit", callback=submit_callback)
    dpg.add_separator()
    dpg.add_text(tag="chat_log", default_value="Chat Log:\n", wrap=500)

dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()
