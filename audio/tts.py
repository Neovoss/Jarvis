import asyncio
import io

import edge_tts
import pygame

from persona import PERSONAS
from phrases import is_english

_paused = False
_stop_count = 0  # stop() çağrıldıkça artar; hazırlanan ses de iptal olur


async def _speak_async(text: str, voice: str, rate: str, pitch: str) -> None:
    started_at = _stop_count
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buffer.write(chunk["data"])
    buffer.seek(0)
    if started_at != _stop_count:
        return

    if not pygame.mixer.get_init():
        pygame.mixer.init()
    pygame.mixer.music.load(buffer, "mp3")
    pygame.mixer.music.play()
    if _paused:  # ses hazırlanırken kullanıcı araya girdi
        pygame.mixer.music.pause()
    # Duraklatılınca get_busy() False döner; ses bitmiş sayılmasın.
    while _paused or pygame.mixer.music.get_busy():
        await asyncio.sleep(0.1)


def stop() -> None:
    global _stop_count, _paused
    _stop_count += 1
    _paused = False
    if pygame.mixer.get_init():
        pygame.mixer.music.stop()


def pause() -> None:
    global _paused
    _paused = True
    if is_playing():
        pygame.mixer.music.pause()


def resume() -> None:
    global _paused
    if _paused and pygame.mixer.get_init():
        pygame.mixer.music.unpause()
    _paused = False


def is_playing() -> bool:
    return bool(pygame.mixer.get_init()) and pygame.mixer.music.get_busy()


def speak(text: str, persona_name: str) -> None:
    persona = PERSONAS[persona_name]
    voice = persona["voice_en"] if is_english(text) else persona["voice"]
    asyncio.run(_speak_async(text, voice, persona["rate"], persona["pitch"]))
