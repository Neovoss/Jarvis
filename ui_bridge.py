from audio.recorder import Recorder
from audio.stt import transcribe as default_transcribe


class Api:
    def __init__(self, jarvis, recorder=None, transcribe_fn=None):
        self.jarvis = jarvis
        self.recorder = recorder or Recorder()
        self.transcribe_fn = transcribe_fn or default_transcribe

    def send_text(self, text: str) -> dict:
        reply = self.jarvis.handle_input(text)
        return {"persona": self.jarvis.persona, "reply": reply}

    def start_recording(self) -> None:
        self.recorder.start()

    def stop_recording(self) -> dict:
        audio_path = self.recorder.stop()
        transcript = self.transcribe_fn(audio_path)
        reply = self.jarvis.handle_input(transcript)
        return {"persona": self.jarvis.persona, "reply": reply, "transcript": transcript}

    def get_persona(self) -> str:
        return self.jarvis.persona
