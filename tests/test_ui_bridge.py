from ui_bridge import Api


class FakeJarvis:
    def __init__(self):
        self.persona = "jarvis"
        self.received = []

    def handle_input(self, text):
        self.received.append(text)
        return f"cevap: {text}"


class FakeRecorder:
    def __init__(self):
        self.started = False
        self.stopped = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True
        return "C:\\temp\\kayit.wav"


def test_send_text_returns_persona_and_reply():
    jarvis = FakeJarvis()
    api = Api(jarvis)

    result = api.send_text("chrome'u aç")

    assert result == {"persona": "jarvis", "reply": "cevap: chrome'u aç"}
    assert jarvis.received == ["chrome'u aç"]


def test_start_recording_calls_recorder_start():
    jarvis = FakeJarvis()
    recorder = FakeRecorder()
    api = Api(jarvis, recorder=recorder)

    api.start_recording()

    assert recorder.started is True


def test_stop_recording_transcribes_and_routes_to_jarvis():
    jarvis = FakeJarvis()
    recorder = FakeRecorder()
    transcribe_calls = []

    def fake_transcribe(path):
        transcribe_calls.append(path)
        return "chrome'u aç"

    api = Api(jarvis, recorder=recorder, transcribe_fn=fake_transcribe)

    result = api.stop_recording()

    assert recorder.stopped is True
    assert transcribe_calls == ["C:\\temp\\kayit.wav"]
    assert result == {"persona": "jarvis", "reply": "cevap: chrome'u aç", "transcript": "chrome'u aç"}


def test_get_persona_returns_current_persona():
    jarvis = FakeJarvis()
    api = Api(jarvis)

    assert api.get_persona() == "jarvis"
