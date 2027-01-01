import importlib

import config


def test_defaults_when_env_missing(monkeypatch):
    monkeypatch.delenv("JARVIS_HOTKEY", raising=False)
    monkeypatch.delenv("JARVIS_DEFAULT_PERSONA", raising=False)
    monkeypatch.delenv("JARVIS_STT_MODEL", raising=False)
    monkeypatch.delenv("JARVIS_MODEL", raising=False)
    importlib.reload(config)
    assert config.HOTKEY == "ctrl+alt+j"
    assert config.DEFAULT_PERSONA == "jarvis"
    assert config.STT_MODEL_SIZE == "small"
    assert config.MODEL == "claude-sonnet-5"


def test_reads_env_override(monkeypatch):
    monkeypatch.setenv("JARVIS_HOTKEY", "ctrl+alt+u")
    importlib.reload(config)
    assert config.HOTKEY == "ctrl+alt+u"


def test_invalid_default_persona_falls_back_to_jarvis(monkeypatch):
    monkeypatch.setenv("JARVIS_DEFAULT_PERSONA", "skynet")
    importlib.reload(config)
    assert config.DEFAULT_PERSONA == "jarvis"
