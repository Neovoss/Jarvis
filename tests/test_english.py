import pytest

from audio import tts
from persona import detect_persona_switch
from phrases import SPEECH_HINT, is_confirmation, is_english, is_farewell, is_hush, is_noise, is_only_name


def test_english_voice_commands():
    assert is_confirmation("Yes, do it.") and not is_confirmation("Yes but wait")
    assert not is_confirmation("do it")
    assert is_hush("Stop.") and not is_hush("Stop the music")
    assert is_farewell("Okay, goodbye Jarvis.") and not is_farewell("Say goodbye to my old laptop")
    assert is_only_name("Hello Jarvis")
    assert detect_persona_switch("Switch to Ultron") == "ultron"


def test_hint_echoed_in_silence_is_noise():
    assert is_noise(SPEECH_HINT) and is_noise("Jarvis, Ultron, Chrome")
    assert not is_noise("Chrome") and not is_noise("Chrome'u aç")


@pytest.mark.parametrize("text", [
    "Chrome is open.", "I've closed Discord for you.", "Done.", "Volume turned down.", "I opened the Masaüstü folder.",
])
def test_english_replies(text):
    assert is_english(text)


@pytest.mark.parametrize("text", [
    "", "Tamam.", "Chrome'u açtım.", "Yarınki meeting için reminder kurdum.",
    "Spotify'da The Weeknd çalıyor.", "Dosyalar silindi.",
])
def test_turkish_replies(text):
    assert not is_english(text)


def test_english_reply_uses_english_voice(monkeypatch):
    voices = []

    async def fake_speak(text, voice, rate, pitch):
        voices.append(voice)

    monkeypatch.setattr(tts, "_speak_async", fake_speak)
    tts.speak("Chrome is open.", "jarvis")
    tts.speak("Chrome açık.", "jarvis")
    assert voices == ["en-GB-RyanNeural", "tr-TR-AhmetNeural"]
