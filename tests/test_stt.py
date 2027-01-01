from types import SimpleNamespace

from audio import stt


class FakeSegment:
    def __init__(self, text):
        self.text = text


class FakeModel:
    def __init__(self, segments):
        self._segments = segments
        self.calls = []

    def transcribe(self, audio_path, language):
        self.calls.append((audio_path, language))
        return self._segments, SimpleNamespace(language=language)


def test_transcribe_joins_segment_text(monkeypatch):
    fake_model = FakeModel([FakeSegment("  Chrome'u  "), FakeSegment(" aç ")])
    monkeypatch.setattr(stt, "get_model", lambda: fake_model)

    result = stt.transcribe("kayit.wav")

    assert result == "Chrome'u aç"
    assert fake_model.calls == [("kayit.wav", "tr")]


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
