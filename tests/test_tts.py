import asyncio

from audio import tts

_original_asyncio_run = asyncio.run


def test_speak_uses_persona_voice_params(monkeypatch):
    calls = []

    async def fake_speak_async(text, voice, rate, pitch):
        calls.append((text, voice, rate, pitch))

    monkeypatch.setattr(tts, "_speak_async", fake_speak_async)
    monkeypatch.setattr(tts.asyncio, "run", lambda coro: _original_asyncio_run(coro))

    tts.speak("Merhaba", "jarvis")

    assert calls == [("Merhaba", "tr-TR-AhmetNeural", "+0%", "+0Hz")]


def test_speak_uses_ultron_voice_params(monkeypatch):
    calls = []

    async def fake_speak_async(text, voice, rate, pitch):
        calls.append((text, voice, rate, pitch))

    monkeypatch.setattr(tts, "_speak_async", fake_speak_async)
    monkeypatch.setattr(tts.asyncio, "run", lambda coro: _original_asyncio_run(coro))

    tts.speak("Tamam", "ultron")

    assert calls == [("Tamam", "tr-TR-AhmetNeural", "-10%", "-15Hz")]
