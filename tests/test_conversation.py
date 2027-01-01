import threading
from types import SimpleNamespace as NS

import numpy as np
import pytest

import brain as brain_module
from audio import endpoint
from audio.recorder import Recorder, _Microphone
from brain import Brain
from jarvis_core import Jarvis
from phrases import is_confirmation, is_farewell, is_noise
from tools.risk import describe_risk
from ui_bridge import Api


@pytest.mark.parametrize("text,expected", [
    ("Evet.", True), ("EVET, eminim!", True), ("Evet sil", True),
    ("evet ama dur", False), ("hayır", False), ("tamam", False), ("", False),
])
def test_confirmation_is_strict(text, expected):
    assert is_confirmation(text) is expected


@pytest.mark.parametrize("text,expected", [
    ("Görüşürüz Jarvis!", True), ("Hoşça kal.", True), ("Görüşürüz Cervis", True),
    ("Ali'ye görüşürüz yaz", False), ("chrome'u aç", False),
])
def test_farewell(text, expected):
    assert is_farewell(text) is expected


def test_noise():
    assert is_noise(" ... ") and is_noise("Altyazı M.K.")
    assert not is_noise("Sesi aç")


def test_risk():
    assert "silinecek" in describe_risk("delete_file", {"path": "C:\\a\\b.txt"})
    assert describe_risk("shutdown_system", {})
    assert describe_risk("set_wifi", {"enabled": False})
    assert describe_risk("set_wifi", {"enabled": True}) is None
    assert describe_risk("open_app", {"app_name": "chrome"}) is None
    assert describe_risk("open_app", {"app_name": "start spotify:"}) is None
    for command in ["shutdown /s", "del a.txt", "chrome & del a", "taskkill /f"]:
        assert describe_risk("open_app", {"app_name": command}), command


# ---- onay ----

def _brain(monkeypatch, *responses):
    queue = list(responses)
    ran = []
    monkeypatch.setattr(brain_module, "execute_tool", lambda n, a: ran.append(n) or "tamam")
    client = NS(messages=NS(create=lambda **kw: queue.pop(0)))
    return Brain(client=client), ran


def _delete():
    block = NS(type="tool_use", name="delete_file", input={"path": "C:\\a\\b.txt"}, id="t")
    return NS(stop_reason="tool_use", content=[block])


def _text(text):
    return NS(stop_reason="end_turn", content=[NS(type="text", text=text)])


def test_risky_tool_waits_for_yes(monkeypatch):
    brain, ran = _brain(monkeypatch, _delete(), _text("Sildim."))
    brain.voice_mode = True
    assert "Emin misin?" in brain.ask("b'yi sil")
    assert ran == []
    assert brain.ask("Evet.") == "Sildim."
    assert ran == ["delete_file"]
    assert [m["role"] for m in brain.history] == ["user", "assistant"] * 3


def test_other_answer_drops_the_action(monkeypatch):
    brain, ran = _brain(monkeypatch, _delete(), _text("Vazgeçtim."), _text("Efendim?"))
    brain.voice_mode = True
    brain.ask("b'yi sil")
    brain.ask("hayır")
    brain.ask("evet")
    assert ran == []


def test_late_yes_does_not_run(monkeypatch):
    brain, ran = _brain(monkeypatch, _delete(), _text("Ne için?"))
    brain.voice_mode = True
    brain.ask("b'yi sil")
    brain._pending_since -= brain_module.CONFIRM_TTL_SECONDS + 1
    brain.ask("evet")
    assert ran == []


def test_typed_commands_stay_immediate(monkeypatch):
    brain, ran = _brain(monkeypatch, _delete(), _text("Sildim."))
    brain.ask("b'yi sil")
    assert ran == ["delete_file"]


# ---- cümle sonu ----

class FakeRecorder:
    trimmed = 0

    def tail(self, seconds):
        return np.zeros(32000, dtype="int16")

    def trim(self, seconds):
        self.trimmed += 1


def _wait(monkeypatch, spans, **kwargs):
    monkeypatch.setattr(endpoint, "POLL_SECONDS", 0)
    ticks = iter(range(1000))
    results = iter(spans)
    return endpoint.wait_for_utterance(
        FakeRecorder(), threading.Event(), lambda s: next(results),
        clock=lambda: next(ticks) * 0.2, **kwargs)


def test_utterance_ends_after_silence(monkeypatch):
    assert _wait(monkeypatch, [[], [(1.5, 2.0)], [(1.0, 1.6)], [(0.2, 0.6)]]) == "speech"


def test_click_is_not_speech_and_idle_times_out(monkeypatch):
    assert _wait(monkeypatch, [[(1.0, 1.1)]] * 50, idle_timeout=2) == "timeout"


def test_cancel():
    event = threading.Event()
    event.set()
    assert endpoint.wait_for_utterance(FakeRecorder(), event) == "cancelled"


def test_recorder_tail_trim_and_cancel():
    recorder = Recorder(sample_rate=10)
    mic = recorder._active = _Microphone("Kulaklık")
    recorder._mics = [mic]
    mic.frames = [np.full((5, 1), i, dtype="int16") for i in range(4)]
    assert recorder.tail(1).tolist() == [2] * 5 + [3] * 5
    recorder.trim(1)
    assert len(mic.frames) == 2
    recorder.cancel()
    assert recorder.tail(1).size == 0
    with pytest.raises(RuntimeError):
        recorder.stop()


# ---- köprü ----

def _api(tmp_path, transcript):
    wav = tmp_path / "k.wav"
    wav.write_bytes(b"x")
    brain = NS(ask=lambda t: f"cevap: {t}", voice_mode=False)
    spoken = []
    jarvis = Jarvis(brain=brain, speak_fn=lambda t, p: spoken.append(t))
    api = Api(jarvis, recorder=NS(stop=lambda: str(wav)), transcribe_fn=lambda p: transcript)
    return api, jarvis, spoken, wav


def test_conversation_turn_uses_voice_mode_and_deletes_recording(tmp_path):
    api, jarvis, spoken, wav = _api(tmp_path, "selam")
    assert api.stop_recording(True)["reply"] == "cevap: selam"
    jarvis.wait_until_spoken()
    assert jarvis.brain.voice_mode is True
    assert spoken == ["cevap: selam"]
    assert not wav.exists()
    api.send_text("yaz")
    assert jarvis.brain.voice_mode is False


def test_conversation_skips_noise_and_ends_on_farewell(tmp_path):
    api, jarvis, spoken, _ = _api(tmp_path, "Altyazı M.K.")
    assert api.stop_recording(True)["skipped"] is True
    assert spoken == []
    api, jarvis, spoken, _ = _api(tmp_path, "Görüşürüz.")
    assert api.stop_recording(True)["end"] is True
    jarvis.wait_until_spoken()
    assert spoken == ["Görüşürüz."]
