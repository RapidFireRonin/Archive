import streamlit as st
import sys, asyncio


if sys.platform.startswith("win"):
    # Use ProactorEventLoop so subprocess.spawn() (Playwright / Crawl4AI) works
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

st.set_page_config(layout="wide")  # Must be the very first Streamlit command

import os
import re
import json
import pathlib
import tempfile
import subprocess
import importlib.util
import shutil
import zipfile
from concurrent.futures import ThreadPoolExecutor

from smolagents import tool, ToolCallingAgent, LiteLLMModel, FinalAnswerTool, DuckDuckGoSearchTool
from smolagents._function_type_hints_utils import DocstringParsingException
from smolagents.agents import EMPTY_PROMPT_TEMPLATES

# -------------------------------------------------------------------------------
# Initialize short-term memory
# -------------------------------------------------------------------------------
if "history" not in st.session_state:
    st.session_state.history = []

# -------------------------------------------------------------------------------
# 0. PATHS & DEFAULT TOOL DEFINITIONS
# -------------------------------------------------------------------------------
BASE_DIR     = pathlib.Path(__file__).parent
TOOLS_JSON   = BASE_DIR / "tools.json"
AGENTS_JSON  = BASE_DIR / "agents.json"
TOOLS_DIR    = BASE_DIR / "tools_dir"
TEMPLATE_DIR = BASE_DIR / "agent_template"
TOOLS_DIR.mkdir(exist_ok=True)

DEFAULT_TOOL_DEFS = [
    {
        "name": "reverse_text",
        "code": '''\
def reverse_text(text: str) -> str:
    """
    Reverses the given text.

    Args:
        text (str): The input string.

    Returns:
        str: The reversed string.
    """
    return text[::-1]
'''
    },
    {
        "name": "shell",
        "code": '''\
def shell(cmd: str) -> str:
    """
    Safely installs Python packages via pip.
    Only 'pip install <pkg>' is permitted.

    Args:
        cmd (str): The pip install command.

    Returns:
        str: stdout or stderr of the install command.
    """
    import sys, subprocess
    parts = cmd.strip().split()
    if len(parts) < 3 or parts[0] != 'pip' or parts[1] != 'install':
        return "Error: only 'pip install <package>' commands are permitted."
    proc = subprocess.run(
        [sys.executable, '-m', 'pip', 'install'] + parts[2:],
        capture_output=True,
        text=True
    )
    return proc.stdout or proc.stderr
'''
    },
    {
        "name": "host_execute_python",
        "code": '''\
def host_execute_python(code: str) -> str:
    """
    Executes Python code on the host after optional one-shot installs.
    If the first line begins with "# install:", installs those packages first.

    Args:
        code (str): Python code to execute, possibly prefixed with "# install: pkg..."

    Returns:
        str: Combined stdout and stderr of the execution.
    """
    import sys, subprocess, tempfile, os

    lines = code.splitlines()
    if lines and lines[0].startswith('# install:'):
        installs = lines[0].split(':', 1)[1].strip().split()
        subprocess.run(
            [sys.executable, '-m', 'pip', 'install'] + installs,
            check=True,
            capture_output=True,
            text=True
        )
        code = '\\n'.join(lines[1:])

    tf = tempfile.NamedTemporaryFile(delete=False, suffix='.py', mode='w', encoding='utf-8')
    tf.write(code)
    tf.close()

    proc = subprocess.run(
        [sys.executable, tf.name],
        capture_output=True,
        text=True
    )
    os.unlink(tf.name)
    return proc.stdout + proc.stderr
'''
    },
]

DEFAULT_AGENTS = [
    {
        "name": "Coding agent",
        "system_prompt": (
            "You are a Python execution agent. On every request:\n"
            "1) Emit exactly one call to host_execute_python(\"\"\"\n"
            "# install: <optional packages>\n"
            "<valid Python code here>\n"
            "\"\"\")\n"
            "2) Immediately after, call final_answer(\"<exact stdout>\").\n"
            "Do NOT return code—only the result string."
        ),
        "tools": ["host_execute_python"]
    }
]

# -------------------------------------------------------------------------------
# 1. ENSURE JSON FILES EXIST (UTF-8)
# -------------------------------------------------------------------------------
def ensure_json(path: pathlib.Path, default):
    if not path.exists() or not path.read_text(encoding="utf-8").strip():
        path.write_text(json.dumps(default, indent=2, ensure_ascii=False), encoding="utf-8")

ensure_json(TOOLS_JSON, DEFAULT_TOOL_DEFS)
ensure_json(AGENTS_JSON, DEFAULT_AGENTS)

# -------------------------------------------------------------------------------
# 2. LOAD & DECORATE TOOLS
# -------------------------------------------------------------------------------
tools_meta = json.loads(TOOLS_JSON.read_text(encoding="utf-8"))
tool_funcs = {}
for meta in tools_meta:
    name, code = meta["name"], meta["code"]
    file_path = TOOLS_DIR / f"{name}.py"
    file_path.write_text(code, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(f"tool_{name}", file_path)
    mod  = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fn = getattr(mod, name)
    try:
        tool_funcs[name] = tool(fn)
    except DocstringParsingException as e:
        st.error(f"Skipping tool '{name}': {e}")

# -------------------------------------------------------------------------------
# 3. WRAPPER FACTORY FOR AGENT CALLS
# -------------------------------------------------------------------------------
def sanitize_name(name: str) -> str:
    return re.sub(r'\W+', '_', name).strip('_')

def make_call(agent: ToolCallingAgent, agent_name: str):
    fn_name = f"call_{sanitize_name(agent_name)}"
    def call_agent(prompt: str) -> str:
        """
        Calls the '{agent_name}' agent with the given prompt.

        Args:
            prompt (str): The user prompt to send to the agent.

        Returns:
            str: The exact string passed to final_answer(...) by the agent.
        """
        result = agent.run(prompt)
        return str(result)
    call_agent.__name__ = fn_name
    return tool(call_agent)

# -------------------------------------------------------------------------------
# 4. ASYNC EXECUTION HELPER
# -------------------------------------------------------------------------------
_executor = ThreadPoolExecutor()
async def run_agent(agent: ToolCallingAgent, prompt: str):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(_executor, agent.run, prompt)

# -------------------------------------------------------------------------------
# 5. EXPORT FUNCTIONALITY (ZIP + run.bat fallback)
# -------------------------------------------------------------------------------
def export_agent(agent_name: str) -> str:
    """
    Exports the selected agent and its tools into a ZIP containing:
      - agent_template.py
      - tools_dir/ with the necessary tool modules
      - tools.json and agents.json for that one agent
      - run.bat to launch the app

    Returns:
        str: Path to the generated ZIP file.
    """
    tmp_dir = tempfile.mkdtemp(prefix=f"{agent_name}_")
    out_dir = pathlib.Path(tmp_dir)

    # 1) Copy scaffold folder
    shutil.copytree(TEMPLATE_DIR, out_dir, dirs_exist_ok=True)

    # 2) Inject JSON for this agent only
    all_tools  = json.loads(TOOLS_JSON.read_text(encoding="utf-8"))
    all_agents = json.loads(AGENTS_JSON.read_text(encoding="utf-8"))
    agent_conf = next(a for a in all_agents if a["name"] == agent_name)
    used_tools = [t for t in all_tools if t["name"] in agent_conf["tools"]]

    (out_dir / "agents.json").write_text(
        json.dumps([agent_conf], indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    (out_dir / "tools.json").write_text(
        json.dumps(used_tools, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    for t in used_tools:
        src = TOOLS_DIR / f"{t['name']}.py"
        dst = out_dir / "tools_dir" / src.name
        shutil.copy(src, dst)

    # 3) Write a robust run.bat
    run_bat = out_dir / "run.bat"
    run_bat.write_text(
        "@echo off\r\n"
        "REM -- switch to this script's directory\r\n"
        "cd /d %~dp0\r\n"
        "\r\n"
        "REM -- install prerequisites in the active Python environment\r\n"
        "python -m pip install --upgrade pip\r\n"
        "python -m pip install streamlit smolagents\r\n"
        "\r\n"
        "REM -- launch the Streamlit app\r\n"
        "python -m streamlit run agent_template.py\r\n"
        "\r\n"
        "pause\r\n",
        encoding="utf-8"
    )

    # 4) Create ZIP
    zip_path = out_dir.with_suffix(".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in out_dir.rglob("*"):
            z.write(f, f.relative_to(out_dir))

    return str(zip_path)

# -------------------------------------------------------------------------------
# 6. STREAMLIT UI: BUILDER & ORCHESTRATOR
# -------------------------------------------------------------------------------
tabs = st.tabs(["Orchestrator", "Builder"])

# ---- BUILDER TAB ----
with tabs[1]:
    st.header("🔧 Tool & Agent Builder")
    st.markdown("Create, edit, delete, or export agents/tools.")

    # Tools management
    st.subheader("🛠 Tools")

    raw_tools = json.loads(TOOLS_JSON.read_text(encoding="utf-8"))

    # 1) Add New Tool as a form
    with st.expander("➕ Add New Tool"):
        with st.form("add_tool_form"):
            new_name = st.text_input("Tool Name", key="new_tool_name")
            new_code = st.text_area("Tool Code", key="new_tool_code", height=200)
            add_tool = st.form_submit_button("Add Tool")
        if add_tool:
            if new_name and new_name in new_code:
                raw_tools.append({"name": new_name, "code": new_code})
                TOOLS_JSON.write_text(
                    json.dumps(raw_tools, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                st.success(f"Added tool '{new_name}'")
            else:
                st.error("Tool code must define a function named exactly as the tool.")

    # Edit / Delete existing tools (unchanged) …
    for idx, meta in enumerate(raw_tools):
        st.markdown(f"**{meta['name']}**")
        with st.form(f"tool_form_{idx}"):
            code_edit = st.text_area(
                "Code",
                value=meta["code"],
                key=f"tool_code_{idx}",
                height=150,
            )
            save, delete = (
                st.form_submit_button("Save"),
                st.form_submit_button("Delete"),
            )
            if save:
                raw_tools[idx]["code"] = code_edit
                TOOLS_JSON.write_text(
                    json.dumps(raw_tools, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                st.success(f"Updated '{meta['name']}'")
            if delete:
                raw_tools.pop(idx)
                TOOLS_JSON.write_text(
                    json.dumps(raw_tools, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                st.success(f"Deleted '{meta['name']}'")
    st.markdown("---")

    # Agents management
    st.subheader("🤖 Agents")
    raw_agents = json.loads(AGENTS_JSON.read_text(encoding="utf-8"))

    # 2) Edit existing agents (also fix multiselect default)
    for idx, meta in enumerate(raw_agents):
        st.markdown(f"**{meta['name']}**")
        export_key = f"export_{meta['name']}"
        with st.form(f"agent_form_{idx}"):
            name_edit = st.text_input(
                "Name",
                value=meta["name"],
                key=f"agent_name_{idx}",
            )
            sp_edit = st.text_area(
                "System Prompt",
                value=meta["system_prompt"],
                key=f"agent_sp_{idx}",
                height=80,
            )
            # 3) Only default to tools that actually exist
            available = list(tool_funcs.keys())
            default_tools = [t for t in meta["tools"] if t in available]
            tools_edit = st.multiselect(
                "Tools",
                options=available,
                default=default_tools,
                key=f"agent_tools_{idx}",
            )

            save_a = st.form_submit_button("Save")
            delete_a = st.form_submit_button("Delete")
            export_a = st.form_submit_button("Export Standalone ZIP")

            if save_a:
                raw_agents[idx] = {
                    "name": name_edit,
                    "system_prompt": sp_edit,
                    "tools": tools_edit,
                }
                AGENTS_JSON.write_text(
                    json.dumps(raw_agents, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                st.success(f"Updated agent '{name_edit}'")

            if delete_a:
                raw_agents.pop(idx)
                AGENTS_JSON.write_text(
                    json.dumps(raw_agents, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                st.success(f"Deleted agent '{meta['name']}'")

            if export_a:
                zip_file = export_agent(name_edit)
                st.session_state[export_key] = zip_file

        # Download button *outside* the form
        if export_key in st.session_state:
            zip_path = st.session_state[export_key]
            with open(zip_path, "rb") as fp:
                st.download_button(
                    label=f"Download '{meta['name']}' App ZIP",
                    data=fp,
                    file_name=pathlib.Path(zip_path).name,
                    mime="application/zip",
                )

    # 2b) Add New Agent as a form
    with st.expander("➕ Add New Agent"):
        with st.form("add_agent_form"):
            a_name = st.text_input("Agent Name", key="new_agent_name")
            a_sp = st.text_area(
                "System Prompt", key="new_agent_sp", height=100
            )
            a_tools = st.multiselect(
                "Assign Tools",
                options=list(tool_funcs.keys()),
                key="new_agent_tools",
            )
            add_agent = st.form_submit_button("Add Agent")
        if add_agent:
            if a_name:
                raw_agents.append(
                    {"name": a_name, "system_prompt": a_sp, "tools": a_tools}
                )
                AGENTS_JSON.write_text(
                    json.dumps(raw_agents, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                st.success(f"Added agent '{a_name}'")
            else:
                st.error("Agent name cannot be empty.")


# ---- ORCHESTRATOR TAB ----
with tabs[0]:
    st.header("🗄️ Orchestrator")
    st.markdown("Select model, agents, enter your prompt, and run.")

    # Checkbox to include SmolAgents' default base tools
    add_default = st.checkbox(
        "Include default SmolAgents base tools",
        key="add_default_tools",
        help="DuckDuckGo search, code interpreter, transcription, etc."
    )

    model_option = st.selectbox(
        "LLM Model",
        ["o3-mini", "o4-mini", "gpt-4o", "gpt-4o-mini"],
        index=1
    )
    st.markdown("---")

    # Ensure your template mentions both {agents} and {tools}
    if "orch_template" not in st.session_state:
        st.session_state.orch_template = (
            "You are the Orchestrator.\n"
            "Available agents: {agents}.\n"
            "Available tools: {tools}.\n\n"
            "You have access to built-in tools:\n"
            " • duckduckgo_search(query: str) → str\n"
            " • python_interpreter(code: str) → str\n"
            " • transcribe(audio: bytes) → str\n\n"
            "For each user request:\n"
            "  1. Invoke agents with call_<AgentName>(...).\n"
            "  2. Invoke built-in tools by name.\n"
            "  3. After all calls, emit final_answer(<result>).\n"
            "Do NOT output anything else."
        )
    st.subheader("Prompt Template")
    st.session_state.orch_template = st.text_area(
        "Template",
        value=st.session_state.orch_template,
        height=160
    )

    # Load and instantiate your agents
    agents_meta = json.loads(AGENTS_JSON.read_text(encoding="utf-8"))
    loaded_agents = {}
    for meta in agents_meta:
        assigned = [tool_funcs[t] for t in meta["tools"] if t in tool_funcs]
        pt = EMPTY_PROMPT_TEMPLATES.copy()
        pt["system_prompt"] = meta["system_prompt"]
        loaded_agents[meta["name"]] = ToolCallingAgent(
            model=LiteLLMModel(model_option, temperature=1),
            tools=[FinalAnswerTool()] + assigned,
            prompt_templates=pt,
            add_base_tools=add_default,
            max_steps=10
        )

    active = st.multiselect(
        "Active Agents",
        list(loaded_agents.keys()),
        default=list(loaded_agents.keys())
    )
    prompt = st.text_area("Your Prompt", height=150)

    if st.button("Send"):
        # save the user input
        st.session_state.history.append({"user": prompt, "assistant": None})

        # build memory context
        memory_ctx = "\n".join(
            f"User: {t['user']}\nAssistant: {t['assistant']}"
            for t in st.session_state.history
            if t["assistant"] is not None
        )

        # format agent list
        agent_list = ", ".join(active)

        # assemble orch_tools to know their names
        orch_tools = [FinalAnswerTool()] + [make_call(loaded_agents[n], n) for n in active]
        tool_list  = ", ".join(t.name for t in orch_tools)

        # format system prompt with both placeholders
        core = st.session_state.orch_template.format(
            agents=agent_list,
            tools=tool_list
        )
        full_system = f"{memory_ctx}\n\n{core}" if memory_ctx else core

        # prepare the orchestrator agent
        pt2 = EMPTY_PROMPT_TEMPLATES.copy()
        pt2["system_prompt"] = full_system
        orch = ToolCallingAgent(
            model=LiteLLMModel(model_option, temperature=1),
            tools=orch_tools,
            prompt_templates=pt2,
            add_base_tools=add_default,
            max_steps=10
        )

        # run and display
        with st.spinner("🤖 Orchestrating…"):
            result = asyncio.run(run_agent(orch, prompt))

        response_text = str(result)
        st.session_state.history[-1]["assistant"] = response_text
        st.subheader("Response")
        st.code(response_text)
