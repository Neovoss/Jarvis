from types import SimpleNamespace

from brain import Brain


def _text_block(text):
    return SimpleNamespace(type="text", text=text)


def _tool_use_block(name, tool_input, block_id="tool_1"):
    return SimpleNamespace(type="tool_use", name=name, input=tool_input, id=block_id)


class FakeMessages:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self._responses.pop(0)


class FakeClient:
    def __init__(self, responses):
        self.messages = FakeMessages(responses)


def test_ask_returns_text_when_no_tool_use():
    response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Merhaba!")])
    client = FakeClient([response])
    brain = Brain(persona_name="jarvis", client=client)

    result = brain.ask("selam")

    assert result == "Merhaba!"
    assert client.messages.calls[0]["system"] == brain._system_prompt()


def test_ask_executes_tool_then_returns_final_text(monkeypatch):
    tool_response = SimpleNamespace(
        stop_reason="tool_use",
        content=[_tool_use_block("open_app", {"app_name": "chrome"})],
    )
    final_response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Chrome açıldı.")])
    client = FakeClient([tool_response, final_response])
    brain = Brain(persona_name="jarvis", client=client)

    executed = []
    monkeypatch.setattr("brain.execute_tool", lambda name, args: executed.append((name, args)) or "tamam")

    result = brain.ask("chrome'u aç")

    assert executed == [("open_app", {"app_name": "chrome"})]
    assert result == "Chrome açıldı."
    assert len(client.messages.calls) == 2


def test_set_persona_changes_system_prompt():
    response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Tamam.")])
    client = FakeClient([response])
    brain = Brain(persona_name="jarvis", client=client)

    brain.set_persona("ultron")

    assert brain.persona_name == "ultron"
    assert "ULTRON" in brain._system_prompt()
