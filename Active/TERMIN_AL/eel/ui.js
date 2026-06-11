async function refreshCommands() {
    let commands = await eel.list_commands()();
    let tbody = document.getElementById('commands_body');
    tbody.innerHTML = '';
    for (let cmd of commands) {
        let tr = document.createElement('tr');
        tr.innerHTML = `<td>${cmd.name}</td><td>${cmd.description}</td><td>${cmd.args}</td><td class='actions'></td>`;
        let actions = tr.querySelector('.actions');
        let editBtn = document.createElement('button');
        editBtn.textContent = 'Edit';
        editBtn.onclick = () => showEditModal(cmd);
        actions.appendChild(editBtn);
        let delBtn = document.createElement('button');
        delBtn.textContent = 'Delete';
        delBtn.onclick = () => deleteCommand(cmd.name);
        actions.appendChild(delBtn);
        let runBtn = document.createElement('button');
        runBtn.textContent = 'Run';
        runBtn.onclick = () => showRunModal(cmd);
        actions.appendChild(runBtn);
        tbody.appendChild(tr);
    }
}

async function askAgent() {
    let prompt = document.getElementById('agent_prompt').value;
    let out = document.getElementById('agent_output');
    out.textContent = 'Thinking...';
    let result = await eel.agent_prompt(prompt)();
    out.innerHTML = result;
}

async function askLLMAgent() {
    let prompt = document.getElementById('llm_agent_prompt').value;
    let out = document.getElementById('llm_agent_output');
    out.textContent = 'Thinking...';
    // Route to edit or add based on prompt
    if (/\b(edit|update|modify)\b/i.test(prompt)) {
        let result = await eel.agent_edit_function(prompt)();
        out.innerHTML = result;
    } else {
        let result = await eel.agent_add_function(prompt)();
        out.innerHTML = result;
    }
    if (out.innerHTML && out.innerHTML.toLowerCase().includes('success')) {
        refreshCommands();
    }
}

function showAddModal() {
    document.getElementById('modal_title').textContent = 'Add Command';
    document.getElementById('cmd_name').value = '';
    document.getElementById('cmd_code').value = '';
    document.getElementById('cmd_args').value = '';
    document.getElementById('cmd_desc').value = '';
    document.getElementById('cmd_deps').value = '';
    document.getElementById('modal_save_btn').onclick = addCommand;
    document.getElementById('modal').classList.add('show');
}

function showEditModal(cmd) {
    document.getElementById('modal_title').textContent = 'Edit Command';
    document.getElementById('cmd_name').value = cmd.name;
    document.getElementById('cmd_code').value = cmd.code;
    document.getElementById('cmd_args').value = cmd.args;
    document.getElementById('cmd_desc').value = cmd.description;
    document.getElementById('cmd_deps').value = cmd.dependencies || '';
    document.getElementById('modal_save_btn').onclick = function() { editCommand(cmd.name); };
    document.getElementById('modal').classList.add('show');
}

function hideModal() {
    document.getElementById('modal').classList.remove('show');
}

async function addCommand() {
    let name = document.getElementById('cmd_name').value;
    let code = document.getElementById('cmd_code').value;
    let args = document.getElementById('cmd_args').value;
    let desc = document.getElementById('cmd_desc').value;
    let deps = document.getElementById('cmd_deps').value;
    await eel.add_command(name, code, args, desc, deps)();
    hideModal();
    refreshCommands();
}

async function editCommand(origName) {
    let name = document.getElementById('cmd_name').value;
    let code = document.getElementById('cmd_code').value;
    let args = document.getElementById('cmd_args').value;
    let desc = document.getElementById('cmd_desc').value;
    let deps = document.getElementById('cmd_deps').value;
    await eel.edit_command(origName, code, args, desc, deps)();
    hideModal();
    refreshCommands();
}

async function deleteCommand(name) {
    if (confirm('Delete command ' + name + '?')) {
        await eel.delete_command(name)();
        refreshCommands();
    }
}

function showRunModal(cmd) {
    document.getElementById('run_args_label').textContent = 'Args: ' + cmd.args;
    document.getElementById('run_args_input').value = '';
    document.getElementById('run_modal_run_btn').onclick = function() { runCommand(cmd.name); };
    document.getElementById('run_modal').classList.add('show');
}

function hideRunModal() {
    document.getElementById('run_modal').classList.remove('show');
}

async function runCommand(name) {
    let args = document.getElementById('run_args_input').value;
    let out = await eel.run_command(name, args)();
    alert(out);
    hideRunModal();
}

document.addEventListener('DOMContentLoaded', refreshCommands);
