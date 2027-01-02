from types import SimpleNamespace as NS

import pytest

import brain as brain_module
from brain import UNLIMITED_PROMPT, Brain


def _brain(persona):
    use = NS(type="tool_use", name="delete_file", input={"path": "C:\\a\\b.txt"}, id="1")
    replies = [NS(stop_reason="tool_use", content=[use]),
               NS(stop_reason="end_turn", content=[NS(type="text", text="Silindi.")])]
    brain = Brain(persona, client=NS(messages=NS(create=lambda **kwargs: replies.pop(0))))
    brain.voice_mode = True
    return brain


@pytest.mark.parametrize("persona, enabled, asks", [
    ("ultron", True, False), ("ultron", False, True), ("jarvis", True, True),
])
def test_only_enabled_ultron_skips_confirmation(monkeypatch, persona, enabled, asks):
    done = []
    monkeypatch.setattr(brain_module.config, "ULTRON_UNLIMITED", enabled)
    monkeypatch.setattr(brain_module, "execute_tool", lambda name, args: done.append(name) or "tamam")
    brain = _brain(persona)

    assert ("Emin misin?" in brain.ask("b'yi sil")) is asks
    assert bool(done) is not asks
    assert (UNLIMITED_PROMPT in brain._system_prompt()) is not asks


def test_switching_back_to_jarvis_restores_confirmation(monkeypatch):
    monkeypatch.setattr(brain_module.config, "ULTRON_UNLIMITED", True)
    monkeypatch.setattr(brain_module, "execute_tool", lambda name, args: "tamam")
    brain = _brain("ultron")
    brain.set_persona("jarvis")
    assert "Emin misin?" in brain.ask("b'yi sil")
