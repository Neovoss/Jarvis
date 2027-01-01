import asyncio
import io

import edge_tts
import pygame

from persona import PERSONAS


async def _speak_async(text: str, voice: str, rate: str, pitch: str) -> None:
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buffer.write(chunk["data"])
    buffer.seek(0)

    if not pygame.mixer.get_init():
        pygame.mixer.init()
    pygame.mixer.music.load(buffer, "mp3")
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        await asyncio.sleep(0.1)


def speak(text: str, persona_name: str) -> None:
    persona = PERSONAS[persona_name]
    asyncio.run(_speak_async(text, persona["voice"], persona["rate"], persona["pitch"]))
