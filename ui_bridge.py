from audio.recorder import Recorder
from audio.stt import transcribe as default_transcribe


class Api:
    def __init__(self, jarvis, recorder=None, transcribe_fn=None):
        self.jarvis = jarvis
        self.recorder = recorder or Recorder()
        self.transcribe_fn = transcribe_fn or default_transcribe

    def send_text(self, text: str) -> dict:
        try:
            reply = self.jarvis.handle_input(text)
            return {"persona": self.jarvis.persona, "reply": reply}
        except Exception as exc:
            return {"persona": self.jarvis.persona, "reply": f"Bir hata oluştu: {exc}"}

    def start_recording(self) -> dict:
        try:
            self.recorder.start()
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def stop_recording(self) -> dict:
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
            transcript = self.transcribe_fn(audio_path)
            reply = self.jarvis.handle_input(transcript)
            return {"persona": self.jarvis.persona, "reply": reply, "transcript": transcript}
        except Exception as exc:
            return {
                "persona": self.jarvis.persona,
                "reply": f"Bir hata oluştu: {exc}",
                "transcript": "",
            }

    def get_persona(self) -> str:
        return self.jarvis.persona
