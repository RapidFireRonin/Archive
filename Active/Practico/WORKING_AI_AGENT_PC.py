import json
import os
import re
import subprocess
import sys
import time
import ast
from datetime import datetime

# --- Reliability Configuration ---
# Avoid Qt per-monitor-v2 DPI initialization failures on some Windows setups.
if sys.platform.startswith("win"):
    os.environ.setdefault("QT_QPA_PLATFORM", "windows:dpiawareness=1")
os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

import pyautogui
from google import genai
from google.genai import types
from PyQt6.QtCore import QMutex, QThread, QWaitCondition, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3

try:
    import anthropic
except Exception:
    anthropic = None

try:
    from openai import OpenAI
except Exception:
    OpenAI = None


def resolve_gemini_api_key():
    google_key = (os.getenv("GOOGLE_API_KEY") or "").strip()
    gemini_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if google_key and gemini_key:
        print("Both GOOGLE_API_KEY and GEMINI_API_KEY are set. Using GOOGLE_API_KEY.")
        os.environ.pop("GEMINI_API_KEY", None)
        return google_key
    if google_key:
        return google_key
    if gemini_key:
        # Keep a single canonical variable to prevent client warning noise.
        os.environ["GOOGLE_API_KEY"] = gemini_key
        return gemini_key
    return ""


GEMINI_KEY = resolve_gemini_api_key()
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
FALLBACK_MODEL = "gemini-3-flash-preview"
ANTHROPIC_KEY = (os.getenv("ANTHROPIC_API_KEY") or "").strip()
OPENAI_KEY = (os.getenv("OPENAI_API_KEY") or "").strip()
DEFAULT_ALLOW_SHELL_COMMANDS = os.getenv("RPA_ALLOW_COMMANDS", "").lower() in {"1", "true", "yes"}
MAX_AI_STEPS = 200

client = None
if GEMINI_KEY:
    try:
        client = genai.Client(api_key=GEMINI_KEY)
    except Exception as e:
        print(f"API Error: {e}")

anthropic_client = None
if ANTHROPIC_KEY and anthropic is not None:
    try:
        anthropic_client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
    except Exception as e:
        print(f"Anthropic API Error: {e}")

openai_client = None
if OPENAI_KEY and OpenAI is not None:
    try:
        openai_client = OpenAI(api_key=OPENAI_KEY)
    except Exception as e:
        print(f"OpenAI API Error: {e}")


MODEL_OPTIONS = [
    {"label": "Google Gemini | gemini-2.5-flash", "provider": "gemini", "model": "gemini-2.5-flash"},
    {"label": "Google Gemini | gemini-3-flash-preview", "provider": "gemini", "model": "gemini-3-flash-preview"},
    {"label": "Anthropic | claude-haiku-4-5-20251001", "provider": "anthropic", "model": "claude-haiku-4-5-20251001"},
    {"label": "Anthropic | claude-sonnet-4-5-20250929", "provider": "anthropic", "model": "claude-sonnet-4-5-20250929"},
    {"label": "Anthropic | claude-opus-4-6", "provider": "anthropic", "model": "claude-opus-4-6"},
    {"label": "OpenAI | gpt-5.2-chat-latest", "provider": "openai", "model": "gpt-5.2-chat-latest"},
    {"label": "OpenAI | gpt-5.2", "provider": "openai", "model": "gpt-5.2"},
    {"label": "OpenAI | gpt-5.2-codex", "provider": "openai", "model": "gpt-5.2-codex"},
    {"label": "OpenAI | gpt-5-mini", "provider": "openai", "model": "gpt-5-mini"},
    {"label": "OpenAI | gpt-5-nano", "provider": "openai", "model": "gpt-5-nano"},
]


def _extract_steps_from_obj(obj):
    """Return action list from common wrapper shapes."""
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in ("steps", "actions", "workflow", "plan", "instructions", "tasks"):
            val = obj.get(key)
            if isinstance(val, list):
                return val
        # Single-step object fallback.
        if "type" in obj or "action" in obj:
            return [obj]
    return None


def extract_first_json_array(text):
    """Extract the first valid JSON array from mixed model output."""
    if not text:
        return None

    fenced = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL | re.IGNORECASE)
    if fenced:
        try:
            data = json.loads(fenced.group(1))
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass

    start = text.find("[")
    while start != -1:
        depth = 0
        in_str = False
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    candidate = text[start : i + 1]
                    try:
                        data = json.loads(candidate)
                        if isinstance(data, list):
                            return data
                    except json.JSONDecodeError:
                        break
        start = text.find("[", start + 1)
    return None


def extract_actions_from_text(text):
    """
    Robustly parse model output into an action list.
    Handles:
    - raw JSON array
    - JSON object wrappers like {"steps":[...]}
    - fenced code blocks
    - python-literal arrays/objects from imperfect outputs
    """
    if not text:
        return None

    # Fast path for existing behavior.
    arr = extract_first_json_array(text)
    if arr is not None:
        return arr

    candidates = [text.strip()]

    # Add fenced code body candidates.
    for match in re.finditer(r"```(?:json|javascript|js|python|py)?\s*(.*?)\s*```", text, re.DOTALL | re.IGNORECASE):
        body = (match.group(1) or "").strip()
        if body:
            candidates.append(body)

    # Add top-level JSON object candidates.
    for match in re.finditer(r"\{[\s\S]*?\}", text):
        body = (match.group(0) or "").strip()
        if body:
            candidates.append(body)

    seen = set()
    deduped = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            deduped.append(c)

    for candidate in deduped:
        # Try strict JSON first.
        try:
            obj = json.loads(candidate)
            steps = _extract_steps_from_obj(obj)
            if steps is not None:
                return steps
        except Exception:
            pass

        # Try python-literal fallback (single quotes / trailing commas style outputs).
        try:
            obj = ast.literal_eval(candidate)
            steps = _extract_steps_from_obj(obj)
            if steps is not None:
                return steps
        except Exception:
            pass

    return None


class AICompileWorker(QThread):
    success = pyqtSignal(list, str, bool)
    failure = pyqtSignal(str)
    log_signal = pyqtSignal(str)

    def __init__(self, prompt, system_context, provider, model_name, allow_commands=False):
        super().__init__()
        self.prompt = prompt
        self.system_context = system_context
        self.provider = provider
        self.model_name = model_name
        self.allow_commands = allow_commands

    def _response_text_gemini(self, resp):
        if getattr(resp, "text", None):
            return resp.text
        chunks = []
        for cand in getattr(resp, "candidates", []) or []:
            content = getattr(cand, "content", None)
            parts = getattr(content, "parts", []) if content else []
            for p in parts:
                txt = getattr(p, "text", None)
                if txt:
                    chunks.append(txt)
        return "\n".join(chunks)

    def _response_text_anthropic(self, resp):
        chunks = []
        for block in getattr(resp, "content", []) or []:
            text = getattr(block, "text", None)
            if text:
                chunks.append(text)
        return "\n".join(chunks)

    def _response_text_openai(self, resp):
        try:
            content = resp.choices[0].message.content
        except Exception:
            return ""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            chunks = []
            for item in content:
                if isinstance(item, dict):
                    txt = item.get("text") or item.get("content")
                    if txt:
                        chunks.append(str(txt))
                else:
                    txt = getattr(item, "text", None)
                    if txt:
                        chunks.append(str(txt))
            return "\n".join(chunks)
        return str(content)

    def _build_system_instruction(self):
        allowed_actions = "hotkey, press, type, wait"
        command_rule = "4. Never output command actions."
        schema_extra = ""
        if self.allow_commands:
            allowed_actions += ", command"
            command_rule = (
                "4. Command actions are allowed only when keyboard actions cannot complete the task."
            )
            schema_extra = ',\n  {"type": "command", "command": "start notepad"}'

        provider_rule = "Use your native reasoning to produce deterministic keyboard steps."
        if self.provider == "gemini":
            provider_rule = "Use 'google_search' when the task needs live facts."
        elif self.provider == "anthropic":
            provider_rule = "Do not emit prose outside the JSON array."
        elif self.provider == "openai":
            provider_rule = "Prioritize strict JSON compliance and deterministic output."

        return f"""
ROLE: Windows RPA Expert.
{self.system_context}

INSTRUCTIONS:
1. {provider_rule}
2. Output ONLY a JSON array of steps.
3. CRITICAL: Use only these action types: {allowed_actions}.
{command_rule}
5. Never output click/mouse actions.
6. Keep plan concise and deterministic.
7. The very first character of your response must be '[' and the last must be ']'.

JSON SCHEMA:
[
  {{"type": "hotkey", "keys": "win+r"}},
  {{"type": "type", "text": "chrome docs.new"}},
  {{"type": "press", "key": "enter"}}{schema_extra}
]
""".strip()

    def _generate_gemini(self, model_name):
        config = types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            response_mime_type="application/json",
            system_instruction=self._build_system_instruction(),
        )
        resp = client.models.generate_content(
            model=model_name,
            contents=self.prompt,
            config=config,
        )
        return self._response_text_gemini(resp)

    def _generate_anthropic(self, model_name):
        resp = anthropic_client.messages.create(
            model=model_name,
            max_tokens=2000,
            temperature=0,
            system=self._build_system_instruction(),
            messages=[{"role": "user", "content": self.prompt}],
        )
        return self._response_text_anthropic(resp)

    def _generate_openai(self, model_name):
        resp = openai_client.chat.completions.create(
            model=model_name,
            temperature=0,
            messages=[
                {"role": "system", "content": self._build_system_instruction()},
                {"role": "user", "content": self.prompt},
            ],
        )
        return self._response_text_openai(resp)

    def run(self):
        if self.provider == "gemini" and not client:
            self.failure.emit("No Gemini API key found. Set GEMINI_API_KEY or GOOGLE_API_KEY.")
            return
        if self.provider == "anthropic" and not anthropic_client:
            self.failure.emit("Anthropic client unavailable. Install anthropic and set ANTHROPIC_API_KEY.")
            return
        if self.provider == "openai" and not openai_client:
            self.failure.emit("OpenAI client unavailable. Install openai and set OPENAI_API_KEY.")
            return

        self.log_signal.emit(f"🧠 ANALYZING ({self.provider}:{self.model_name})...")
        model_attempts = [self.model_name]
        if self.provider == "gemini" and FALLBACK_MODEL not in model_attempts:
            model_attempts.append(FALLBACK_MODEL)
        errors = []
        for model_name in model_attempts:
            try:
                if self.provider == "gemini":
                    text = self._generate_gemini(model_name)
                elif self.provider == "anthropic":
                    text = self._generate_anthropic(model_name)
                elif self.provider == "openai":
                    text = self._generate_openai(model_name)
                else:
                    self.failure.emit(f"Unsupported provider: {self.provider}")
                    return
                steps = extract_actions_from_text(text)
                if steps is None:
                    preview = re.sub(r"\s+", " ", (text or "").strip())
                    preview = preview[:500] + ("..." if len(preview) > 500 else "")
                    self.log_signal.emit(f"⚠️ Raw output preview: {preview or '[empty response]'}")
                    self.failure.emit("AI response did not contain valid action JSON.")
                    return
                self.success.emit(steps, f"{self.provider}:{model_name}", self.allow_commands)
                return
            except Exception as e:
                errors.append(f"{model_name}: {e}")
        self.failure.emit(f"{self.provider} request failed. " + " | ".join(errors))


class Action:
    """Standardizes AI output into executable instructions."""

    SUPPORTED = {"hotkey", "type", "wait", "press", "command"}

    def __init__(self, action_input):
        if not isinstance(action_input, (str, dict)):
            raise ValueError(f"Action must be str or object, got {type(action_input).__name__}")
        if isinstance(action_input, str):
            self.raw = self._convert_string_to_obj(action_input)
        else:
            self.raw = dict(action_input)
        self.type = self._determine_type(self.raw)
        self.raw["type"] = self.type
        self._validate()

    def _convert_string_to_obj(self, text):
        t = text.lower().strip()
        if "+" in t:
            return {"type": "hotkey", "keys": t}
        if t in ["enter", "esc", "tab", "win", "space", "backspace"]:
            return {"type": "press", "key": t}
        return {"type": "type", "text": text}

    def _determine_type(self, data):
        t_val = str(data.get("type") or data.get("action") or "").lower().strip()
        if t_val in self.SUPPORTED:
            return t_val
        if "keys" in data or "hotkey" in data:
            return "hotkey"
        if "text" in data or "value" in data:
            return "type"
        if "duration" in data or "wait" in data:
            return "wait"
        return "type"

    def _validate(self):
        if self.type == "hotkey":
            val = self.raw.get("keys") or self.raw.get("hotkey")
            if not val:
                raise ValueError("hotkey action missing keys")
            if isinstance(val, str):
                parts = [k.strip() for k in val.split("+") if k.strip()]
            elif isinstance(val, list):
                parts = [str(k).strip() for k in val if str(k).strip()]
            else:
                raise ValueError("hotkey keys must be string or list")
            if not parts:
                raise ValueError("hotkey action has no valid keys")
            self.raw["keys"] = parts
        elif self.type == "press":
            key = self.raw.get("key") or self.raw.get("press")
            if not key:
                raise ValueError("press action missing key")
            self.raw["key"] = str(key).strip()
        elif self.type == "type":
            text = self.raw.get("text") or self.raw.get("value")
            if text is None:
                raise ValueError("type action missing text")
            txt = str(text)
            if len(txt) > 5000:
                raise ValueError("type action text too long (>5000 chars)")
            self.raw["text"] = txt
        elif self.type == "wait":
            raw_val = self.raw.get("duration") or self.raw.get("wait") or 1.0
            val = float(raw_val)
            if val < 0 or val > 120:
                raise ValueError("wait duration must be between 0 and 120 seconds")
            self.raw["duration"] = val
        elif self.type == "command":
            cmd = self.raw.get("command")
            if not cmd:
                raise ValueError("command action missing command")
            self.raw["command"] = str(cmd)

    def _normalize_key(self, key):
        mapping = {
            "win": "winleft",
            "cmd": "command",
            "control": "ctrl",
            "return": "enter",
        }
        k = str(key).lower().strip()
        return mapping.get(k, k)

    def execute(self, logger_callback, allow_shell_commands=False):
        try:
            if self.type == "type":
                text = self.raw.get("text")
                logger_callback(f"🔤 TYPE: {text}")
                pyautogui.write(str(text), interval=0.01)
            elif self.type == "hotkey":
                val = self.raw.get("keys")
                keys = [self._normalize_key(k) for k in val]
                logger_callback(f"⌨️ HOTKEY: {' + '.join(keys)}")
                pyautogui.hotkey(*keys)
            elif self.type == "press":
                val = self._normalize_key(self.raw.get("key"))
                logger_callback(f"🔘 PRESS: {val}")
                pyautogui.press(val)
            elif self.type == "wait":
                val = float(self.raw.get("duration", 1.0))
                logger_callback(f"⏱️ WAIT: {val}s")
                time.sleep(val)
            elif self.type == "command":
                cmd = self.raw.get("command")
                logger_callback(f"💻 CMD: {cmd}")
                if not allow_shell_commands:
                    raise RuntimeError("command action blocked (enable 'Allow High-Risk Commands from AI')")
                subprocess.Popen(cmd, shell=True)
            return True
        except Exception as e:
            logger_callback(f"❌ ERROR: {str(e)}")
            return False


class ExecutionWorker(QThread):
    step_started = pyqtSignal(int)
    step_finished = pyqtSignal(int)
    log_signal = pyqtSignal(str)
    workflow_done = pyqtSignal(bool)

    def __init__(self, actions, step_mode=False, allow_shell_commands=False):
        super().__init__()
        self.actions = actions
        self.step_mode = step_mode
        self.allow_shell_commands = allow_shell_commands
        self.mutex = QMutex()
        self.condition = QWaitCondition()
        self._is_running = True
        self._step_permits = 0

    def run(self):
        self.log_signal.emit("🚀 Starting in 3s...")
        time.sleep(3.0)
        success = True
        for i, action in enumerate(self.actions):
            if not self._is_running:
                success = False
                break
            if self.step_mode:
                self.mutex.lock()
                while self._step_permits == 0 and self._is_running:
                    self.condition.wait(self.mutex)
                if not self._is_running:
                    self.mutex.unlock()
                    success = False
                    break
                self._step_permits -= 1
                self.mutex.unlock()
            self.step_started.emit(i)
            if not action.execute(self.log_signal.emit, allow_shell_commands=self.allow_shell_commands):
                success = False
                break
            self.step_finished.emit(i)
            time.sleep(0.2)
        self.workflow_done.emit(success)

    def resume(self):
        self.mutex.lock()
        self._step_permits += 1
        self.condition.wakeAll()
        self.mutex.unlock()

    def stop(self):
        self.mutex.lock()
        self._is_running = False
        self.condition.wakeAll()
        self.mutex.unlock()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Multi-Model RPA Studio v12.0 - Keyboard Only Edition")
        screen = QApplication.primaryScreen()
        if screen:
            avail = screen.availableGeometry()
            target_w = min(avail.width(), max(980, int(avail.width() * 0.9)))
            target_h = min(avail.height(), max(700, int(avail.height() * 0.9)))
            self.resize(target_w, target_h)
            self.move(
                avail.x() + max(0, (avail.width() - target_w) // 2),
                avail.y() + max(0, (avail.height() - target_h) // 2),
            )
        else:
            self.setGeometry(100, 100, 1160, 820)
        self.worker = None
        self.ai_worker = None
        self._is_running = False
        self._is_compiling = False
        self.state_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workflow_states.json")
        self.workflow_states = {}
        self.setup_ui()
        self._apply_theme()
        self._load_workflow_states()
        self._refresh_state_combo()
        self._set_running_ui_state(False)

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        header = QHBoxLayout()
        title_wrap = QVBoxLayout()
        self.title_label = QLabel("Multi-Model RPA Studio")
        self.title_label.setObjectName("appTitle")
        self.subtitle_label = QLabel("Compile keyboard workflows, run safely, and save reusable setup states.")
        self.subtitle_label.setObjectName("appSubtitle")
        title_wrap.addWidget(self.title_label)
        title_wrap.addWidget(self.subtitle_label)
        self.status_badge = QLabel("IDLE")
        self.status_badge.setObjectName("statusBadge")
        self.status_badge.setProperty("state", "idle")
        self.status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_badge.setMinimumWidth(120)
        header.addLayout(title_wrap)
        header.addStretch()
        header.addWidget(self.status_badge)
        layout.addLayout(header)
        split = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(split, 1)

        left_widget = QWidget()
        left_lay = QVBoxLayout(left_widget)
        left_lay.setContentsMargins(0, 0, 0, 0)
        left_lay.setSpacing(10)

        right_widget = QWidget()
        right_lay = QVBoxLayout(right_widget)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(10)

        ctx_grp = QGroupBox("System Context & Rules")
        ctx_lay = QVBoxLayout(ctx_grp)
        self.context_input = QTextEdit()
        self.context_input.setMinimumHeight(130)
        self.context_input.setMaximumHeight(190)
        self.context_input.setText(
            "SYSTEM: Windows 11. Use 'win+r' then 'chrome docs.new' for document tasks. "
            "Use 'ctrl+a' and 'backspace' to clear existing text. "
            "MANDATORY: Write final output to docs.new. "
            "At the end, open a dedicated Chrome instance with one tab for every search source used. "
            "NOTE: This system is keyboard-only. Do not use clicks."
        )
        ctx_lay.addWidget(self.context_input)
        left_lay.addWidget(ctx_grp)

        ai_grp = QGroupBox("Task Compiler")
        ai_lay = QVBoxLayout(ai_grp)
        self.ai_input = QLineEdit()
        self.ai_input.setPlaceholderText("Task: 'Research the 2024 Olympic results and summarize them in a Doc'")
        self.ai_input.returnPressed.connect(self.ask_ai)
        self.model_combo = QComboBox()
        self._populate_model_dropdown()
        self.ai_btn = QPushButton("Compile Workflow")
        self.ai_btn.clicked.connect(self.ask_ai)
        ai_lay.addWidget(self.ai_input)
        ai_row = QHBoxLayout()
        ai_row.addWidget(self.model_combo, 2)
        ai_row.addWidget(self.ai_btn, 1)
        ai_lay.addLayout(ai_row)
        left_lay.addWidget(ai_grp)

        states_grp = QGroupBox("Workflow States")
        states_lay = QVBoxLayout(states_grp)
        states_lay.setSpacing(8)

        state_top_row = QHBoxLayout()
        self.state_combo = QComboBox()
        self.state_combo.currentIndexChanged.connect(self._on_state_selection_changed)
        self.load_state_btn = QPushButton("Load")
        self.load_state_btn.clicked.connect(self.load_selected_state)
        state_top_row.addWidget(self.state_combo, 1)
        state_top_row.addWidget(self.load_state_btn)
        states_lay.addLayout(state_top_row)

        state_action_row = QHBoxLayout()
        self.save_new_btn = QPushButton("Save New")
        self.save_new_btn.clicked.connect(self.save_new_state)
        self.save_changes_btn = QPushButton("Save Changes")
        self.save_changes_btn.clicked.connect(self.save_state_changes)
        self.rename_state_btn = QPushButton("Rename")
        self.rename_state_btn.clicked.connect(self.rename_selected_state)
        self.delete_state_btn = QPushButton("Delete")
        self.delete_state_btn.setObjectName("dangerSmall")
        self.delete_state_btn.clicked.connect(self.delete_selected_state)
        state_action_row.addWidget(self.save_new_btn)
        state_action_row.addWidget(self.save_changes_btn)
        state_action_row.addWidget(self.rename_state_btn)
        state_action_row.addWidget(self.delete_state_btn)
        states_lay.addLayout(state_action_row)

        notes_row = QHBoxLayout()
        notes_label = QLabel("State Notes")
        notes_label.setMinimumWidth(90)
        self.state_notes_input = QLineEdit()
        self.state_notes_input.setPlaceholderText("Purpose, scenario, or training notes for this saved state.")
        notes_row.addWidget(notes_label)
        notes_row.addWidget(self.state_notes_input, 1)
        states_lay.addLayout(notes_row)

        self.state_meta_label = QLabel("No saved state selected.")
        self.state_meta_label.setObjectName("metaLabel")
        states_lay.addWidget(self.state_meta_label)
        left_lay.addWidget(states_grp)

        controls_grp = QGroupBox("Execution Controls")
        controls_lay = QVBoxLayout(controls_grp)
        self.step_mode_cb = QCheckBox("Step Mode")
        self.allow_commands_cb = QCheckBox("Allow High-Risk Commands from AI")
        self.allow_commands_cb.setChecked(DEFAULT_ALLOW_SHELL_COMMANDS)
        self.allow_commands_cb.setToolTip(
            "When enabled, command actions from AI/manual steps run directly in your Windows shell."
        )
        self.allow_commands_cb.setStyleSheet("color: #fca5a5; font-weight: bold;")
        controls_lay.addWidget(self.step_mode_cb)
        controls_lay.addWidget(self.allow_commands_cb)
        run_row = QHBoxLayout()
        self.next_btn = QPushButton("Next Step")
        self.next_btn.setEnabled(False)
        self.next_btn.clicked.connect(lambda: self.worker.resume() if self.worker else None)
        self.run_btn = QPushButton("▶ RUN")
        self.run_btn.setObjectName("primaryRun")
        self.run_btn.clicked.connect(self.run_flow)
        self.stop_btn = QPushButton("■ STOP")
        self.stop_btn.setObjectName("dangerStop")
        self.stop_btn.clicked.connect(self.stop_flow)
        self.stop_btn.setEnabled(False)
        self.clear_btn = QPushButton("Clear List")
        self.clear_btn.clicked.connect(self.clear_steps)
        run_row.addWidget(self.next_btn)
        run_row.addWidget(self.run_btn)
        run_row.addWidget(self.stop_btn)
        run_row.addWidget(self.clear_btn)
        controls_lay.addLayout(run_row)
        left_lay.addWidget(controls_grp)
        left_lay.addStretch()

        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Status", "Instruction"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked | QAbstractItemView.EditTrigger.EditKeyPressed
        )

        table_grp = QGroupBox("Workflow Steps")
        table_lay = QVBoxLayout(table_grp)
        table_lay.addWidget(self.table)
        table_tools = QHBoxLayout()
        self.add_step_btn = QPushButton("+ Add Step")
        self.add_step_btn.clicked.connect(self.add_manual_step)
        self.delete_step_btn = QPushButton("Delete Selected Step")
        self.delete_step_btn.clicked.connect(self.delete_selected_steps)
        table_tools.addWidget(self.add_step_btn)
        table_tools.addWidget(self.delete_step_btn)
        table_tools.addStretch()
        table_lay.addLayout(table_tools)
        right_lay.addWidget(table_grp, 1)

        self.logs = QTextEdit()
        self.logs.setReadOnly(True)
        self.logs.setMinimumHeight(170)
        self.logs.setMaximumHeight(250)
        self.logs.setObjectName("logConsole")
        logs_grp = QGroupBox("Runtime Logs")
        logs_lay = QVBoxLayout(logs_grp)
        logs_lay.addWidget(self.logs)
        logs_tools = QHBoxLayout()
        self.clear_logs_btn = QPushButton("Clear Logs")
        self.clear_logs_btn.clicked.connect(lambda: self.logs.clear())
        logs_tools.addStretch()
        logs_tools.addWidget(self.clear_logs_btn)
        logs_lay.addLayout(logs_tools)
        right_lay.addWidget(logs_grp)

        split.addWidget(left_widget)
        split.addWidget(right_widget)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 2)
        split.setSizes([430, 760])

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(1500)
        if self.ai_worker and self.ai_worker.isRunning():
            self.ai_worker.wait(1000)
        super().closeEvent(event)

    def log(self, msg):
        self.logs.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

    def _apply_theme(self):
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background-color: #0e1525;
                color: #e5e7eb;
                font-family: "Segoe UI";
                font-size: 14px;
            }
            QLabel#appTitle {
                font-size: 21px;
                font-weight: 700;
                color: #f8fafc;
            }
            QLabel#appSubtitle {
                font-size: 12px;
                color: #93a4ba;
            }
            QLabel#metaLabel {
                color: #8ea5c3;
                font-size: 12px;
            }
            QLabel#statusBadge {
                border-radius: 11px;
                padding: 4px 12px;
                font-weight: 700;
                color: #f8fafc;
            }
            QLabel#statusBadge[state="idle"] { background: #14532d; }
            QLabel#statusBadge[state="compiling"] { background: #1d4ed8; }
            QLabel#statusBadge[state="running"] { background: #b45309; }
            QLabel#statusBadge[state="error"] { background: #991b1b; }
            QGroupBox {
                border: 1px solid #273446;
                border-radius: 10px;
                margin-top: 14px;
                padding: 12px;
                font-weight: 600;
                background: #111c30;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 6px;
                color: #9cc2ff;
                font-weight: 700;
            }
            QLineEdit, QTextEdit, QComboBox, QTableWidget {
                background: #0b1322;
                border: 1px solid #31465f;
                border-radius: 8px;
                padding: 8px 10px;
                color: #f1f5f9;
                selection-background-color: #1d4ed8;
            }
            QLineEdit, QComboBox {
                min-height: 40px;
            }
            QComboBox::drop-down {
                border: none;
                width: 24px;
            }
            QTableWidget {
                gridline-color: #1f2c40;
                alternate-background-color: #0e1a2e;
            }
            QHeaderView::section {
                background-color: #18263c;
                color: #a8c4ea;
                border: none;
                padding: 6px;
                font-weight: 700;
            }
            QTextEdit#logConsole {
                background: #070f1c;
                color: #7fe08d;
                font-family: "Consolas";
            }
            QPushButton {
                background: #1f3654;
                color: #f8fafc;
                border: 1px solid #365074;
                border-radius: 8px;
                padding: 10px 14px;
                min-height: 42px;
                font-weight: 600;
            }
            QPushButton:hover { background: #284364; }
            QPushButton:pressed { background: #132841; }
            QPushButton:disabled {
                background: #263246;
                color: #7a879b;
                border: 1px solid #324155;
            }
            QPushButton#primaryRun {
                background: #166534;
                border: 1px solid #15803d;
                min-height: 44px;
                font-weight: 700;
            }
            QPushButton#primaryRun:hover { background: #15803d; }
            QPushButton#dangerStop, QPushButton#dangerSmall {
                background: #7f1d1d;
                border: 1px solid #991b1b;
                font-weight: 700;
            }
            QPushButton#dangerStop:hover, QPushButton#dangerSmall:hover { background: #991b1b; }
            QCheckBox {
                spacing: 6px;
                color: #d6deea;
            }
            """
        )

    def _set_status_badge(self, text, state):
        self.status_badge.setText(text)
        self.status_badge.setProperty("state", state)
        self.status_badge.style().unpolish(self.status_badge)
        self.status_badge.style().polish(self.status_badge)
        self.status_badge.update()

    def _timestamp(self):
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _populate_model_dropdown(self):
        self.model_combo.clear()
        for item in MODEL_OPTIONS:
            self.model_combo.addItem(item["label"], item)
        # Try to keep Gemini env selection as default if present.
        for i in range(self.model_combo.count()):
            data = self.model_combo.itemData(i)
            if data and data.get("provider") == "gemini" and data.get("model") == DEFAULT_MODEL:
                self.model_combo.setCurrentIndex(i)
                break

    def _selected_model_config(self):
        data = self.model_combo.currentData()
        if isinstance(data, dict):
            return data
        return {"provider": "gemini", "model": DEFAULT_MODEL, "label": f"Google Gemini | {DEFAULT_MODEL}"}

    def _provider_ready_message(self, provider):
        if provider == "gemini":
            if client:
                return ""
            return "No Gemini API key found. Set GEMINI_API_KEY or GOOGLE_API_KEY."
        if provider == "anthropic":
            if anthropic is None:
                return "Anthropic SDK missing. Install with: pip install anthropic"
            if not ANTHROPIC_KEY:
                return "ANTHROPIC_API_KEY is not set."
            if not anthropic_client:
                return "Anthropic client failed to initialize."
            return ""
        if provider == "openai":
            if OpenAI is None:
                return "OpenAI SDK missing. Install with: pip install openai"
            if not OPENAI_KEY:
                return "OPENAI_API_KEY is not set."
            if not openai_client:
                return "OpenAI client failed to initialize."
            return ""
        return f"Unsupported provider: {provider}"

    def clear_steps(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Cannot clear steps while execution is running.")
            return
        self.table.setRowCount(0)
        self.log("🧹 Cleared all workflow steps.")

    def add_manual_step(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Cannot add steps while execution is running.")
            return
        row = self._append_table_row("Ready", '{"type": "wait", "duration": 1}')
        self.table.setCurrentCell(row, 1)

    def delete_selected_steps(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Cannot delete steps while execution is running.")
            return
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()}, reverse=True)
        if not rows:
            self.log("⚠️ Select one or more rows to delete.")
            return
        for row in rows:
            self.table.removeRow(row)
        self.log(f"🗑️ Removed {len(rows)} step(s).")

    def _append_table_row(self, status, instruction):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(status))
        self.table.setItem(row, 1, QTableWidgetItem(instruction))
        return row

    def _set_row_status(self, row, label, color=None):
        status_item = self.table.item(row, 0)
        if status_item is None:
            status_item = QTableWidgetItem(label)
            self.table.setItem(row, 0, status_item)
        else:
            status_item.setText(label)
        if color is not None:
            status_item.setBackground(color)

    def _set_running_ui_state(self, running):
        self._is_running = running
        self.run_btn.setEnabled(not running)
        self.ai_btn.setEnabled(not running and not self._is_compiling)
        self.ai_input.setEnabled(not running and not self._is_compiling)
        self.model_combo.setEnabled(not running and not self._is_compiling)
        self.clear_btn.setEnabled(not running)
        self.add_step_btn.setEnabled(not running)
        self.delete_step_btn.setEnabled(not running)
        self.stop_btn.setEnabled(running)
        self.step_mode_cb.setEnabled(not running)
        self.allow_commands_cb.setEnabled(not running)
        self.next_btn.setEnabled(running and self.step_mode_cb.isChecked())
        self.state_combo.setEnabled(not running)
        self.state_notes_input.setEnabled(not running)
        self.save_new_btn.setEnabled(not running)
        self.save_changes_btn.setEnabled(not running)
        self.load_state_btn.setEnabled(not running)
        self.rename_state_btn.setEnabled(not running)
        self.delete_state_btn.setEnabled(not running)
        if running:
            self._set_status_badge("RUNNING", "running")
        elif self._is_compiling:
            self._set_status_badge("COMPILING", "compiling")
        else:
            self._set_status_badge("IDLE", "idle")

    def _set_compile_ui_state(self, compiling):
        self._is_compiling = compiling
        self.ai_btn.setEnabled(not compiling and not self._is_running)
        self.ai_input.setEnabled(not compiling and not self._is_running)
        self.model_combo.setEnabled(not compiling and not self._is_running)
        if compiling and not self._is_running:
            self._set_status_badge("COMPILING", "compiling")
        elif not self._is_running:
            self._set_status_badge("IDLE", "idle")

    def _capture_rows(self):
        rows = []
        for row in range(self.table.rowCount()):
            status_item = self.table.item(row, 0)
            instruction_item = self.table.item(row, 1)
            rows.append(
                {
                    "status": status_item.text() if status_item else "Ready",
                    "instruction": instruction_item.text() if instruction_item else "",
                }
            )
        return rows

    def _restore_rows(self, rows):
        self.table.setRowCount(0)
        for entry in rows or []:
            if isinstance(entry, dict):
                status = str(entry.get("status") or "Ready")
                instruction = str(entry.get("instruction") or "")
            else:
                status = "Ready"
                instruction = str(entry)
            self._append_table_row(status, instruction)

    def _build_state_payload(self, state_name, created_at=None):
        model = self._selected_model_config()
        return {
            "name": state_name,
            "created_at": created_at or self._timestamp(),
            "updated_at": self._timestamp(),
            "notes": self.state_notes_input.text().strip(),
            "system_context": self.context_input.toPlainText(),
            "task_prompt": self.ai_input.text(),
            "model_provider": model.get("provider", "gemini"),
            "model_name": model.get("model", DEFAULT_MODEL),
            "step_mode": self.step_mode_cb.isChecked(),
            "allow_high_risk_commands": self.allow_commands_cb.isChecked(),
            "rows": self._capture_rows(),
        }

    def _normalize_state_payload(self, state_name, payload):
        if not isinstance(payload, dict):
            return None
        created_at = str(payload.get("created_at") or self._timestamp())
        updated_at = str(payload.get("updated_at") or created_at)
        rows = payload.get("rows")
        normalized_rows = []
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict):
                    status = str(row.get("status") or "Ready")
                    instruction = str(row.get("instruction") or "")
                else:
                    status = "Ready"
                    instruction = str(row)
                normalized_rows.append({"status": status, "instruction": instruction})
        else:
            legacy_steps = payload.get("steps")
            if isinstance(legacy_steps, list):
                for step in legacy_steps:
                    if isinstance(step, str):
                        instruction = step
                    else:
                        instruction = json.dumps(step, ensure_ascii=False)
                    normalized_rows.append({"status": "Ready", "instruction": instruction})
        return {
            "name": state_name,
            "created_at": created_at,
            "updated_at": updated_at,
            "notes": str(payload.get("notes") or ""),
            "system_context": str(payload.get("system_context") or payload.get("context") or ""),
            "task_prompt": str(payload.get("task_prompt") or ""),
            "model_provider": str(payload.get("model_provider") or "gemini"),
            "model_name": str(payload.get("model_name") or DEFAULT_MODEL),
            "step_mode": bool(payload.get("step_mode", False)),
            "allow_high_risk_commands": bool(payload.get("allow_high_risk_commands", False)),
            "rows": normalized_rows,
        }

    def _persist_workflow_states(self):
        payload = {
            "version": 1,
            "saved_at": self._timestamp(),
            "states": self.workflow_states,
        }
        temp_path = f"{self.state_file_path}.tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(temp_path, self.state_file_path)

    def _load_workflow_states(self):
        self.workflow_states = {}
        if not os.path.exists(self.state_file_path):
            return
        try:
            with open(self.state_file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw_states = data.get("states", {})
            if isinstance(raw_states, dict):
                source_items = raw_states.items()
            elif isinstance(raw_states, list):
                source_items = []
                for item in raw_states:
                    if isinstance(item, dict):
                        source_items.append((str(item.get("name") or ""), item))
            else:
                source_items = []
            for key, value in source_items:
                name = str(key).strip()
                if not name:
                    continue
                normalized = self._normalize_state_payload(name, value)
                if normalized:
                    self.workflow_states[name] = normalized
            if self.workflow_states:
                self.log(f"📚 Loaded {len(self.workflow_states)} saved state(s).")
        except Exception as e:
            self.log(f"⚠️ Failed to load workflow states: {e}")

    def _selected_state_name(self):
        data = self.state_combo.currentData()
        if isinstance(data, str) and data.strip():
            return data.strip()
        return None

    def _refresh_state_combo(self, select_name=None):
        previous_name = self._selected_state_name()
        target_name = select_name or previous_name
        self.state_combo.blockSignals(True)
        self.state_combo.clear()
        self.state_combo.addItem("-- Select Saved State --", None)
        for state_name in sorted(self.workflow_states.keys(), key=str.casefold):
            self.state_combo.addItem(state_name, state_name)
        target_index = 0
        if target_name:
            idx = self.state_combo.findData(target_name)
            if idx >= 0:
                target_index = idx
        self.state_combo.setCurrentIndex(target_index)
        self.state_combo.blockSignals(False)
        self._on_state_selection_changed(self.state_combo.currentIndex())

    def _set_model_selection(self, provider, model_name):
        for i in range(self.model_combo.count()):
            data = self.model_combo.itemData(i)
            if isinstance(data, dict) and data.get("provider") == provider and data.get("model") == model_name:
                self.model_combo.setCurrentIndex(i)
                return

    def _on_state_selection_changed(self, _index):
        state_name = self._selected_state_name()
        if not state_name:
            self.state_notes_input.clear()
            self.state_meta_label.setText("No saved state selected.")
            return
        payload = self.workflow_states.get(state_name)
        if not payload:
            self.state_meta_label.setText("Selected state is unavailable.")
            return
        if self.state_notes_input.text() != payload.get("notes", ""):
            self.state_notes_input.setText(payload.get("notes", ""))
        step_count = len(payload.get("rows", []))
        updated = payload.get("updated_at", "unknown")
        self.state_meta_label.setText(f"State: {state_name} | Updated: {updated} | Steps: {step_count}")

    def save_new_state(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Cannot save state while execution is running.")
            return
        name, ok = QInputDialog.getText(self, "Save New State", "State name:")
        if not ok:
            return
        state_name = (name or "").strip()
        if not state_name:
            QMessageBox.warning(self, "Invalid Name", "State name cannot be empty.")
            return
        if state_name in self.workflow_states:
            QMessageBox.warning(self, "Name Exists", "A state with that name already exists.")
            return
        self.workflow_states[state_name] = self._build_state_payload(state_name)
        try:
            self._persist_workflow_states()
            self._refresh_state_combo(select_name=state_name)
            self.log(f"💾 Saved new state '{state_name}'.")
        except Exception as e:
            self.log(f"❌ Failed to save state: {e}")
            QMessageBox.critical(self, "Save Error", f"Could not save state:\n{e}")

    def save_state_changes(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Cannot update state while execution is running.")
            return
        state_name = self._selected_state_name()
        if not state_name:
            self.log("⚠️ Select a saved state first, or click Save New.")
            return
        existing = self.workflow_states.get(state_name, {})
        created_at = existing.get("created_at")
        self.workflow_states[state_name] = self._build_state_payload(state_name, created_at=created_at)
        try:
            self._persist_workflow_states()
            self._refresh_state_combo(select_name=state_name)
            self.log(f"📝 Updated state '{state_name}'.")
        except Exception as e:
            self.log(f"❌ Failed to update state: {e}")
            QMessageBox.critical(self, "Save Error", f"Could not update state:\n{e}")

    def load_selected_state(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Cannot load state while execution is running.")
            return
        state_name = self._selected_state_name()
        if not state_name:
            self.log("⚠️ Select a state to load.")
            return
        payload = self.workflow_states.get(state_name)
        if not payload:
            self.log("⚠️ Selected state does not exist.")
            return
        self.context_input.setText(payload.get("system_context", ""))
        self.ai_input.setText(payload.get("task_prompt", ""))
        self._set_model_selection(payload.get("model_provider"), payload.get("model_name"))
        self.step_mode_cb.setChecked(bool(payload.get("step_mode", False)))
        self.allow_commands_cb.setChecked(bool(payload.get("allow_high_risk_commands", False)))
        self.state_notes_input.setText(payload.get("notes", ""))
        self._restore_rows(payload.get("rows", []))
        self._on_state_selection_changed(self.state_combo.currentIndex())
        self.log(f"📂 Loaded state '{state_name}'.")

    def rename_selected_state(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Cannot rename state while execution is running.")
            return
        old_name = self._selected_state_name()
        if not old_name:
            self.log("⚠️ Select a state to rename.")
            return
        new_name, ok = QInputDialog.getText(self, "Rename State", "New state name:", text=old_name)
        if not ok:
            return
        new_name = (new_name or "").strip()
        if not new_name:
            QMessageBox.warning(self, "Invalid Name", "State name cannot be empty.")
            return
        if new_name == old_name:
            return
        if new_name in self.workflow_states:
            QMessageBox.warning(self, "Name Exists", "A state with that name already exists.")
            return
        payload = self.workflow_states.pop(old_name, None)
        if payload is None:
            self.log("⚠️ Selected state no longer exists.")
            return
        payload["name"] = new_name
        payload["updated_at"] = self._timestamp()
        self.workflow_states[new_name] = payload
        try:
            self._persist_workflow_states()
            self._refresh_state_combo(select_name=new_name)
            self.log(f"✏️ Renamed state '{old_name}' to '{new_name}'.")
        except Exception as e:
            self.log(f"❌ Failed to rename state: {e}")
            QMessageBox.critical(self, "Rename Error", f"Could not rename state:\n{e}")

    def delete_selected_state(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Cannot delete state while execution is running.")
            return
        state_name = self._selected_state_name()
        if not state_name:
            self.log("⚠️ Select a state to delete.")
            return
        answer = QMessageBox.question(
            self,
            "Delete State",
            f"Delete saved state '{state_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.workflow_states.pop(state_name, None)
        try:
            self._persist_workflow_states()
            self._refresh_state_combo()
            self.log(f"🗑️ Deleted state '{state_name}'.")
        except Exception as e:
            self.log(f"❌ Failed to delete state: {e}")
            QMessageBox.critical(self, "Delete Error", f"Could not delete state:\n{e}")

    def _parse_actions_from_table(self, allow_shell_commands=False):
        actions = []
        for row in range(self.table.rowCount()):
            cell = self.table.item(row, 1)
            if cell is None or not cell.text().strip():
                self._set_row_status(row, "Invalid", Qt.GlobalColor.red)
                raise ValueError(f"Row {row + 1}: missing instruction JSON")
            try:
                payload = json.loads(cell.text())
                action = Action(payload)
                if action.type == "command" and not allow_shell_commands:
                    self._set_row_status(row, "Blocked", Qt.GlobalColor.red)
                    raise ValueError("command action is blocked (enable 'Allow High-Risk Commands from AI')")
                actions.append(action)
                self._set_row_status(row, "Ready", Qt.GlobalColor.transparent)
            except Exception as e:
                self._set_row_status(row, "Invalid", Qt.GlobalColor.red)
                raise ValueError(f"Row {row + 1}: {e}") from e
        return actions

    def run_flow(self):
        if self.worker and self.worker.isRunning():
            self.log("⚠️ Workflow is already running.")
            return
        if self.table.rowCount() == 0:
            self.log("⚠️ No steps to run.")
            return
        allow_shell_commands = self.allow_commands_cb.isChecked()
        try:
            actions = self._parse_actions_from_table(allow_shell_commands=allow_shell_commands)
        except Exception as e:
            self.log(f"❌ Validation error: {e}")
            return

        if allow_shell_commands:
            self.log("⚠️ High-risk command execution is ENABLED for this run.")
        self.worker = ExecutionWorker(
            actions,
            self.step_mode_cb.isChecked(),
            allow_shell_commands=allow_shell_commands,
        )
        self.worker.step_started.connect(lambda i: self._set_row_status(i, "Running", Qt.GlobalColor.yellow))
        self.worker.step_finished.connect(lambda i: self._set_row_status(i, "Done", Qt.GlobalColor.green))
        self.worker.log_signal.connect(self.log)
        self.worker.workflow_done.connect(self._on_workflow_done)
        self._set_running_ui_state(True)
        self.worker.start()

    def stop_flow(self):
        if self.worker and self.worker.isRunning():
            self.log("🛑 Stop requested.")
            self.worker.stop()
        else:
            self.log("⚠️ No active workflow to stop.")

    def _on_workflow_done(self, success):
        self._set_running_ui_state(False)
        if success:
            self.log("✅ Done.")
        else:
            self.log("⚠️ Workflow stopped or failed.")

    def _insert_actions(self, raw_list, allow_command_steps=False):
        inserted = 0
        for item in raw_list[:MAX_AI_STEPS]:
            try:
                action = Action(item)
                if action.type == "command" and not allow_command_steps:
                    self.log("⚠️ Skipped AI command step: high-risk commands are disabled.")
                    continue
                self._append_table_row("Ready", json.dumps(action.raw, ensure_ascii=False))
                inserted += 1
            except Exception as e:
                self.log(f"⚠️ Skipped invalid AI step: {e}")
        return inserted

    def ask_ai(self):
        prompt = self.ai_input.text()
        if not prompt.strip():
            self.log("⚠️ Enter a task before compiling.")
            return
        if self.ai_worker and self.ai_worker.isRunning():
            self.log("⚠️ Compile already in progress.")
            return
        selected = self._selected_model_config()
        provider = selected["provider"]
        model_name = selected["model"]
        readiness_error = self._provider_ready_message(provider)
        if readiness_error:
            self.log(f"❌ {readiness_error}")
            return

        allow_command_steps = self.allow_commands_cb.isChecked()
        if allow_command_steps:
            self.log("⚠️ High-risk command generation is ENABLED for this compile.")
        self.log(f"🧩 Provider/model selected: {provider}:{model_name}")
        self._set_compile_ui_state(True)
        self.ai_worker = AICompileWorker(
            prompt.strip(),
            self.context_input.toPlainText(),
            provider=provider,
            model_name=model_name,
            allow_commands=allow_command_steps,
        )
        self.ai_worker.log_signal.connect(self.log)
        self.ai_worker.failure.connect(self._on_ai_failure)
        self.ai_worker.success.connect(self._on_ai_success)
        self.ai_worker.start()

    def _on_ai_success(self, raw_list, model_name, allow_command_steps):
        self._set_compile_ui_state(False)
        if not isinstance(raw_list, list):
            self.log("❌ AI response was not a list.")
            return
        inserted = self._insert_actions(raw_list, allow_command_steps=allow_command_steps)
        if len(raw_list) > MAX_AI_STEPS:
            self.log(f"⚠️ Truncated steps to max limit ({MAX_AI_STEPS}).")
        self.log(f"✨ Compiled {inserted} valid RPA steps via {model_name}.")
        self.ai_input.clear()

    def _on_ai_failure(self, message):
        self._set_compile_ui_state(False)
        self._set_status_badge("ERROR", "error")
        self.log(f"❌ Error: {message}")
        if not self._is_running:
            self._set_status_badge("IDLE", "idle")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = MainWindow()
    w.show()
    sys.exit(app.exec())
