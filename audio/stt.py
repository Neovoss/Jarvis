import os
import wave

import numpy as np
from faster_whisper import WhisperModel

import config
from paths import APP_DIR

_model = None


def get_model() -> WhisperModel:
    global _model
    if _model is None:
        # Kurulumla gelen model varsa indirmeye gerek kalmaz.
        bundled = os.path.join(APP_DIR, "models", config.STT_MODEL_SIZE)
        source = bundled if os.path.isdir(bundled) else config.STT_MODEL_SIZE
        _model = WhisperModel(source, device="cpu", compute_type="int8")
    return _model


def _load_wav(audio_path: str):
    """Recorder'ın 16 kHz mono int16 kaydını okur.

    Dosya yolu doğrudan verilirse faster-whisper onu PyAV ile açar; PyAV 19
    ile uyumsuz olduğu için hata verir.
    """
    with wave.open(audio_path, "rb") as wf:
        samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype="int16")
    return samples.astype("float32") / 32768


def transcribe(audio_path: str) -> str:
    model = get_model()
    segments, _info = model.transcribe(_load_wav(audio_path), language="tr", hotwords="Jarvis Ultron")
    return " ".join(segment.text.strip() for segment in segments).strip()
