from nicegui import ui
from openai import AsyncOpenAI
from dotenv import load_dotenv
import os
import asyncio
# Load environment variables (for OPENAI_API_KEY)
load_dotenv()

# Configure OpenAI API
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable not set.")
# Create OpenAI async client with API key
client = AsyncOpenAI(api_key=api_key)

# NiceGUI UI
ui.label("AI Terminal (GPT-4o)").classes("text-2xl font-bold mb-4")
output = ui.html("<div class='term-area'>&gt; Ready.</div>").classes("w-full mb-2").style('height: 350px; resize: vertical; overflow-y: auto; background: #18181b; color: #39ff14; font-family: monospace; font-size: 1rem; padding: 1em; border-radius: 8px; white-space: pre-wrap; user-select: text;')
# Use HTML for output so we can color stdout/stderr
def handle_enter(event):
    if event.args.get('key') == 'Enter':
        on_submit()
input_box = ui.input(label="Enter command").classes("w-full mb-2").on('keydown', handle_enter)

# Add selectable text CSS for output
ui.add_head_html("""
<style>
.selectable-output textarea {
    user-select: text !important;
    cursor: text;
    background: #18181b;
    color: #f5f5f5;
    font-family: 'Fira Mono', 'Consolas', 'Menlo', monospace;
    font-size: 1rem;
    white-space: pre-wrap;
    overflow-y: auto;
}
</style>
""")

# Session memory: list of dicts with {'user_input', 'commands', 'outputs'}
session_history = []

async def on_submit():
    user_input = input_box.value
    output.content = f"<span style='color:#39ff14;'>&gt; {user_input}</span><br><span style='color:#39ff14;'>Thinking...</span>"
    try:
        # Step 1: Use GPT-4o to translate wish to command, with session memory
        history_str = "\n".join([
            f"Request: {item['user_input']}\nCommands: {', '.join(item['commands']) if item.get('commands') else ''}\nOutput: {item['outputs']}"
            for item in session_history
        ])
        prompt = (
            "You are an expert Windows terminal agent. Given the user's request, output ONLY the best set of Windows shell commands to accomplish it. "
            "Do not explain or add anything else. If the request is a follow-up, use the session history for context.\n"
            f"Session history:\n{history_str}\n"
            f"Request: {user_input}\nCommands:"
        )
        gpt_response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are an expert Windows terminal agent."},
                {"role": "user", "content": prompt},
            ]
        )
        # Extract list of shell commands from GPT output, removing code block formatting
        raw_commands = gpt_response.choices[0].message.content.strip()
        commands = []
        if raw_commands.startswith('```'):
            lines = raw_commands.splitlines()
            if len(lines) >= 2 and lines[0].startswith('```') and lines[-1].strip() == '```':
                commands = [line.strip() for line in lines[1:-1] if line.strip()]
            else:
                commands = [line.strip() for line in lines[1:] if line.strip()]
        else:
            commands = [line.strip() for line in raw_commands.splitlines() if line.strip()]
        # Log LLM output to UI and console
        output.content = (
            f"<span style='color:#39ff14;'>&gt; {user_input}</span><br>"
            f"<span style='color:#888888;'>[DEBUG] Raw LLM output:</span><br><pre>{raw_commands}</pre>"
        )
        print(f"[DEBUG] Raw LLM output:\n{raw_commands}")
        # Deduplicate commands
        commands = list(dict.fromkeys(commands))
        output.content += (
            f"<span style='color:#888888;'>[DEBUG] Deduplicated commands:</span><br><pre>{'\n'.join(commands)}</pre>"
        )
        print(f"[DEBUG] Deduplicated commands:\n{'\n'.join(commands)}")
        # Step 2: Run all commands in parallel
        results = [''] * len(commands)
        command_outputs = [''] * len(commands)
        async def run_and_capture(idx, cmd):
            try:
                proc = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=os.getcwd(),
                )
                stdout, stderr = await proc.communicate()
                html = f"<span style='color:#39ff14;'>$ {cmd}</span>"
                out = ''
                if stdout:
                    out += stdout.decode().strip()
                    html += f"<br><span style='color:#39ff14;'>{out}</span>"
                if stderr:
                    out += '\n' + stderr.decode().strip()
                    html += f"<br><span style='color:#ff4444;'>{stderr.decode().strip()}</span>"
                if not stdout and not stderr:
                    out += '(No output)'
                    html += "<br><span style='color:#39ff14;'>(No output)</span>"
                results[idx] = html
                command_outputs[idx] = out
                # Log command execution to UI and console
                output.content += (
                    f"<span style='color:#888888;'>[DEBUG] Command {idx+1} executed:</span><br>{html}"
                )
                print(f"[DEBUG] Command {idx+1} executed:\n{html}")
                # Retry logic: Retry on any nonzero return code (regardless of stderr)
                if proc.returncode != 0:
                    results[idx] += f"<br><span style='color:#ff4444;'>[DEBUG] RETRY TRIGGERED: return code {proc.returncode} (failure)</span>"
                    print(f"[DEBUG] RETRY TRIGGERED for command: {cmd}")
                    retry_prompt = (
                        "The previous command produced the following output and failed (nonzero return code). "
                        "Suggest a new command to fix it. Output ONLY the command. "
                        f"Previous command: {cmd}\nOutput/Error: {out}\nReturn code: {proc.returncode}"
                    )
                    retry_response = await client.chat.completions.create(
                        model="gpt-4o",
                        messages=[
                            {"role": "system", "content": "You are an expert Windows terminal agent."},
                            {"role": "user", "content": retry_prompt},
                        ]
                    )
                    retry_raw = retry_response.choices[0].message.content.strip()
                    print(f"[DEBUG] Raw LLM retry output: {retry_raw}")
                    # Extract command from retry
                    if retry_raw.startswith('```'):
                        retry_lines = retry_raw.splitlines()
                        if len(retry_lines) >= 2 and retry_lines[0].startswith('```') and retry_lines[-1].strip() == '```':
                            retry_cmds = [line.strip() for line in retry_lines[1:-1] if line.strip()]
                        else:
                            retry_cmds = [line.strip() for line in retry_lines[1:] if line.strip()]
                    else:
                        retry_cmds = [line.strip() for line in retry_raw.splitlines() if line.strip()]
                    print(f"[DEBUG] Parsed retry commands: {retry_cmds}")
                    # Only retry if LLM did NOT say 'NO RETRY' and retry_cmd is not empty
                    if retry_cmds and retry_cmds[0].strip().upper() != 'NO RETRY':
                        retry_cmd = retry_cmds[0]
                        results[idx] += f"<br><span style='color:#ff4444;'>[DEBUG] RETRYING with: {retry_cmd}</span>"
                        print(f"[DEBUG] RETRYING with: {retry_cmd}")
                        try:
                            proc2 = await asyncio.create_subprocess_shell(
                                retry_cmd,
                                stdout=asyncio.subprocess.PIPE,
                                stderr=asyncio.subprocess.PIPE,
                                cwd=os.getcwd(),
                            )
                            stdout2, stderr2 = await proc2.communicate()
                            html2 = f"<span style='color:#39ff14;'>$ {retry_cmd}</span>"
                            out2 = ''
                            error_out2 = stderr2.decode().strip() if stderr2 else ''
                            if stdout2:
                                out2 += stdout2.decode().strip()
                                html2 += f"<br><span style='color:#39ff14;'>{out2}</span>"
                            if error_out2:
                                out2 += '\n' + error_out2
                                html2 += f"<br><span style='color:#ff4444;'>{error_out2}</span>"
                            if not stdout2 and not error_out2:
                                out2 += '(No output)'
                                html2 += "<br><span style='color:#39ff14;'>(No output)</span>"
                            results[idx] += "<br><br>Retry:<br>" + html2
                            command_outputs[idx] += "\nRETRY OUTPUT:\n" + out2
                            print(f"[DEBUG] Retry execution complete. Return code: {proc2.returncode}, stderr: '{error_out2}'")
                        except Exception as e2:
                            results[idx] += f"<br><br>Retry:<br><span style='color:#39ff14;'>$ {retry_cmd}</span><br><span style='color:#ff4444;'>Python Error: {e2}</span>"
                            command_outputs[idx] += f'\nRETRY PYTHON ERROR: {e2}'
            except Exception as e:
                results[idx] = f"<span style='color:#39ff14;'>$ {cmd}</span><br><span style='color:#ff4444;'>Python Error: {e}</span>"
                command_outputs[idx] = f'Python Error: {e}'
                # Log command execution error to UI and console
                output.content += (
                    f"<span style='color:#888888;'>[DEBUG] Command {idx+1} execution error:</span><br><span style='color:#ff4444;'>{e}</span>"
                )
                print(f"[DEBUG] Command {idx+1} execution error:\n{e}")
            # Update UI as soon as this command finishes
            output.content = f"<span style='color:#39ff14;'>&gt; {user_input}</span><br>" + "<br><br>".join(r for r in results if r)
        tasks = [run_and_capture(i, cmd) for i, cmd in enumerate(commands)]
        await asyncio.gather(*tasks)
        # Save to session history
        session_history.append({
            'user_input': user_input,
            'commands': commands,
            'outputs': '\n'.join(command_outputs) if command_outputs else ''
        })
    except Exception as e:
        output.content = f"<span style='color:#39ff14;'>&gt; {user_input}</span><br><span style='color:#ff4444;'>Python Error: {e}</span>"
        print(f"Python Error: {e}")

ui.button("Run", on_click=on_submit).classes("w-full")

ui.run(title="AI Terminal (NiceGUI)", port=8090, reload=False)
