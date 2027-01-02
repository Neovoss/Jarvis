from types import SimpleNamespace

from brain import EMPTY_REPLY_FALLBACK, MAX_ITERATIONS, NO_CREDIT_REPLY, Brain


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


def test_ask_uses_16000_max_tokens():
    response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Tamam.")])
    client = FakeClient([response])
    brain = Brain(persona_name="jarvis", client=client)

    brain.ask("selam")

    assert client.messages.calls[0]["max_tokens"] == 16000


class FakeMessagesRaising:
    def __init__(self, exc):
        self._exc = exc
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        raise self._exc


class FakeClientRaising:
    def __init__(self, exc):
        self.messages = FakeMessagesRaising(exc)


def test_ask_returns_turkish_error_and_reverts_history_on_api_exception():
    client = FakeClientRaising(RuntimeError("boom"))
    brain = Brain(persona_name="jarvis", client=client)

    result = brain.ask("selam")

    assert result == "Bağlantı sırasında bir hata oluştu: boom"
    # The dangling user turn must be removed so history stays consistent.
    assert brain.history == []


def test_ask_after_api_exception_leaves_clean_history_for_next_call():
    client = FakeClientRaising(RuntimeError("boom"))
    brain = Brain(persona_name="jarvis", client=client)

    brain.ask("selam")

    # Swap in a working client and verify the next ask() starts from a
    # clean slate (no leftover dangling user turn from the failed call).
    response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Merhaba!")])
    brain.client = FakeClient([response])

    result = brain.ask("tekrar selam")

    assert result == "Merhaba!"
    assert len(brain.history) == 2
    assert brain.history[0] == {"role": "user", "content": "tekrar selam"}


def test_ask_continues_on_pause_turn_instead_of_returning_early():
    pause_response = SimpleNamespace(stop_reason="pause_turn", content=[_text_block("ara sonuç")])
    final_response = SimpleNamespace(stop_reason="end_turn", content=[_text_block("Tam cevap.")])
    client = FakeClient([pause_response, final_response])
    brain = Brain(persona_name="jarvis", client=client)

    result = brain.ask("uzun bir soru")

    assert result == "Tam cevap."
    assert len(client.messages.calls) == 2


def test_ask_returns_fallback_on_empty_text_response():
    response = SimpleNamespace(stop_reason="end_turn", content=[])
    client = FakeClient([response])
    brain = Brain(persona_name="jarvis", client=client)

    result = brain.ask("selam")

    assert result == EMPTY_REPLY_FALLBACK


def test_ask_stops_after_max_iterations_of_pause_turn():
    responses = [
        SimpleNamespace(stop_reason="pause_turn", content=[_text_block("ara")]) for _ in range(MAX_ITERATIONS)
    ]
    client = FakeClient(responses)
    brain = Brain(persona_name="jarvis", client=client)

    result = brain.ask("çok uzun bir soru")

    assert result == EMPTY_REPLY_FALLBACK
    assert len(client.messages.calls) == MAX_ITERATIONS


def test_missing_api_key_gives_guidance_instead_of_crashing(monkeypatch):
    monkeypatch.setattr("brain.config.ANTHROPIC_API_KEY", "")
    brain = Brain()

    assert "anahtarı" in brain.ask("merhaba")
    assert brain.last_ask_failed is True
    assert brain.history == []


def test_empty_credit_gives_clear_message():
    def create(**kwargs):
        raise RuntimeError("400 Your credit balance is too low to access the Anthropic API.")

    brain = Brain(client=SimpleNamespace(messages=SimpleNamespace(create=create)))
    assert brain.ask("selam") == NO_CREDIT_REPLY
    assert brain.last_ask_failed and brain.history == []
