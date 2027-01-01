import threading
import time

from brain import Brain
from live import feed
from persona import confirmation_line, detect_persona_switch


class Jarvis:
    def __init__(self, brain=None, speak_fn=None, default_persona: str = "jarvis"):
        self.persona = default_persona
        self.brain = brain or Brain(persona_name=default_persona)
        self.speak_fn = speak_fn
        self.last_speak_thread = None
        self.last_spoken = ""
        self.last_input_failed = False
        self.last_alert = ""
        self.last_alert_at = 0.0
        self._speak_lock = threading.Lock()
        self._alert_lock = threading.Lock()

    def handle_input(self, text: str, voice: bool = False) -> str:
        """voice: sürekli dinleme modunda riskli işlemler önce onay ister."""
        self.brain.voice_mode = voice
        self.last_input_failed = False
        switch_target = detect_persona_switch(text)
        if switch_target:
            if switch_target != self.persona:
                self.persona = switch_target
                self.brain.set_persona(switch_target)
            reply = confirmation_line(switch_target)
        else:
            reply = self.brain.ask(text)
            self.last_input_failed = getattr(self.brain, "last_ask_failed", False)

        self.say(reply)
        return reply

    def say(self, text: str) -> None:
        self.last_spoken = text
        if self.speak_fn:
            thread = threading.Thread(target=self._speak, args=(text, self.persona), daemon=True)
            self.last_speak_thread = thread
            thread.start()

    def _speak(self, text: str, persona: str) -> None:
        with self._speak_lock:  # uyarı ile cevap üst üste binmesin
            self.speak_fn(text, persona)

    def alert(self, text: str) -> None:
        """Sorulmadan haber verir: canlı izleme ve bilgisayar uyarıları."""
        with self._alert_lock:
            self.wait_until_spoken()
            self.brain.notify(text)
            self.last_alert, self.last_alert_at = text, time.monotonic()
            feed.add(text, "alert")
            self.say(text)

    def wait_until_spoken(self) -> None:
        if self.last_speak_thread is not None:
            self.last_speak_thread.join()

    def is_voice_active(self) -> bool:
        """Yanıt seslendirilirken (hazırlık dahil) True döner."""
        return self.last_speak_thread is not None and self.last_speak_thread.is_alive()

