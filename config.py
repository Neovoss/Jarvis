import os

from dotenv import load_dotenv, set_key

from paths import ENV_PATH

load_dotenv(ENV_PATH)

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()
if ANTHROPIC_API_KEY == "sk-ant-...":  # .env.example'daki örnek değer
    ANTHROPIC_API_KEY = ""


def save_api_key(key: str) -> None:
    global ANTHROPIC_API_KEY
    set_key(ENV_PATH, "ANTHROPIC_API_KEY", key, quote_mode="never", encoding="utf-8")
    ANTHROPIC_API_KEY = key


HOTKEY = os.environ.get("JARVIS_HOTKEY", "ctrl+alt+j")
AUTO_LISTEN = os.environ.get("JARVIS_AUTO_LISTEN", "1").strip() != "0"
WATCH_MODEL = os.environ.get("JARVIS_WATCH_MODEL", "claude-haiku-5-5")
HEALTH_ALERTS = os.environ.get("JARVIS_HEALTH_ALERTS", "1").strip() != "0"
# Yalnızca Ultron riskli işlemlerde "Emin misin?" diye sormaz; isteyen kendi .env dosyasında açar.
ULTRON_UNLIMITED = os.environ.get("JARVIS_ULTRON_UNLIMITED", "0").strip() == "1"
CAMERA = int(os.environ.get("JARVIS_CAMERA", "0"))  # birden çok kamera varsa sırası
STOP_HOTKEY = os.environ.get("JARVIS_STOP_HOTKEY", "ctrl+alt+s")
DEFAULT_PERSONA = os.environ.get("JARVIS_DEFAULT_PERSONA", "jarvis")
STT_MODEL_SIZE = os.environ.get("JARVIS_STT_MODEL", "auto")  # auto: NVIDIA kartı varsa büyük model
MODEL = os.environ.get("JARVIS_MODEL", "claude-sonnet-5")

_VALID_PERSONAS = ("jarvis", "ultron")
if DEFAULT_PERSONA not in _VALID_PERSONAS:
    DEFAULT_PERSONA = "jarvis"
