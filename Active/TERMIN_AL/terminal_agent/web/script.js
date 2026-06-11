eel.expose(updateTerminalOutput);
function updateTerminalOutput(line) {
    const outputDiv = document.getElementById('terminalOutput');
    outputDiv.textContent += line + '\n';
    outputDiv.scrollTop = outputDiv.scrollHeight; // Auto-scroll
}

eel.expose(clearTerminalOutput);
function clearTerminalOutput() {
    document.getElementById('terminalOutput').textContent = '';
}

eel.expose(updateAgentThoughts);
function updateAgentThoughts(text) {
    document.getElementById('agentThoughts').textContent = text;
}

eel.expose(setPromptEnabled);
function setPromptEnabled(isEnabled) {
    document.getElementById('userInput').disabled = !isEnabled;
    document.querySelector('button').disabled = !isEnabled;
}

async function sendCommand() {
    const systemPrompt = document.getElementById('systemPrompt').value;
    const userInput = document.getElementById('userInput').value;

    if (!userInput.trim()) {
        updateTerminalOutput("Please enter a command.");
        return;
    }

    setPromptEnabled(false);
    // clearTerminalOutput(); // Optional: clear previous output before new command
    updateTerminalOutput(`\n$ ${userInput}`); // Show user's command
    updateAgentThoughts("Sending to agent...");

    try {
        await eel.process_user_command(systemPrompt, userInput)();
    } catch (error) {
        updateTerminalOutput(`Error: ${error}`);
        updateAgentThoughts(`JS Error: ${error}`);
    } finally {
        setPromptEnabled(true);
        // document.getElementById('userInput').value = ""; // Optional: clear input field
    }
}

// Update initial CWD
document.addEventListener('DOMContentLoaded', (event) => {
    eel.get_initial_cwd()((cwd) => {
        document.getElementById('terminalOutput').textContent = `Agent ready. Current directory: ${cwd}`;
    });
});
