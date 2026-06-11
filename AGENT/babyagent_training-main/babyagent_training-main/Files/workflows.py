"""
workflows.py — Self-learning workflow engine  (v2)

The agent uses this to:
  1. DISCOVER  — record steps during first-time trial-and-error execution
  2. ABSTRACT  — generalise concrete values → {variable} placeholders on save
  3. REPLAY    — load + expand a workflow with new runtime values
  4. EXECUTE   — actually run steps via StepExecutor (keyboard / run_command / run_python)
  5. VERIFY    — assert expected conditions after key steps
  6. REPAIR    — patch broken steps; old versions are preserved for rollback
  7. COMPOSE   — call one workflow from inside another (sub-workflow reuse)

Agent-callable tools (registered in tools_registry.py):
    workflow_start_recording(name, description)
    workflow_record_step(action, target, value, field_name, url)
    workflow_save(description, tags)
    workflow_list()
    workflow_get(name)
    workflow_run(name, variables_json)
    workflow_execute(name, variables_json)          ← NEW: actually runs steps
    workflow_update_step(name, step_index, field, new_value)
    workflow_rollback(name, version_index)          ← NEW: restore a previous version
    workflow_delete(name)
    workflow_abort()
    workflow_recording_status()
"""
from __future__ import annotations

import datetime
import json
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from config import WORKFLOW_DIR


# ═══════════════════════════════════════════════════════════════════════════════
# §1  LAZY TOOL IMPORTS  — avoid circular imports; resolved at call time
# ═══════════════════════════════════════════════════════════════════════════════

def _keyboard(action: str, value: str) -> str:
    from python_agent import keyboard
    return keyboard(action, value)


def _run_command(command: str, timeout: int = 30) -> str:
    from python_agent import run_command
    return run_command(command, timeout)


def _run_python(code: str, timeout: int = 30) -> str:
    from python_agent import run_python
    return run_python(code, timeout)


# ═══════════════════════════════════════════════════════════════════════════════
# §2  STEP EXECUTOR  — maps action verbs → real tool calls
# ═══════════════════════════════════════════════════════════════════════════════

class StepExecutionError(Exception):
    """Raised when a step fails and cannot self-heal."""


class StepExecutor:
    """
    Dispatches a single workflow step to the correct underlying tool.

    Supported action verbs
    ───────────────────────
    navigate   → opens a URL or app via PowerShell Start-Process
    click      → moves focus using keyboard (Tab/Enter heuristic) — no mouse needed
    type       → keyboard("type", value)
    hotkey     → keyboard("hotkey", value)
    press      → keyboard("press", value)
    run        → run_python(value)
    command    → run_command(value)
    wait       → time.sleep(float(value) or 1)
    verify     → assertion: checks condition expressed in value (see _verify)
    workflow   → sub-workflow call: value = "name  {\"var\":\"val\"}"
    screenshot → pyautogui.screenshot() saved to WORKFLOW_DIR/screenshots/
    """

    # How many times to retry a failing step before giving up
    MAX_RETRIES = 2
    RETRY_DELAY = 1.5   # seconds between retries

    def run(self, step: dict, variables: Dict[str, str]) -> str:
        """Execute one step dict. Returns a short result string."""
        action = step.get("action", "").lower().strip()
        target = step.get("target", "")
        value  = self._expand(step.get("value", ""), variables)
        url    = step.get("url", "")

        for attempt in range(1, self.MAX_RETRIES + 2):
            try:
                result = self._dispatch(action, target, value, url)
                return result
            except StepExecutionError:
                raise                          # propagate hard failures immediately
            except Exception as exc:
                if attempt <= self.MAX_RETRIES:
                    time.sleep(self.RETRY_DELAY)
                    continue
                # Final failure — surface a useful message
                hints = step.get("repair_hints", [])
                hint_str = f"  Hints: {hints}" if hints else ""
                raise StepExecutionError(
                    f"Step [{action}] '{target}' failed after {self.MAX_RETRIES + 1} attempts: {exc}{hint_str}"
                ) from exc

    # ── dispatcher ────────────────────────────────────────────────────────────

    def _dispatch(self, action: str, target: str, value: str, url: str) -> str:

        if action == "navigate":
            dest = url or value
            if dest.startswith("http"):
                return _run_command(f'Start-Process "{dest}"')
            else:
                return _run_command(f'Start-Process "{dest}"')

        elif action == "type":
            if not value:
                return "⚠ type step has no value — skipped"
            return _keyboard("type", value)

        elif action == "hotkey":
            return _keyboard("hotkey", value or target)

        elif action == "press":
            return _keyboard("press", value or target)

        elif action == "click":
            # No mouse — use keyboard focus hints embedded in target or value
            # e.g. target="Next Button (Tab×3 then Enter)"  value="tab:3"
            return self._keyboard_click(target, value)

        elif action == "run":
            return _run_python(value)

        elif action == "command":
            return _run_command(value)

        elif action == "wait":
            secs = float(value) if value else 1.0
            time.sleep(secs)
            return f"✅ waited {secs}s"

        elif action == "verify":
            return self._verify(target, value)

        elif action == "workflow":
            return self._sub_workflow(value)

        elif action == "screenshot":
            return self._screenshot(value)

        elif action == "scroll":
            direction = (value or "down").lower()
            key = "pagedown" if "down" in direction else "pageup"
            count = 3
            for _ in range(count):
                _keyboard("press", key)
            return f"✅ scrolled {direction} ×{count}"

        elif action == "focus":
            # Switch to a window by partial title
            return _run_command(
                f'$w = Get-Process | Where-Object {{$_.MainWindowTitle -like "*{value or target}*"}} | Select-Object -First 1; '
                f'if ($w) {{ Add-Type -AssemblyName Microsoft.VisualBasic; '
                f'[Microsoft.VisualBasic.Interaction]::AppActivate($w.Id) }}'
            )

        else:
            return f"⚠ Unknown action '{action}' — step skipped"

    # ── click via keyboard ────────────────────────────────────────────────────

    def _keyboard_click(self, target: str, value: str) -> str:
        """
        Simulate a click using keyboard navigation.

        value format:  "tab:N"  → press Tab N times then Enter
                       "enter"  → just press Enter
                       ""       → just press Enter (default)
        """
        if value.lower().startswith("tab:"):
            try:
                n = int(value.split(":")[1])
            except (IndexError, ValueError):
                n = 1
            for _ in range(n):
                _keyboard("press", "tab")
                time.sleep(0.05)
            _keyboard("press", "enter")
            return f"✅ clicked '{target}' via Tab×{n}+Enter"
        else:
            _keyboard("press", "enter")
            return f"✅ clicked '{target}' via Enter"

    # ── verify ────────────────────────────────────────────────────────────────

    def _verify(self, target: str, value: str) -> str:
        """
        Assert a condition. Raises StepExecutionError if it fails.

        Supported verify modes (set in `target`):
            window_title    — value is expected substring of active window title
            clipboard       — value is expected clipboard content substring
            process_running — value is process name (e.g. "notepad")
            file_exists     — value is file path
            python          — value is Python expression that must be truthy
            command_output  — value is "command|expected_substring"
        """
        mode = target.lower().strip()

        if mode == "window_title":
            out = _run_command(
                "(Get-Process | Where-Object {$_.MainWindowTitle} | "
                "Select-Object -ExpandProperty MainWindowTitle) -join '|'"
            )
            if value.lower() in out.lower():
                return f"✅ verify window_title: found '{value}'"
            raise StepExecutionError(f"verify window_title failed: '{value}' not in '{out[:120]}'")

        elif mode == "clipboard":
            out = _run_command("Get-Clipboard")
            if value.lower() in out.lower():
                return f"✅ verify clipboard: found '{value}'"
            raise StepExecutionError(f"verify clipboard failed: '{value}' not in clipboard")

        elif mode == "process_running":
            out = _run_command(f"Get-Process -Name '{value}' -ErrorAction SilentlyContinue")
            if value.lower() in out.lower() or "handles" in out.lower():
                return f"✅ verify process_running: '{value}' is running"
            raise StepExecutionError(f"verify process_running failed: '{value}' not found")

        elif mode == "file_exists":
            out = _run_command(f"Test-Path '{value}'")
            if "true" in out.lower():
                return f"✅ verify file_exists: '{value}'"
            raise StepExecutionError(f"verify file_exists failed: '{value}' not found")

        elif mode == "python":
            result = _run_python(f"print(bool({value}))")
            if "true" in result.lower():
                return f"✅ verify python: {value}"
            raise StepExecutionError(f"verify python failed: {value} → {result}")

        elif mode == "command_output":
            parts = value.split("|", 1)
            if len(parts) != 2:
                raise StepExecutionError("verify command_output: value must be 'command|expected'")
            cmd, expected = parts
            out = _run_command(cmd.strip())
            if expected.strip().lower() in out.lower():
                return f"✅ verify command_output: found '{expected.strip()}'"
            raise StepExecutionError(
                f"verify command_output failed: '{expected.strip()}' not in output '{out[:120]}'"
            )

        else:
            # Generic: run value as PowerShell, expect truthy output
            out = _run_command(value)
            if out.strip() and "false" not in out.lower() and "error" not in out.lower():
                return f"✅ verify '{target}': ok"
            raise StepExecutionError(f"verify '{target}' failed: {out[:120]}")

    # ── sub-workflow ──────────────────────────────────────────────────────────

    def _sub_workflow(self, value: str) -> str:
        """
        Execute another workflow inline.
        value = "workflow_name"  or  "workflow_name {\"var\": \"val\"}"
        """
        parts    = value.strip().split(" ", 1)
        sub_name = parts[0]
        sub_vars = parts[1] if len(parts) > 1 else "{}"
        return workflow_execute(sub_name, sub_vars)

    # ── screenshot ────────────────────────────────────────────────────────────

    def _screenshot(self, name: str) -> str:
        try:
            import pyautogui
            ss_dir = WORKFLOW_DIR / "screenshots"
            ss_dir.mkdir(exist_ok=True)
            ts   = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            slug = name.replace(" ", "_") if name else "step"
            path = ss_dir / f"{slug}_{ts}.png"
            pyautogui.screenshot(str(path))
            return f"✅ screenshot → {path.name}"
        except Exception as e:
            return f"⚠ screenshot failed: {e}"

    # ── helper ────────────────────────────────────────────────────────────────

    @staticmethod
    def _expand(value: str, variables: Dict[str, str]) -> str:
        for k, v in variables.items():
            value = value.replace(f"{{{k}}}", str(v))
        return value


# Module-level singleton
_executor = StepExecutor()


# ═══════════════════════════════════════════════════════════════════════════════
# §3  WORKFLOW RECORDER  — captures live steps during exploration
# ═══════════════════════════════════════════════════════════════════════════════

class WorkflowRecorder:
    """
    Stateful recorder. Only one recording active at a time.

    Lifecycle:
        recorder.start("create_cpr_class", "Creates a new class in Peninsula CPR portal")
        recorder.record_step(action="navigate", url="https://...")
        recorder.record_step(action="click", target="New Class Button", value="tab:2")
        recorder.record_step(action="type", target="Class Name field", value="BLS Evening", field_name="class_name")
        name, desc, steps = recorder.finish()
    """

    def __init__(self) -> None:
        self._steps:  List[dict] = []
        self._active: bool       = False
        self._name:   str        = ""
        self._desc:   str        = ""

    def start(self, name: str, description: str = "") -> str:
        self._steps.clear()
        self._active = True
        self._name   = name.strip()
        self._desc   = description.strip()
        return f"🔴 Recording started: '{self._name}'"

    def record_step(
        self, *,
        action:        str = "",
        target:        str = "",
        value:         str = "",
        field_name:    str = "",
        url:           str = "",
        repair_hints:  List[str] = None,
        result:        str = "ok",
    ) -> None:
        if not self._active:
            return
        self._steps.append({
            "action":       action.strip(),
            "target":       target.strip(),
            "value":        value.strip(),
            "field_name":   field_name.strip(),
            "url":          url.strip(),
            "repair_hints": repair_hints or [],
            "result":       result.strip(),
            "ts":           datetime.datetime.utcnow().isoformat(),
        })

    def finish(self) -> Tuple[str, str, List[dict]]:
        self._active = False
        return self._name, self._desc, list(self._steps)

    def abort(self) -> None:
        self._active = False
        self._steps.clear()

    @property
    def is_active(self)  -> bool: return self._active
    @property
    def name(self)       -> str:  return self._name
    @property
    def step_count(self) -> int:  return len(self._steps)


# ═══════════════════════════════════════════════════════════════════════════════
# §4  WORKFLOW STORE  — versioned JSON-backed persistent storage
# ═══════════════════════════════════════════════════════════════════════════════

class WorkflowStore:
    """
    One JSON file per workflow. Every save/update appends the previous state
    to a `versions` list so nothing is ever silently lost.
    """

    MAX_VERSIONS = 20   # keep last N versions per workflow

    @staticmethod
    def _slug(name: str) -> str:
        return name.lower().strip().replace(" ", "_").replace("-", "_")

    def _path(self, slug: str) -> Path:
        return WORKFLOW_DIR / f"{slug}.json"

    # ── CRUD ──────────────────────────────────────────────────────────────────

    def save(
        self,
        name:          str,
        desc:          str,
        steps:         List[dict],
        variables:     List[str] = None,
        tags:          str       = "",
        preconditions: List[str] = None,
        postconditions:List[str] = None,
    ) -> Path:
        slug = self._slug(name)
        p    = self._path(slug)

        # Preserve identity + run stats + version history
        existing_id      = None
        existing_runs    = 0
        existing_versions= []
        if p.exists():
            try:
                old                = json.loads(p.read_text())
                existing_id        = old.get("id")
                existing_runs      = old.get("runs", 0)
                existing_versions  = old.get("versions", [])
                # snapshot the current live state before overwriting
                snapshot = {k: v for k, v in old.items() if k != "versions"}
                snapshot["version_saved"] = datetime.datetime.utcnow().isoformat()
                existing_versions.append(snapshot)
                # trim
                existing_versions = existing_versions[-self.MAX_VERSIONS:]
            except Exception:
                pass

        payload = {
            "id":             existing_id or str(uuid.uuid4())[:8],
            "name":           name,
            "slug":           slug,
            "desc":           desc,
            "variables":      variables      or [],
            "preconditions":  preconditions  or [],
            "postconditions": postconditions or [],
            "tags":           tags,
            "steps":          steps,
            "saved":          datetime.datetime.utcnow().isoformat(),
            "runs":           existing_runs,
            "last_run":       None,
            "versions":       existing_versions,
        }
        p.write_text(json.dumps(payload, indent=2))
        return p

    def load(self, query: str) -> Optional[dict]:
        slug = self._slug(query)
        p    = self._path(slug)
        if p.exists():
            return json.loads(p.read_text())
        q = query.lower()
        for f in sorted(WORKFLOW_DIR.glob("*.json")):
            try:
                d = json.loads(f.read_text())
                if (q in d.get("name", "").lower()
                        or q in d.get("desc", "").lower()
                        or q in d.get("tags", "").lower()):
                    return d
            except Exception:
                pass
        return None

    def list_all(self) -> List[dict]:
        result = []
        for f in sorted(WORKFLOW_DIR.glob("*.json")):
            try:
                result.append(json.loads(f.read_text()))
            except Exception:
                pass
        return result

    def delete(self, query: str) -> bool:
        slug = self._slug(query)
        p    = self._path(slug)
        if p.exists():
            p.unlink()
            return True
        return False

    def bump_runs(self, slug: str) -> None:
        p = self._path(slug)
        if p.exists():
            try:
                d             = json.loads(p.read_text())
                d["runs"]     = d.get("runs", 0) + 1
                d["last_run"] = datetime.datetime.utcnow().isoformat()
                p.write_text(json.dumps(d, indent=2))
            except Exception:
                pass

    def rollback(self, query: str, version_index: int) -> Optional[dict]:
        """
        Restore a previous version. version_index is 0-based from newest.
        Returns the restored payload or None.
        """
        w = self.load(query)
        if not w:
            return None
        versions = w.get("versions", [])
        if not versions:
            return None
        # index 0 = most recent snapshot
        idx = -(version_index + 1)
        try:
            old = versions[idx]
        except IndexError:
            return None
        # Save old state as current, keeping version history intact
        old_steps = old.get("steps", [])
        self.save(
            name           = w["name"],
            desc           = old.get("desc", w["desc"]),
            steps          = old_steps,
            variables      = old.get("variables", []),
            tags           = old.get("tags", ""),
            preconditions  = old.get("preconditions", []),
            postconditions = old.get("postconditions", []),
        )
        return self.load(query)


# ═══════════════════════════════════════════════════════════════════════════════
# §5  GENERALISER  — typed values → {variables}
# ═══════════════════════════════════════════════════════════════════════════════

def _generalise(steps: List[dict]) -> Tuple[List[dict], List[str]]:
    """
    Replace concrete `value` strings with {field_name} placeholders.
    Also parameterise the base URL domain so portal URL changes are easy to fix.
    Returns (generalised_steps, sorted_variable_names).
    """
    out       = []
    variables = set()
    for step in steps:
        s = dict(step)
        if s.get("value") and s.get("field_name"):
            var        = s["field_name"].lower().replace(" ", "_")
            s["value"] = f"{{{var}}}"
            variables.add(var)
        s.pop("ts", None)
        out.append(s)
    return out, sorted(variables)


# ═══════════════════════════════════════════════════════════════════════════════
# §6  EXECUTION CONTEXT  — resumable state for a running workflow
# ═══════════════════════════════════════════════════════════════════════════════

class ExecutionContext:
    """
    Tracks progress of a running workflow so it can be inspected and resumed.

    States per step:  pending | running | ok | failed | skipped
    """

    def __init__(self, workflow: dict, variables: Dict[str, str]) -> None:
        self.workflow  = workflow
        self.variables = variables
        self.results: List[dict] = [
            {"index": i + 1, "state": "pending", "output": ""}
            for i in range(len(workflow["steps"]))
        ]
        self.current_step = 0
        self.started      = datetime.datetime.utcnow().isoformat()
        self.finished     = None
        self.success      = None

    def mark(self, index: int, state: str, output: str) -> None:
        self.results[index]["state"]  = state
        self.results[index]["output"] = output

    def summary(self) -> str:
        counts = {"ok": 0, "failed": 0, "skipped": 0, "pending": 0, "running": 0}
        for r in self.results:
            counts[r["state"]] = counts.get(r["state"], 0) + 1
        return (
            f"Steps: {len(self.results)} total | "
            f"✅ {counts['ok']} ok | "
            f"❌ {counts['failed']} failed | "
            f"⏭ {counts['skipped']} skipped"
        )


# ═══════════════════════════════════════════════════════════════════════════════
# §7  MODULE-LEVEL SINGLETONS
# ═══════════════════════════════════════════════════════════════════════════════

recorder = WorkflowRecorder()
store    = WorkflowStore()

# Last execution context — queryable after a run
_last_ctx: Optional[ExecutionContext] = None


# ═══════════════════════════════════════════════════════════════════════════════
# §8  AGENT-CALLABLE TOOL FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

# ── Recording ─────────────────────────────────────────────────────────────────

def workflow_start_recording(name: str, description: str = "") -> str:
    """Begin recording a new workflow by name.

    Call this the FIRST time you attempt a task you haven't done before.
    Every action you take after this should also call workflow_record_step().
    End with workflow_save() on success or workflow_abort() on failure.

    name        : Short slug-friendly name — e.g. 'create_cpr_class'
    description : One sentence describing what this workflow accomplishes."""
    if recorder.is_active:
        return (f"⚠ Already recording '{recorder.name}'. "
                f"Call workflow_abort() first or workflow_save() to commit.")
    return recorder.start(name, description)


def workflow_record_step(
    action:        str = "",
    target:        str = "",
    value:         str = "",
    field_name:    str = "",
    url:           str = "",
    repair_hints:  str = "",
) -> str:
    """Record ONE action step into the active workflow.

    Call this IMMEDIATELY after every action during a recording session.

    action       : navigate | click | type | hotkey | press | run | command |
                   wait | verify | workflow | screenshot | scroll | focus
    target       : Human-readable element label — e.g. 'Create New Class button'
                   For verify steps, this is the verify MODE:
                   window_title | clipboard | process_running | file_exists | python | command_output
    value        : Text typed / option selected / condition to check / sub-workflow call.
                   For click steps, use "tab:N" to Tab N times then Enter.
    field_name   : Field this value belongs to — becomes the {variable} placeholder.
                   Required for type and select actions that should be parameterised.
    url          : Current page URL after the action completes (for navigate steps)
    repair_hints : Comma-separated alternative ways to reach this step if it breaks.
                   e.g. 'try tab:3 instead,button may be labelled Submit now'"""
    if not recorder.is_active:
        return "⚠ No active recording. Call workflow_start_recording() first."
    hints = [h.strip() for h in repair_hints.split(",") if h.strip()] if repair_hints else []
    recorder.record_step(
        action=action, target=target, value=value,
        field_name=field_name, url=url, repair_hints=hints,
    )
    val_str = f" → '{value}'" if value else ""
    return f"📌 Step {recorder.step_count}: [{action}] {target}{val_str}"


def workflow_save(
    description:    str = "",
    tags:           str = "",
    preconditions:  str = "",
    postconditions: str = "",
) -> str:
    """Stop recording and persist the workflow as a reusable parameterised template.

    Call this THE MOMENT a workflow completes successfully end-to-end.
    Typed values with a field_name become {variable} placeholders automatically.

    description    : What this workflow accomplishes
    tags           : Comma-separated keywords — e.g. 'peninsula_cpr,class,scheduling'
    preconditions  : Comma-separated conditions that must be true before running.
                     e.g. 'user is logged in,portal is open'
    postconditions : Comma-separated assertions to verify after the last step.
                     e.g. 'window_title:Dashboard,file_exists:C:/output.csv'
    """
    if not recorder.is_active:
        return "⚠ No active recording. Call workflow_start_recording() first."

    name, desc, raw_steps = recorder.finish()
    if not raw_steps:
        return "⚠ No steps were recorded — nothing to save."

    gen_steps, variables = _generalise(raw_steps)
    final_desc  = description.strip() or desc or f"Workflow: {name}"
    pre_list    = [p.strip() for p in preconditions.split(",")  if p.strip()]
    post_list   = [p.strip() for p in postconditions.split(",") if p.strip()]
    path = store.save(name, final_desc, gen_steps, variables, tags, pre_list, post_list)

    return (
        f"✅ Workflow '{name}' saved → {path.name}\n"
        f"   {len(gen_steps)} steps | variables: {variables if variables else 'none'}\n"
        f"   Preconditions:  {pre_list  or 'none'}\n"
        f"   Postconditions: {post_list or 'none'}\n"
        f"   Run: workflow_execute('{name}', '{{\"var\": \"value\"}}')"
    )


# ── Inspection ────────────────────────────────────────────────────────────────

def workflow_list() -> str:
    """List all saved workflows with descriptions, variables, and run counts."""
    workflows = store.list_all()
    if not workflows:
        return "No workflows saved yet. Discover one with workflow_start_recording()."
    lines = [f"⚡ {len(workflows)} saved workflow(s):"]
    for w in workflows:
        vars_ = w.get("variables", [])
        v_str = f" | vars: {', '.join(vars_)}" if vars_ else ""
        r_str = f" | ran {w.get('runs', 0)}×"
        v_cnt = len(w.get("versions", []))
        vv    = f" | {v_cnt} version(s)" if v_cnt else ""
        lines.append(
            f"  • [{w['slug']}]  {w['name']} — {w.get('desc','')[:50]}{v_str}{r_str}{vv}"
        )
    return "\n".join(lines)


def workflow_get(name: str) -> str:
    """Retrieve and display the full step definition of a saved workflow.

    name : Workflow name or slug (fuzzy match supported)"""
    w = store.load(name)
    if not w:
        return f"⚠ Workflow '{name}' not found. Try workflow_list()."
    vars_  = w.get("variables", [])
    pre    = w.get("preconditions",  [])
    post   = w.get("postconditions", [])
    lines  = [
        f"📋 {w['name']}",
        f"   {w.get('desc','')}",
        f"   Variables:      {vars_  or 'none'}",
        f"   Preconditions:  {pre    or 'none'}",
        f"   Postconditions: {post   or 'none'}",
        f"   Saved: {w.get('saved','?')[:10]}  |  Runs: {w.get('runs',0)}  |  Versions: {len(w.get('versions',[]))}",
        f"   Steps ({len(w['steps'])}):",
    ]
    for i, s in enumerate(w["steps"], 1):
        target = f" → {s['target']}"  if s.get("target") else ""
        val    = f" = '{s['value']}'" if s.get("value")  else ""
        url    = f"  [{s['url']}]"    if s.get("url")    else ""
        hints  = f"  💡{s['repair_hints']}" if s.get("repair_hints") else ""
        lines.append(f"   [{i:02d}] {s.get('action','?')}{target}{val}{url}{hints}")
    return "\n".join(lines)


# ── Plan-only (no execution) ──────────────────────────────────────────────────

def workflow_run(name: str, variables_json: str = "{}") -> str:
    """Preview the expanded execution plan WITHOUT running anything.

    Use this to inspect what will happen before calling workflow_execute().

    name           : Workflow name or slug
    variables_json : JSON object mapping variable names to values."""
    w = store.load(name)
    if not w:
        return (f"⚠ Workflow '{name}' not found.\n"
                f"  Available: {', '.join(wf['slug'] for wf in store.list_all()) or 'none'}")
    try:
        vars_ = json.loads(variables_json) if variables_json.strip() != "{}" else {}
    except Exception as ex:
        return f"⚠ Could not parse variables_json: {ex}"

    required = w.get("variables", [])
    missing  = [v for v in required if v not in vars_]
    if missing:
        return (
            f"⚠ Missing variables: {missing}\n"
            f"   Provide: " + json.dumps({v: f"<{v}>" for v in missing})
        )

    lines = [
        f"📋 PLAN: {w['name']}",
        f"   {w.get('desc','')}",
        f"   Variables: {vars_}",
        f"   Preconditions:  {w.get('preconditions',[])}",
        f"   Postconditions: {w.get('postconditions',[])}",
        "   ─────────────────────────────────────────",
    ]
    for i, step in enumerate(w["steps"], 1):
        action = step.get("action", "?")
        target = step.get("target", "")
        value  = StepExecutor._expand(None, step.get("value", ""), vars_)
        t_str  = f" on '{target}'"  if target else ""
        v_str  = f" → '{value}'"    if value  else ""
        url    = f"  [{step['url']}]" if step.get("url") else ""
        lines.append(f"   [{i:02d}] {action}{t_str}{v_str}{url}")
    lines += [
        "   ─────────────────────────────────────────",
        "   Call workflow_execute() to actually run this.",
    ]
    return "\n".join(lines)


# ── Execution ─────────────────────────────────────────────────────────────────

def workflow_execute(name: str, variables_json: str = "{}") -> str:
    """Load a saved workflow, expand variables, and EXECUTE every step.

    This actually calls keyboard / run_command / run_python / etc.
    Verify steps assert expected state; postconditions are checked at the end.
    If a step fails it is reported with its repair_hints and execution stops.

    name           : Workflow name or slug
    variables_json : JSON object mapping variable names to values.
                     e.g. '{\"class_name\": \"BLS Evening\", \"date\": \"2025-07-15\"}'"""
    global _last_ctx

    w = store.load(name)
    if not w:
        return (f"⚠ Workflow '{name}' not found.\n"
                f"  Available: {', '.join(wf['slug'] for wf in store.list_all()) or 'none'}")

    try:
        vars_ = json.loads(variables_json) if variables_json.strip() != "{}" else {}
    except Exception as ex:
        return f"⚠ Could not parse variables_json: {ex}"

    required = w.get("variables", [])
    missing  = [v for v in required if v not in vars_]
    if missing:
        return (
            f"⚠ Missing variables: {missing}\n"
            f"   Provide: " + json.dumps({v: f"<{v}>" for v in missing})
        )

    ctx = ExecutionContext(w, vars_)
    _last_ctx = ctx

    lines = [
        f"▶ EXECUTING: {w['name']}",
        f"   Variables: {vars_}",
        "   ─────────────────────────────────────────",
    ]

    # ── Precondition check ────────────────────────────────────────────────────
    for pre in w.get("preconditions", []):
        lines.append(f"   🔍 Pre-check: {pre}")
        # Preconditions are informational warnings, not hard stops
        # (agent can decide to abort based on the output)

    # ── Step execution ────────────────────────────────────────────────────────
    for i, step in enumerate(w["steps"]):
        action = step.get("action", "?")
        target = step.get("target", "")
        value  = step.get("value", "")
        t_str  = f" on '{target}'" if target else ""
        v_str  = f" → '{StepExecutor._expand(None, value, vars_)}'" if value else ""
        lines.append(f"   [{i+1:02d}] {action}{t_str}{v_str} …")
        ctx.mark(i, "running", "")
        try:
            result = _executor.run(step, vars_)
            ctx.mark(i, "ok", result)
            lines.append(f"         {result}")
        except StepExecutionError as exc:
            ctx.mark(i, "failed", str(exc))
            lines += [
                f"         ❌ FAILED: {exc}",
                "   ─────────────────────────────────────────",
                f"   {ctx.summary()}",
                f"   Stopped at step {i+1}.",
                f"   To fix: workflow_update_step('{w['slug']}', '{i+1}', 'field', 'new_value')",
                f"   To restore last working version: workflow_rollback('{w['slug']}', 0)",
            ]
            ctx.success  = False
            ctx.finished = datetime.datetime.utcnow().isoformat()
            return "\n".join(lines)

    # ── Postcondition check ───────────────────────────────────────────────────
    post_failures = []
    for post in w.get("postconditions", []):
        lines.append(f"   🔍 Post-check: {post}")
        # Format: "mode:expected_value"
        parts  = post.split(":", 1)
        mode   = parts[0].strip()
        val    = parts[1].strip() if len(parts) > 1 else ""
        pseudo = {"action": "verify", "target": mode, "value": val, "repair_hints": []}
        try:
            r = _executor.run(pseudo, vars_)
            lines.append(f"         {r}")
        except StepExecutionError as exc:
            lines.append(f"         ⚠ {exc}")
            post_failures.append(str(exc))

    # ── Finalise ──────────────────────────────────────────────────────────────
    ctx.success  = len(post_failures) == 0
    ctx.finished = datetime.datetime.utcnow().isoformat()
    store.bump_runs(w.get("slug", ""))

    lines += [
        "   ─────────────────────────────────────────",
        f"   {ctx.summary()}",
    ]
    if post_failures:
        lines.append(f"   ⚠ Postcondition failures: {post_failures}")
        lines.append(f"   Workflow completed but assertions failed — review above.")
    else:
        lines.append(f"   ✅ Workflow '{w['name']}' completed successfully.")

    return "\n".join(lines)


# ── Repair ────────────────────────────────────────────────────────────────────

def workflow_update_step(
    name:       str,
    step_index: str,
    field:      str,
    new_value:  str,
) -> str:
    """Patch a single field of one step inside a saved workflow.

    The current version is automatically snapshotted before patching,
    so you can always rollback with workflow_rollback() if the fix is wrong.

    name       : Workflow name or slug
    step_index : 1-based step number (as a string, e.g. '3')
    field      : action | target | value | field_name | url | repair_hints
    new_value  : The corrected value (for repair_hints, comma-separated list)"""
    w = store.load(name)
    if not w:
        return f"⚠ Workflow '{name}' not found."
    try:
        idx = int(step_index) - 1
    except ValueError:
        return "⚠ step_index must be a number string, e.g. '3'."
    if not 0 <= idx < len(w["steps"]):
        return f"⚠ Step {step_index} out of range (1–{len(w['steps'])})."
    allowed = {"action", "target", "value", "field_name", "url", "repair_hints"}
    if field not in allowed:
        return f"⚠ Field must be one of: {sorted(allowed)}"

    # Snapshot before patching (store.save will do this automatically)
    if field == "repair_hints":
        w["steps"][idx][field] = [h.strip() for h in new_value.split(",") if h.strip()]
    else:
        w["steps"][idx][field] = new_value

    # Re-save through store so version history is updated
    store.save(
        name           = w["name"],
        desc           = w.get("desc", ""),
        steps          = w["steps"],
        variables      = w.get("variables", []),
        tags           = w.get("tags", ""),
        preconditions  = w.get("preconditions",  []),
        postconditions = w.get("postconditions", []),
    )
    return f"✅ Step {step_index}, field '{field}' updated in '{name}'. Previous version preserved."


def workflow_rollback(name: str, version_index: str = "0") -> str:
    """Restore a workflow to a previous saved version.

    version_index : 0 = most recent snapshot, 1 = one before that, etc.

    Use this when a workflow_update_step() made things worse and you want
    to go back to the last known-good state."""
    try:
        idx = int(version_index)
    except ValueError:
        return "⚠ version_index must be a number string, e.g. '0' or '1'."
    restored = store.rollback(name, idx)
    if not restored:
        w = store.load(name)
        if not w:
            return f"⚠ Workflow '{name}' not found."
        v_count = len(w.get("versions", []))
        return f"⚠ No version at index {idx}. This workflow has {v_count} saved version(s)."
    return (
        f"✅ '{name}' rolled back to version index {idx}.\n"
        f"   Steps: {len(restored['steps'])}  |  Saved: {restored.get('saved','?')[:10]}"
    )


# ── Misc ──────────────────────────────────────────────────────────────────────

def workflow_delete(name: str) -> str:
    """Permanently delete a saved workflow by name or slug."""
    return (
        f"🗑 Workflow '{name}' deleted."
        if store.delete(name)
        else f"⚠ No workflow matching '{name}'."
    )


def workflow_abort() -> str:
    """Abort the current recording session and discard all recorded steps."""
    if not recorder.is_active:
        return "No active recording to abort."
    name = recorder.name
    recorder.abort()
    return f"⛔ Recording '{name}' aborted. No steps were saved."


def workflow_recording_status() -> str:
    """Check whether a workflow recording is currently active."""
    if not recorder.is_active:
        return "Not currently recording."
    return (
        f"🔴 Recording active: '{recorder.name}'\n"
        f"   {recorder.step_count} steps captured so far."
    )


def workflow_execution_status() -> str:
    """Return the status of the last workflow_execute() call.

    Use this to inspect which steps passed/failed after an execution."""
    if _last_ctx is None:
        return "No workflow has been executed yet in this session."
    w     = _last_ctx.workflow
    lines = [
        f"Last execution: {w['name']}",
        f"  Started:  {_last_ctx.started}",
        f"  Finished: {_last_ctx.finished or 'still running'}",
        f"  {_last_ctx.summary()}",
        "  Steps:",
    ]
    for r in _last_ctx.results:
        icon = {"ok": "✅", "failed": "❌", "skipped": "⏭", "pending": "⏳", "running": "▶"}.get(r["state"], "?")
        out  = f" — {r['output'][:80]}" if r["output"] else ""
        lines.append(f"    [{r['index']:02d}] {icon} {r['state']}{out}")
    return "\n".join(lines)