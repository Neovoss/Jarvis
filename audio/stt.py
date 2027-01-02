"""Ses tanıma: NVIDIA kartı varsa büyük model ekran kartında, yoksa küçük model işlemcide."""
import glob
import os
import sys
import threading
import wave

import numpy as np
from faster_whisper import WhisperModel

import config
from paths import APP_DIR
from phrases import SPEECH_HINT

GPU_MODEL = "large-v3-turbo"
CPU_MODEL = "small"

_model = None
_on_gpu = False
_lock = threading.Lock()


def _enable_gpu_libraries() -> bool:
    """pip ile kurulan CUDA kitaplıklarını bulunur yapar; kurulu değilse False döner."""
    folders = [d for root in sys.path for d in glob.glob(os.path.join(root, "nvidia", "*", "bin"))]
    for folder in folders:
        os.add_dll_directory(folder)
        if folder not in os.environ["PATH"]:
            os.environ["PATH"] = folder + os.pathsep + os.environ["PATH"]
    return bool(folders)


def _load_cpu(size: str) -> WhisperModel:
    # Kurulumla gelen model varsa indirmeye gerek kalmaz.
    bundled = os.path.join(APP_DIR, "models", size)
    return WhisperModel(bundled if os.path.isdir(bundled) else size, device="cpu", compute_type="int8")


def _load_gpu() -> WhisperModel | None:
    """Ekran kartı kullanılamıyorsa None döner."""
    try:
        import ctranslate2

        if not ctranslate2.get_cuda_device_count() or not _enable_gpu_libraries():
            return None
        model = WhisperModel(GPU_MODEL, device="cuda", compute_type="int8_float16")
        # Eksik kitaplık ya da dolu bellek ancak ilk kullanımda ortaya çıkar.
        segments, _info = model.transcribe(np.zeros(16000, dtype="float32"), language="tr")
        list(segments)
        return model
    except Exception as exc:  # noqa: BLE001 - işlemciyle devam edilebilir
        print(f"Ses tanıma ekran kartında açılamadı, işlemci kullanılacak: {exc}", file=sys.stderr)
        return None


def get_model() -> WhisperModel:
    global _model, _on_gpu
    with _lock:  # açılıştaki ön yükleme ile ilk cümle çakışmasın
        if _model is None:
            if config.STT_MODEL_SIZE == "auto":
                _model = _load_gpu()
                _on_gpu = _model is not None
                _model = _model or _load_cpu(CPU_MODEL)
            else:
                _model = _load_cpu(config.STT_MODEL_SIZE)
        return _model


def _fall_back_to_cpu() -> WhisperModel:
    global _model, _on_gpu
    with _lock:
        _model, _on_gpu = _load_cpu(CPU_MODEL), False
        return _model


def _load_wav(audio_path: str):
    """Recorder'ın 16 kHz mono int16 kaydını okur.

    Dosya yolu doğrudan verilirse faster-whisper onu PyAV ile açar; PyAV 19
    ile uyumsuz olduğu için hata verir.
    """
    with wave.open(audio_path, "rb") as wf:
        samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype="int16")
    return samples.astype("float32") / 32768


def _run(model, samples) -> str:
    # Dil bilerek sabit: büyük model bu ayarla İngilizceyi de doğru yazıyor,
    # otomatik algılama ise "dur" gibi kısa Türkçe sözleri İngilizce sanıyor.
    segments, _info = model.transcribe(
        samples, language="tr", hotwords=SPEECH_HINT,
        vad_filter=True,  # sessizlikte altyazı cümlesi uydurmasın
        temperature=0, condition_on_previous_text=False,
    )
    return " ".join(segment.text.strip() for segment in segments).strip()


def transcribe(audio_path: str) -> str:
    samples = _load_wav(audio_path)
    model = get_model()
    try:
        return _run(model, samples)
    except RuntimeError as exc:
        if not _on_gpu:
            raise
        # Örneğin bir oyun ekran kartı belleğini doldurdu.
        print(f"Ekran kartında ses tanıma hata verdi, işlemciye geçildi: {exc}", file=sys.stderr)
        return _run(_fall_back_to_cpu(), samples)
