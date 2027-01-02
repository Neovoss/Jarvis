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

    def transcribe(self, audio, language, **options):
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


class FakeWhisperModel:
    created = []

    def __init__(self, size, device, compute_type):
        self.device = device
        self.created.append((size, device))

    def transcribe(self, audio, **options):
        if self.device == "cuda" and len(audio) != 16000:
            raise RuntimeError("CUDA out of memory")
        return [FakeSegment(self.device)], None


def _fresh(monkeypatch, size="auto", gpus=1, libraries=True):
    import ctranslate2

    monkeypatch.setattr(FakeWhisperModel, "created", [])
    monkeypatch.setattr(stt, "WhisperModel", FakeWhisperModel)
    monkeypatch.setattr(stt, "_model", None)
    monkeypatch.setattr(stt, "_on_gpu", False)
    monkeypatch.setattr(stt.config, "STT_MODEL_SIZE", size)
    monkeypatch.setattr(stt, "_enable_gpu_libraries", lambda: libraries)
    monkeypatch.setattr(ctranslate2, "get_cuda_device_count", lambda: gpus)
    return FakeWhisperModel.created


def test_large_model_runs_on_gpu_and_is_cached(monkeypatch):
    created = _fresh(monkeypatch)
    assert stt.get_model() is stt.get_model()
    assert created == [("large-v3-turbo", "cuda")]


def test_small_model_on_cpu_without_gpu_or_libraries(monkeypatch):
    for missing in ({"gpus": 0}, {"libraries": False}, {"size": "small"}):
        created = _fresh(monkeypatch, **missing)
        stt.get_model()
        assert [device for _size, device in created] == ["cpu"]


def test_falls_back_to_cpu_when_gpu_fails_while_running(monkeypatch):
    created = _fresh(monkeypatch)
    monkeypatch.setattr(stt, "_load_wav", lambda path: [0.0] * 5)
    assert stt.transcribe("x.wav") == "cpu"
    assert stt.transcribe("x.wav") == "cpu"
    assert [device for _size, device in created] == ["cuda", "cpu"]
