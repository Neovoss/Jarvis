from types import SimpleNamespace as NS

import pytest

from phrases import calls_jarvis, is_noise, is_only_name
from ui_bridge import WAKE_REPLY, Api


@pytest.mark.parametrize("text,expected", [
    ("Jarvis, sesi kıs", True), ("Cerviz müziği aç", True), ("Jarvis'e sor", True),
    ("servis geldi mi", False), ("heal at bana", False),
])
def test_name(text, expected):
    assert calls_jarvis(text) is expected


def test_only_name_and_hotword_noise():
    assert is_only_name("Hey Jarvis!") and not is_only_name("Jarvis sesi kıs")
    assert is_noise("Jarvis Ultron") and not is_noise("Jarvis")


def _api():
    asked, said, heard = [], [], []
    jarvis = NS(persona="jarvis", say=said.append, brain=NS(missing_key=False),
                handle_input=lambda t, voice=False: asked.append(t) or "cevap")
    api = Api(jarvis, recorder=NS(stop=lambda: "yok.wav"), transcribe_fn=lambda p: heard.pop())
    return api, asked, said, lambda text: heard.append(text) or api.stop_recording(True)


def test_standby_ignores_talk_until_name():
    api, asked, said, hear = _api()
    api.start_conversation()
    api.enter_standby()
    assert hear("dosyayı sil")["skipped"] and asked == []
    assert hear("Jarvis")["reply"] == WAKE_REPLY
    assert said == [WAKE_REPLY] and asked == []
    hear("saat kaç")
    assert asked == ["saat kaç"]


def test_farewell_returns_to_standby():
    api, asked, said, hear = _api()
    assert hear("görüşürüz")["end"]
    assert hear("saat kaç")["skipped"]
    hear("Jarvis saat kaç")
    assert asked == ["Jarvis saat kaç"]


def test_auto_listen_needs_key(monkeypatch):
    api, *_ = _api()
    monkeypatch.setattr("ui_bridge.config.AUTO_LISTEN", True)
    assert api.get_auto_listen() is True
    api.jarvis.brain.missing_key = True
    assert api.get_auto_listen() is False
