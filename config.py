import os

from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
HOTKEY = os.environ.get("JARVIS_HOTKEY", "ctrl+alt+j")
DEFAULT_PERSONA = os.environ.get("JARVIS_DEFAULT_PERSONA", "jarvis")
STT_MODEL_SIZE = os.environ.get("JARVIS_STT_MODEL", "small")
MODEL = os.environ.get("JARVIS_MODEL", "claude-sonnet-5")

_VALID_PERSONAS = ("jarvis", "ultron")
if DEFAULT_PERSONA not in _VALID_PERSONAS:
    DEFAULT_PERSONA = "jarvis"
