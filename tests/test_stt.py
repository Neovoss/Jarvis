import wave
from types import SimpleNamespace

import numpy as np

from audio import stt


class FakeSegment:
    def __init__(self, text):
        self.text = text


class FakeModel:
    def __init__(self, segments):
        self._segments = segments
        self.calls = []

    def transcribe(self, audio, language, hotwords):
        self.calls.append((audio, language))
        return self._segments, SimpleNamespace(language=language)


def test_transcribe_joins_segment_text(monkeypatch, tmp_path):
    path = str(tmp_path / "kayit.wav")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(np.array([0, 16384], dtype="int16").tobytes())
    fake_model = FakeModel([FakeSegment("  Chrome'u  "), FakeSegment(" aç ")])
    monkeypatch.setattr(stt, "get_model", lambda: fake_model)

    result = stt.transcribe(path)

    assert result == "Chrome'u aç"
    (audio, language), = fake_model.calls
    assert audio.tolist() == [0.0, 0.5]
    assert language == "tr"


def test_get_model_is_cached(monkeypatch):
    created = []

    class FakeWhisperModel:
        def __init__(self, size, device, compute_type):
            created.append((size, device, compute_type))

    monkeypatch.setattr(stt, "WhisperModel", FakeWhisperModel)
    monkeypatch.setattr(stt, "_model", None)

    first = stt.get_model()
    second = stt.get_model()

    assert first is second
    assert len(created) == 1
