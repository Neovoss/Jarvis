"""Paketlenen programda eksik parça kalmadığını sınar: Jarvis.exe --self-test rapor.txt"""
import io
import os
import traceback


def _speech_round_trip() -> str:
    """Seslendirilen cümleyi (çalmadan) yeniden yazıya döker."""
    import asyncio
    import tempfile
    import wave

    import edge_tts
    import pygame

    from audio.endpoint import find_speech
    from audio.stt import transcribe
    from persona import PERSONAS

    async def synthesize():
        stream = edge_tts.Communicate("Bugün hava çok güzel.", PERSONAS["jarvis"]["voice"]).stream()
        return b"".join([chunk["data"] async for chunk in stream if chunk["type"] == "audio"])

    os.environ["SDL_AUDIODRIVER"] = "dummy"
    pygame.mixer.init(frequency=16000, size=-16, channels=1)
    samples = pygame.sndarray.array(pygame.mixer.Sound(io.BytesIO(asyncio.run(synthesize())))).reshape(-1)
    assert find_speech(samples), "konuşma algılanmadı"
    path = os.path.join(tempfile.gettempdir(), "jarvis-selftest.wav")
    try:
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(samples.tobytes())
        heard = transcribe(path)
    finally:
        os.remove(path)
    assert "hava" in heard.lower(), f"yanlış duyuldu: {heard}"
    return heard


def _microphones() -> str:
    from audio.recorder import find_microphones
    return ", ".join(name for _index, name in find_microphones())


def _screen() -> str:
    from tools import screen
    with screen._physical_pixels():
        return str(screen._grab(screen._monitors()[0]).size)


def _camera() -> str:
    import cv2
    return cv2.__version__


def _health() -> str:
    from tools import health
    return health.report().replace("\n", " | ")


def _volume() -> str:
    from tools.system import _get_volume_interface
    return f"%{round(_get_volume_interface().GetMasterVolumeLevelScalar() * 100)}"


def _brightness() -> str:
    import screen_brightness_control
    return screen_brightness_control.__name__


def _window() -> str:
    """Arayüzü görünmeyen bir pencerede açar; mikrofonu ve ses çıkışını kullanmaz."""
    import time

    import webview

    import config
    from jarvis_core import Jarvis
    from paths import APP_DIR
    from tray import build_tray_icon
    from ui_bridge import Api

    config.AUTO_LISTEN = False
    build_tray_icon(lambda: None, lambda: None)
    window = webview.create_window(
        "Jarvis sınama", os.path.join(APP_DIR, "web", "index.html"), js_api=Api(Jarvis()), hidden=True)
    seen = []

    def inspect():
        try:
            time.sleep(8)
            seen.append(window.evaluate_js(
                "JSON.stringify([idLabel.textContent, coreLabel.textContent, lastEvent, keyForm.hidden])"))
        finally:
            window.destroy()

    webview.start(inspect)
    assert seen and "JARVIS" in str(seen[0]), f"arayüz yüklenmedi: {seen}"
    return seen[0]


def _api() -> str:
    import config
    from brain import Brain
    brain = Brain()
    if brain.missing_key:
        return "anahtar yok, denenmedi"
    brain.client.models.retrieve(config.MODEL)
    return "anahtar çalışıyor"


def run(report_path: str) -> int:
    checks = [_speech_round_trip, _microphones, _screen, _camera, _health, _volume, _brightness, _window, _api]
    failed = 0
    with open(report_path, "w", encoding="utf-8") as report:
        for check in checks:
            try:
                report.write(f"TAMAM {check.__name__[1:]}: {check()}\n")
            except Exception:  # noqa: BLE001 - diğer parçalar da sınansın
                failed += 1
                report.write(f"HATA {check.__name__[1:]}:\n{traceback.format_exc()}\n")
    return failed
