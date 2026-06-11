"""
model_clients.py — All LLM client setup and agentic inference loops.

Exports:
    claude_agent_sonnet   : pydantic-ai Agent (Claude Sonnet 4.6)
    claude_agent_haiku    : pydantic-ai Agent (Claude Haiku 4.5)
    run_gemini(...)       : async Gemini agentic loop
    run_groq(...)         : async Groq agentic loop
    take_screenshot(...)  : pyautogui screenshot → (bytes, path)
    make_dispatch(...)    : tool name → callable for Gemini/Groq loops
"""
from __future__ import annotations
import asyncio
import json
import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import pyautogui

from config import (
    MODEL_SONNET, MODEL_HAIKU, MODEL_GEMINI, MODEL_GROQ,
    AGENT_DIR,
)

# ── VENV path handling ─────────────────────────────────────────────
try:
    from python_agent import VENV_DIR
    _VENV_STR = str(VENV_DIR)
except ImportError:
    _VENV_STR = "(venv path unknown)"  # fallback string

# Now it's safe to use
print(f"VENV: {_VENV_STR}  |  Package manager: uv")

# ═══════════════════════════════════════════════════════════════════════════════
# §1  SYSTEM PROMPT
# ═══════════════════════════════════════════════════════════════════════════════

SYSTEM_PROMPT = f"""\
You are a Windows PC automation assistant with a self-learning workflow engine.

VENV: {_VENV_STR}  |  Package manager: uv

━━━ CORE RULES ━━━
• Invoke tools only for real PC actions or workflow operations.
• For conversation, planning, or questions — reply directly, no tools.
• Be concise. Prefer semantic element names over CSS selectors.

━━━ WORKFLOW LEARNING PROTOCOL ━━━
When attempting a task for the FIRST TIME:
  1. Call recall() — surface any prior knowledge about this task.
  2. Call workflow_list() — check if a workflow already exists.
  3. If none exists, call workflow_start_recording(name, description).
  4. Execute EVERY action AND immediately call workflow_record_step() after each one.
     • Use semantic target names: "Create Class button", not "#btn-create-3"
     • Set field_name on every type/select action: "Class Name", "Location", "Date"
  5. On task SUCCESS, call workflow_save(description, tags) right away.
  6. Tell the user: "Learned this workflow — saved as '<name>'. Next time just ask."

When REPLAYING a known workflow:
  1. Call workflow_run(name, variables_json) to PREVIEW the plan first.
  2. Call workflow_execute(name, variables_json) to actually run it.
     — Steps execute automatically. You do NOT manually call keyboard/run_command.
     — Verify steps and postconditions are checked automatically.
  3. If execution stops with ❌ FAILED:
     a. Call workflow_update_step() to patch the broken step.
     b. Re-run with workflow_execute() to confirm the fix.
     c. If the patch made things worse, call workflow_rollback(name, '0') to restore.
  4. Call workflow_execution_status() after any run to inspect per-step results.
  5. Never re-discover a workflow you already have — always check first.

━━━ MEMORY DISCIPLINE ━━━
• After learning site structure, field names, or quirks → remember().
• At start of any repeated task → recall().
• One key per concept; update in place, don't create duplicates.
"""


# ═══════════════════════════════════════════════════════════════════════════════
# §2  CLAUDE  (pydantic-ai agents)
# ═══════════════════════════════════════════════════════════════════════════════

from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModel

@dataclass
class Deps:
    pass

def build_claude_agents(registry) -> Tuple[Agent, Agent]:
    """
    Create one pydantic-ai Agent per Claude variant and register all tools.
    Call this AFTER the registry is fully built.

    Returns (sonnet_agent, haiku_agent).
    """
    sonnet = Agent(AnthropicModel(MODEL_SONNET), deps_type=Deps, system_prompt=SYSTEM_PROMPT)
    haiku  = Agent(AnthropicModel(MODEL_HAIKU),  deps_type=Deps, system_prompt=SYSTEM_PROMPT)

    for name, func in registry.functions.items():
        sonnet.tool_plain(func)
        haiku.tool_plain(func)

    return sonnet, haiku


# ═══════════════════════════════════════════════════════════════════════════════
# §3  SCREENSHOT HELPER
# ═══════════════════════════════════════════════════════════════════════════════

def take_screenshot(hide_win=None) -> Tuple[bytes, str]:
    """Capture full screen. Hides the agent window briefly if hide_win is given.
    Returns (png_bytes, temp_file_path)."""
    if hide_win:
        hide_win.withdraw()
        time.sleep(0.18)
    try:
        img = pyautogui.screenshot()
    finally:
        if hide_win:
            hide_win.deiconify()
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name)
    with open(tmp.name, "rb") as f:
        png_bytes = f.read()
    return png_bytes, tmp.name


# ═══════════════════════════════════════════════════════════════════════════════
# §4  SHARED DISPATCH TABLE  (Gemini + Groq loops call this)
# ═══════════════════════════════════════════════════════════════════════════════

def make_dispatch(registry, root_win=None) -> Dict[str, Callable]:
    """
    Build a name → callable dict for use in the Gemini/Groq tool loops.
    Each callable accepts a single `args` dict (kwargs-style).
    screenshot is handled specially because it returns bytes.
    """
    def _wrap(name: str):
        return lambda a: registry.call(name, a)

    dispatch = {name: _wrap(name) for name in registry.functions}
    dispatch["take_screenshot"] = lambda a: take_screenshot(root_win)
    return dispatch


def _tool_log(name: str, args: Dict[str, Any]) -> str:
    astr = ", ".join(f"{k}={repr(v)[:40]}" for k, v in args.items())
    return f"  🔧 {name}({astr})"


# ═══════════════════════════════════════════════════════════════════════════════
# §5  GEMINI AGENTIC LOOP
# ═══════════════════════════════════════════════════════════════════════════════

_gemini_client = None

def _get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        try:
            from google import genai
        except ImportError:
            raise RuntimeError("Run: pip install google-genai")
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not set in environment.")
        _gemini_client = genai.Client(api_key=key)
    return _gemini_client


_MIME_MAP = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".png": "image/png",  ".gif":  "image/gif",
    ".webp":"image/webp",
}


async def run_gemini(
    prompt:      str,
    history:     List[dict],
    registry,
    image_paths: Optional[List[str]] = None,
    root_win     = None,
) -> Tuple[str, List[dict], List[str]]:
    """
    Gemini agentic loop with tool use.

    Returns (reply_text, updated_history, tool_log_strings).
    """
    from google import genai                # noqa — already checked above
    from google.genai import types as gt

    client   = _get_gemini_client()
    dispatch = make_dispatch(registry, root_win)
    tools    = registry.gemini_schema()

    # ── Build user parts (images + text) ─────────────────────────────────────
    user_parts: List = []
    for p in (image_paths or []):
        mime = _MIME_MAP.get(Path(p).suffix.lower(), "image/jpeg")
        with open(p, "rb") as f:
            user_parts.append(gt.Part.from_bytes(data=f.read(), mime_type=mime))
    user_parts.append(gt.Part.from_text(text=prompt))

    # ── Rebuild history ───────────────────────────────────────────────────────
    contents = [gt.Content(role=e["role"], parts=e["parts"]) for e in history]
    contents.append(gt.Content(role="user", parts=user_parts))

    tool_log: List[str] = []
    loop_c              = list(contents)
    candidate           = None

    while True:
        resp = await asyncio.to_thread(
            client.models.generate_content,
            model=MODEL_GEMINI,
            contents=loop_c,
            config=gt.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, tools=tools),
        )
        candidate = resp.candidates[0]
        calls = [
            p.function_call
            for p in candidate.content.parts
            if hasattr(p, "function_call") and p.function_call
        ]

        if not calls:
            reply = "\n".join(
                p.text for p in candidate.content.parts if hasattr(p, "text") and p.text
            ).strip()
            break

        resp_parts: List = []
        img_parts:  List = []

        for fc in calls:
            args = dict(fc.args) if fc.args else {}
            tool_log.append(_tool_log(fc.name, args))
            try:
                result = dispatch[fc.name](args)
            except Exception as ex:
                result = f"Error: {ex}"

            # Screenshot returns (bytes, path) — feed image back to Gemini vision
            if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], (bytes, bytearray)):
                img_parts.append(gt.Part.from_bytes(data=bytes(result[0]), mime_type="image/png"))
                resp_parts.append(gt.Part.from_function_response(
                    name=fc.name, response={"result": f"Screenshot captured: {result[1]}"}))
            else:
                resp_parts.append(gt.Part.from_function_response(
                    name=fc.name, response={"result": str(result)}))

        loop_c.append(candidate.content)
        loop_c.append(gt.Content(role="user", parts=resp_parts))
        if img_parts:
            loop_c.append(gt.Content(role="user", parts=img_parts + [
                gt.Part.from_text(text="Here is the screenshot you requested.")]))

    new_history = (
        list(history)
        + [{"role": "user",  "parts": user_parts}]
        + [{"role": "model", "parts": candidate.content.parts}]
    )
    return reply, new_history, tool_log


# ═══════════════════════════════════════════════════════════════════════════════
# §6  GROQ AGENTIC LOOP
# ═══════════════════════════════════════════════════════════════════════════════

async def run_groq(
    prompt:   str,
    history:  List[dict],
    registry,
    root_win  = None,
) -> Tuple[str, List[dict], List[str]]:
    """
    Groq (OpenAI-compatible) agentic loop with tool use.

    Returns (reply_text, updated_history, tool_log_strings).
    """
    try:
        from groq import Groq
    except ImportError:
        raise RuntimeError("Run: pip install groq")

    client   = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    dispatch = make_dispatch(registry, root_win)
    tools    = registry.groq_schema()
    tool_log: List[str] = []

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + list(history) + [
        {"role": "user", "content": prompt}
    ]

    while True:
        resp = await asyncio.to_thread(
            client.chat.completions.create,
            model=MODEL_GROQ,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            max_tokens=1024,
        )
        msg = resp.choices[0].message
        tcs = msg.tool_calls or []

        asst: dict = {"role": "assistant", "content": msg.content or ""}
        if tcs:
            asst["tool_calls"] = [
                {
                    "id": tc.id, "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in tcs
            ]
        messages.append(asst)

        if not tcs:
            reply = (msg.content or "").strip()
            break

        for tc in tcs:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments) if tc.function.arguments else {}
            except Exception:
                args = {}
            tool_log.append(_tool_log(name, args))
            try:
                result = dispatch[name](args)
            except Exception as ex:
                result = f"Error: {ex}"
            # Screenshot: Groq can't process raw bytes — return path string
            if isinstance(result, tuple) and isinstance(result[0], (bytes, bytearray)):
                result = f"Screenshot saved: {result[1]}"
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": str(result)})

    # Strip system message and clean empty tool_calls from history
    clean = [
        {k: v for k, v in m.items() if not (k == "tool_calls" and not v)}
        for m in messages
        if m.get("role") != "system"
    ]
    return reply, clean, tool_log
