import streamlit as st
import json
import pathlib
import importlib.util
from smolagents import tool, ToolCallingAgent, LiteLLMModel, FinalAnswerTool
from smolagents._function_type_hints_utils import DocstringParsingException
from smolagents.agents import EMPTY_PROMPT_TEMPLATES

BASE_DIR   = pathlib.Path(__file__).parent
TOOLS_JSON = BASE_DIR / "tools.json"
AGENTS_JSON= BASE_DIR / "agents.json"
TOOLS_DIR  = BASE_DIR / "tools_dir"

# 1. Load tools
raw = json.loads(TOOLS_JSON.read_text())
tool_funcs = {}
for t in raw:
    path = TOOLS_DIR / f"{t['name']}.py"
    path.write_text(t["code"])
    spec = importlib.util.spec_from_file_location(t["name"], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fn = getattr(module, t["name"])
    try:
        tool_funcs[t["name"]] = tool(fn)
    except DocstringParsingException:
        pass

# 2. Load agents
agents_meta = json.loads(AGENTS_JSON.read_text())
loaded_agents = {}
for a in agents_meta:
    tools = [tool_funcs[n] for n in a["tools"] if n in tool_funcs]
    pt = EMPTY_PROMPT_TEMPLATES.copy()
    pt["system_prompt"] = a["system_prompt"]
    loaded_agents[a["name"]] = ToolCallingAgent(
        model=LiteLLMModel("o4-mini", temperature=0),
        tools=[FinalAnswerTool()] + tools,
        prompt_templates=pt,
        add_base_tools=False
    )

# 3. UI
st.title("🔧 Exported Agent: " + ", ".join(loaded_agents))
agent = st.selectbox("Agent", list(loaded_agents.keys()))
prompt = st.text_area("Prompt")
if st.button("Run"):
    res = loaded_agents[agent].run(prompt)
    st.subheader("Result")
    st.code(str(res))
