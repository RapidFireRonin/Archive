"""
tools_registry.py — Central tool registry.

Responsibilities:
  • Register built-in core tools (python runner, keyboard, memory, workflows)
  • Auto-discover and load any *.py file dropped into TOOLS_DIR
  • Generate tool schemas for Gemini and Groq (Claude uses pydantic-ai's decorator API)
  • Expose a single dispatch function used by Gemini/Groq agentic loops

Drop a new tool into:
    C:\\Users\\Garrett\\Desktop\\AGENT\\babyagent_training-main\\babyagent_training-main\\tools\\

Any public function (no leading underscore) is registered automatically.
"""
from __future__ import annotations
import importlib.util
import inspect
from pathlib import Path
from typing import Any, Callable, Dict

from config import TOOLS_DIR

# ── Try to import agent_logger; graceful fallback if missing ──────────────────
try:
    import agent_logger as alog
    _monitor  = alog.tool_monitor
    _log_err  = alog.log_error
    _log_info = alog.log_info
except ImportError:
    def _monitor(f):  return f  # no-op decorator
    def _log_err(*a): pass
    def _log_info(*a):pass


# ═══════════════════════════════════════════════════════════════════════════════
# §1  TOOL REGISTRY
# ═══════════════════════════════════════════════════════════════════════════════

class ToolRegistry:
    """
    Holds all agent-callable functions.

    Usage:
        registry = ToolRegistry()
        result   = registry.call("run_python", {"code": "print(1+1)"})
        schemas  = registry.gemini_schema()
        schemas  = registry.groq_schema()
    """

    def __init__(self) -> None:
        self.functions: Dict[str, Callable] = {}
        self._load_core()
        self._load_external()

    # ── Core tools ────────────────────────────────────────────────────────────
    def _load_core(self) -> None:
        # python_agent provides the OS-level primitives
        try:
            from python_agent import install_library, run_python, run_command, keyboard
            self._reg("install_library", install_library)
            self._reg("run_python",      run_python)
            self._reg("run_command",     run_command)
            self._reg("keyboard",        keyboard)
        except ImportError as e:
            _log_err("python_agent not found", e)

        # memory
        from memory import mem_remember, mem_recall, mem_list, mem_delete, mem_stats
        self._reg("remember",      mem_remember)
        self._reg("recall",        mem_recall)
        self._reg("list_memories", mem_list)
        self._reg("delete_memory", mem_delete)
        self._reg("memory_stats",  mem_stats)

        # workflows
        from workflows import (
            workflow_start_recording,
            workflow_record_step,
            workflow_save,
            workflow_list,
            workflow_get,
            workflow_run,             # plan preview — shows steps without running them
            workflow_execute,         # actually executes steps via keyboard/run_command/etc.
            workflow_update_step,
            workflow_rollback,        # restore a previous version after a bad patch
            workflow_delete,
            workflow_abort,
            workflow_recording_status,
            workflow_execution_status,# inspect per-step results of the last execute() call
        )
        self._reg("workflow_start_recording",  workflow_start_recording)
        self._reg("workflow_record_step",      workflow_record_step)
        self._reg("workflow_save",             workflow_save)
        self._reg("workflow_list",             workflow_list)
        self._reg("workflow_get",              workflow_get)
        self._reg("workflow_run",              workflow_run)
        self._reg("workflow_execute",          workflow_execute)
        self._reg("workflow_update_step",      workflow_update_step)
        self._reg("workflow_rollback",         workflow_rollback)
        self._reg("workflow_delete",           workflow_delete)
        self._reg("workflow_abort",            workflow_abort)
        self._reg("workflow_recording_status", workflow_recording_status)
        self._reg("workflow_execution_status", workflow_execution_status)

        # agent_logger helpers if available
        try:
            self._reg("check_system_logs", alog.get_last_logs)
            self._reg("get_debug_logs",    lambda: alog.get_last_logs(30))
        except Exception:
            pass

    # ── External / modular tools from TOOLS_DIR ───────────────────────────────
    def _load_external(self) -> None:
        """
        Scan TOOLS_DIR for *.py files and register every public function.
        Files are loaded in alphabetical order.
        Any function whose name starts with _ is skipped.
        """
        for path in sorted(TOOLS_DIR.glob("*.py")):
            if path.name.startswith("_"):
                continue
            try:
                spec   = importlib.util.spec_from_file_location(path.stem, path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                loaded = 0
                for name, func in inspect.getmembers(module, inspect.isfunction):
                    if not name.startswith("_"):
                        self._reg(name, _monitor(func))
                        loaded += 1
                _log_info(f"Loaded tool module: {path.name} ({loaded} functions)")
            except Exception as e:
                _log_err(f"Failed to load tool module {path.name}", e)

    def reload_external(self) -> int:
        """Re-scan TOOLS_DIR and register any newly added / modified tool files.
        Returns number of functions newly registered."""
        before = set(self.functions.keys())
        self._load_external()
        new    = set(self.functions.keys()) - before
        return len(new)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _reg(self, name: str, func: Callable) -> None:
        self.functions[name] = func

    def call(self, name: str, args: Dict[str, Any]) -> Any:
        """Dispatch a tool call by name with a kwargs dict. Raises KeyError if unknown."""
        if name not in self.functions:
            raise KeyError(f"Unknown tool: '{name}'. Available: {sorted(self.functions)}")
        return self.functions[name](**args)

    def names(self):
        return list(self.functions.keys())

    # ── Schema generators ─────────────────────────────────────────────────────
    def gemini_schema(self):
        """Return a list[gt.Tool] for Gemini function-calling."""
        from google.genai import types as gt

        decls = []
        for name, func in self.functions.items():
            sig   = inspect.signature(func)
            doc   = inspect.getdoc(func) or f"Execute {name}"
            props = {p: gt.Schema(type=gt.Type.STRING) for p in sig.parameters}
            decls.append(gt.FunctionDeclaration(
                name=name,
                description=doc[:500],
                parameters=gt.Schema(type=gt.Type.OBJECT, properties=props),
            ))

        decls.append(gt.FunctionDeclaration(
            name="take_screenshot",
            description="Capture the current screen as an image. Use to verify UI state.",
            parameters=gt.Schema(type=gt.Type.OBJECT, properties={}),
        ))
        return [gt.Tool(function_declarations=decls)]

    def groq_schema(self):
        """Return a list[dict] in the OpenAI function-calling format used by Groq."""
        tools = []
        for name, func in self.functions.items():
            sig   = inspect.signature(func)
            doc   = inspect.getdoc(func) or f"Execute {name}"
            props = {p: {"type": "string"} for p in sig.parameters}
            tools.append({
                "type": "function",
                "function": {
                    "name":        name,
                    "description": doc[:300],
                    "parameters": {
                        "type":       "object",
                        "properties": props,
                        "required":   list(props.keys()),
                    },
                },
            })
        tools.append({
            "type": "function",
            "function": {
                "name":        "take_screenshot",
                "description": "Capture the current screen as an image.",
                "parameters":  {"type": "object", "properties": {}},
            },
        })
        return tools

    def register_on_claude_agent(self, agent) -> None:
        """Register all tools onto a pydantic-ai Agent instance via tool_plain."""
        for name, func in self.functions.items():
            agent.tool_plain(func)


# ═══════════════════════════════════════════════════════════════════════════════
# §2  MODULE-LEVEL SINGLETON
# ═══════════════════════════════════════════════════════════════════════════════
registry = ToolRegistry()