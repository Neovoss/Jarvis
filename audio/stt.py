from faster_whisper import WhisperModel

import config

_model = None


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        _model = WhisperModel(config.STT_MODEL_SIZE, device="cpu", compute_type="int8")
    return _model


def transcribe(audio_path: str) -> str:
    model = get_model()
    segments, _info = model.transcribe(audio_path, language="tr")
    return " ".join(segment.text.strip() for segment in segments).strip()
