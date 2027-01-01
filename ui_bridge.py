import contextlib
import os
import threading
import time

import config
from audio import tts
from audio.endpoint import wait_for_utterance as default_wait
from audio.endpoint import watch_for_interruption as default_watch
from audio.recorder import Recorder
from audio.stt import transcribe as default_transcribe
from brain import MISSING_KEY_REPLY
from live import feed
from phrases import calls_jarvis, is_echo, is_farewell, is_hush, is_noise, is_only_name
from tools import health
from tools.watch import watcher

ALERT_ECHO_SECONDS = 20  # uyarının hoparlörden geri duyulabileceği süre
FAREWELL_REPLY = "Görüşürüz."
WAKE_REPLY = "Efendim?"
ECHO_SECONDS = 0.3  # hoparlörde kalan son ses mikrofona girmesin


class Api:
    def __init__(self, jarvis, recorder=None, transcribe_fn=None, is_playing_fn=None,
                 wait_fn=None, watch_fn=None, player=None):
        self.jarvis = jarvis
        self.recorder = recorder or Recorder()
        self.transcribe_fn = transcribe_fn or default_transcribe
        self._is_playing = is_playing_fn or tts.is_playing
        self._wait = wait_fn or default_wait
        self._watch = watch_fn or default_watch
        self._player = player or tts
        self._can_interrupt = True
        self._interruption = ""
        self._standby = False  # yalnızca adı söylenince cevap verir
        self._cancelled = threading.Event()

    def _reply(self, reply: str, **extra) -> dict:
        result = {"persona": self.jarvis.persona, "reply": reply, **extra}
        if getattr(self.jarvis, "last_input_failed", False):
            result["ok"] = False
        if getattr(getattr(self.jarvis, "brain", None), "key_rejected", False):
            result["need_key"] = True
        return result

    def save_api_key(self, key: str) -> str:
        """Sorunu, kaydedildiyse "" döner."""
        problem = self.jarvis.brain.use_api_key(key)
        if not problem:
            watcher.client = self.jarvis.brain.client
        return problem

    def send_text(self, text: str) -> dict:
        try:
            reply = self.jarvis.handle_input(text)
            return self._reply(reply)
        except Exception as exc:
            return {"persona": self.jarvis.persona, "reply": f"Bir hata oluştu: {exc}", "ok": False}

    def start_recording(self) -> dict:
        self._cancelled.clear()
        try:
            self.recorder.start()
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def wait_for_utterance(self) -> str:
        """Cümle bitene kadar bekler: "speech", "timeout" veya "cancelled"."""
        return self._wait(self.recorder, self._cancelled)

    def cancel_recording(self) -> None:
        self._cancelled.set()
        self.recorder.cancel()
        release = getattr(self.recorder, "release", None)
        if release:
            release()

    def start_conversation(self) -> None:
        self._can_interrupt = True
        self._standby = False

    def enter_standby(self) -> None:
        self._standby = True

    def get_auto_listen(self) -> bool:
        return config.AUTO_LISTEN and not self.jarvis.brain.missing_key

    def listen_while_speaking(self) -> str:
        """Jarvis'in sözü bitene ya da kesilene kadar bekler.

        "spoken": bitti. "hushed": kullanıcı susturdu. "interrupted": kullanıcı
        bir şey söyledi, answer_interruption() ile cevaplanır. "cancelled".
        """
        self._cancelled.clear()  # yazılı mesaj dinlemeyi iptal etmiş olabilir
        while self._can_interrupt:
            try:
                self.recorder.start()
            except Exception:
                break
            status = self._watch(self.recorder, self._cancelled, self.jarvis.is_voice_active)
            if status == "speech":
                self._player.pause()
                status = self._wait(self.recorder, self._cancelled, already_speaking=True)
            if status != "speech":
                self.recorder.cancel()
                if status == "cancelled":
                    self._player.stop()
                if status == "spoken":
                    time.sleep(ECHO_SECONDS)
                return status

            try:
                heard = self._transcribe(self.recorder.stop())
            except Exception:
                heard = ""
            if self._cancelled.is_set():
                self._player.stop()
                return "cancelled"
            if is_hush(heard):
                self._player.stop()
                return "hushed"
            echo = is_echo(heard, self.jarvis.last_spoken)
            if not echo and not is_noise(heard):
                self._player.stop()
                self._interruption = heard
                return "interrupted"
            if echo and len(heard.split()) >= 3:
                # Hoparlör mikrofona giriyor: her cümlede takılmasın.
                self._can_interrupt = False
            self._player.resume()

        self.jarvis.wait_until_spoken()
        time.sleep(ECHO_SECONDS)
        return "spoken"

    def answer_interruption(self) -> dict:
        try:
            return self._answer(self._interruption)
        except Exception as exc:
            return {"persona": self.jarvis.persona, "reply": f"Bir hata oluştu: {exc}", "ok": False}

    def _transcribe(self, audio_path: str) -> str:
        try:
            return self.transcribe_fn(audio_path)
        finally:
            with contextlib.suppress(OSError):
                os.remove(audio_path)

    def _answer(self, transcript: str) -> dict:
        """Diyalogdaki bir sözü cevaplar: gürültüyü atlar, vedayı tanır."""
        ignored = (self._standby and not calls_jarvis(transcript)) or self._is_alert_echo(transcript)
        if is_hush(transcript) and not self._standby:
            self._player.stop()  # o sırada bir uyarı okunuyor olabilir
        if ignored or is_noise(transcript) or is_hush(transcript):
            return {"persona": self.jarvis.persona, "reply": "", "transcript": "", "skipped": True}
        self._standby = False
        if is_only_name(transcript):
            self.jarvis.say(WAKE_REPLY)
            return {"persona": self.jarvis.persona, "reply": WAKE_REPLY, "transcript": transcript}
        if is_farewell(transcript):
            self._standby = True
            self.jarvis.say(FAREWELL_REPLY)
            return {"persona": self.jarvis.persona, "reply": FAREWELL_REPLY,
                    "transcript": transcript, "end": True}
        reply = self.jarvis.handle_input(transcript, voice=True)
        return self._reply(reply, transcript=transcript)

    def _is_alert_echo(self, transcript: str) -> bool:
        alert = getattr(self.jarvis, "last_alert", "")
        return bool(alert) and time.monotonic() - self.jarvis.last_alert_at < ALERT_ECHO_SECONDS \
            and is_echo(transcript, alert)

    def get_live(self, event_id: int = 0, image_id: int = 0) -> dict:
        """Canlı panelin son yoklamadan beri değişen içeriği."""
        return {
            **feed.since(event_id, image_id),
            "health": health.latest(),
            "watches": watcher.active(),
            "microphone": getattr(self.recorder, "microphone", ""),
        }

    def stop_watch(self) -> str:
        return watcher.stop()

    def stop_speaking(self) -> None:
        """Konuşmayı ve ekranda süren işi durdurur."""
        self.jarvis.brain.stop()
        self._player.stop()

    def stop_recording(self, conversation: bool = False) -> dict:
        """conversation: gürültüyü atlar, vedayı tanır, riskli işlemde onay ister."""
        try:
            audio_path = self.recorder.stop()
        except Exception:
            return {
                "persona": self.jarvis.persona,
                "reply": "Mikrofon kullanılamıyor, yazarak devam edebilirsin.",
                "transcript": "",
                "ok": False,
            }

        try:
            transcript = self._transcribe(audio_path)
            if conversation:
                return self._answer(transcript)
            reply = self.jarvis.handle_input(transcript)
            return self._reply(reply, transcript=transcript)
        except Exception as exc:
            return {
                "persona": self.jarvis.persona,
                "reply": f"Bir hata oluştu: {exc}",
                "transcript": "",
                "ok": False,
            }

    def get_persona(self) -> str:
        return self.jarvis.persona

    def get_mic_level(self) -> float:
        return self.recorder.level

    def get_voice_state(self) -> dict:
        return {"active": self.jarvis.is_voice_active(), "playing": self._is_playing()}

    def get_startup_notice(self) -> str:
        return MISSING_KEY_REPLY if self.jarvis.brain.missing_key else ""

