"""
config.py — Paths, environment, model constants, and design tokens.
All other modules import from here. Nothing else lives here.
"""
from __future__ import annotations
import os, sys
from pathlib import Path

# ═══════════════════════════════════════════════════════════════════════════════
# §1  PATHS
# ═══════════════════════════════════════════════════════════════════════════════
AGENT_DIR    = Path(__file__).resolve().parent
TOOLS_DIR    = Path(r"C:\\Users\\Garrett\\Desktop\\AGENT\\babyagent_training-main\\babyagent_training-main\\Files\\tools")
WORKFLOW_DIR = AGENT_DIR / "workflows"
MEM_DB_PATH  = AGENT_DIR / "memory.db"

TOOLS_DIR    = Path(r"C:\\Users\\Garrett\\Desktop\\AGENT\\babyagent_training-main\\babyagent_training-main\\Files\\tools")
WORKFLOW_DIR.mkdir(exist_ok=True)

if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

# inside config.py
try:
    from python_agent import VENV_DIR
    VENV_DIR_STR = str(VENV_DIR)
except ImportError:
    VENV_DIR_STR = ""
# ═══════════════════════════════════════════════════════════════════════════════
# §2  ENVIRONMENT  (Windows registry → os.environ)
# ═══════════════════════════════════════════════════════════════════════════════
def load_env_from_registry() -> None:
    """On Windows, pull HKCU and HKLM environment keys into os.environ
    so API keys set via System Properties are available without a restart."""
    if sys.platform != "win32":
        return
    try:
        import winreg
        hives = [
            (winreg.HKEY_CURRENT_USER,  r"Environment"),
            (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        ]
        for root, sub in hives:
            try:
                with winreg.OpenKey(root, sub) as k:
                    i = 0
                    while True:
                        try:
                            name, value, _ = winreg.EnumValue(k, i)
                            i += 1
                            if name not in os.environ:
                                os.environ[name] = value
                        except OSError:
                            break
            except OSError:
                continue
    except Exception:
        pass


load_env_from_registry()

# Suppress noisy pydantic / logfire warnings before any imports
os.environ.setdefault("PYDANTIC_DISABLE_PLUGINS", "1")
os.environ.setdefault("LOGFIRE_IGNORE_NO_CONFIG", "1")


# ═══════════════════════════════════════════════════════════════════════════════
# §3  MODEL IDENTIFIERS
# ═══════════════════════════════════════════════════════════════════════════════
MODEL_SONNET = "claude-sonnet-4-6"
MODEL_HAIKU  = "claude-haiku-4-5-20251001"
MODEL_GEMINI = "gemini-3.1-flash-lite-preview"
MODEL_GROQ   = "llama-3.1-8b-instant"

# Display labels shown in the UI dropdown — order = default first
MODEL_OPTIONS = [
    "Gemini 3.1 Flash-Lite",
    "Claude Sonnet 4.6",
    "Claude Haiku 4.5",
    "Groq Llama 3.1 8B",
]

# ── Helper: map display label → api string ────────────────────────────────────
def model_api_id(label: str) -> str:
    if "Sonnet" in label: return MODEL_SONNET
    if "Haiku"  in label: return MODEL_HAIKU
    if "Gemini" in label: return MODEL_GEMINI
    return MODEL_GROQ

def is_sonnet(label: str) -> bool: return "Sonnet" in label
def is_haiku(label:  str) -> bool: return "Haiku"  in label
def is_gemini(label: str) -> bool: return "Gemini" in label
def is_groq(label:   str) -> bool: return "Groq"   in label
def is_claude(label: str) -> bool: return "Sonnet" in label or "Haiku" in label


# ═══════════════════════════════════════════════════════════════════════════════
# §4  VOICE
# ═══════════════════════════════════════════════════════════════════════════════
GROQ_VOICES    = ["autumn", "diana", "hannah", "austin", "daniel", "troy"]
RECORD_SECONDS = 5
RECORD_RATE    = 16_000


# ═══════════════════════════════════════════════════════════════════════════════
# §5  DESIGN TOKENS
# ═══════════════════════════════════════════════════════════════════════════════

# ── Background layers (darkest → lightest) ────────────────────────────────────
BG        = "#09090b"    # main window / chat area
BG_INPUT  = "#101014"    # input box / status bar
BG_TRAY   = "#0c0c10"    # voice tray
BG_MODEL  = "#0b0b0e"    # model selector bar
BG_PANEL  = "#0d0d13"    # workflow panel / image panel

# ── Claude / purple accent ────────────────────────────────────────────────────
CL_P   = "#7c6af7"
CL_DIM = "#1d1840"
CL_HOT = "#a89fff"

# ── Gemini / blue accent ──────────────────────────────────────────────────────
GM_P   = "#3b82f6"
GM_DIM = "#0d1f42"
GM_HOT = "#7db4ff"

# ── Groq / coral accent ───────────────────────────────────────────────────────
GQ_P   = "#e05c38"
GQ_DIM = "#3a1500"
GQ_HOT = "#ff8a65"

# ── Workflow / teal accent ────────────────────────────────────────────────────
WF_P   = "#00b4a0"
WF_DIM = "#003d38"
WF_HOT = "#4dd9cc"

# ── Neutral text ─────────────────────────────────────────────────────────────
TEXT      = "#dcd8f0"
TEXT_DIM  = "#56526b"
TEXT_USER = "#b8b0e8"
TEXT_BOT  = "#98d4a0"
TEXT_ERR  = "#ff7675"
TEXT_WARN = "#fdcb6e"

# ── Structure ─────────────────────────────────────────────────────────────────
BORDER   = "#1c1a27"
SCROLL_C = "#232030"

# ── Fonts ─────────────────────────────────────────────────────────────────────
F_MONO  = ("Consolas",          11)
F_SMALL = ("Segoe UI",           8)
F_TITLE = ("Segoe UI Semibold", 11)
F_TINY  = ("Segoe UI",           7)
F_BADGE = ("Segoe UI",           7)
F_INPUT = ("Consolas",          12)
F_PROMPT= ("Consolas",          18)

# ── Window defaults ───────────────────────────────────────────────────────────
WIN_W       = 510
WIN_H       = 900
WIN_MIN_W   = 380
WIN_MIN_H   = 520
WIN_ALPHA   = 0.97
WIN_MARGIN  = 24   # px from right edge of screen
