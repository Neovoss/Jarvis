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


class RaisingJarvis:
    def __init__(self):
        self.persona = "jarvis"

    def handle_input(self, text):
        raise RuntimeError("boom")


class RaisingStartRecorder:
    def start(self):
        raise RuntimeError("no microphone")


class RaisingStopRecorder:
    def start(self):
        pass

    def stop(self):
        raise RuntimeError("never started")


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


def test_send_text_returns_turkish_error_on_exception_instead_of_raising():
    jarvis = RaisingJarvis()
    api = Api(jarvis, recorder=FakeRecorder())

    result = api.send_text("chrome'u aç")

    assert result["persona"] == "jarvis"
    assert result["reply"] == "Bir hata oluştu: boom"


def test_start_recording_returns_ok_true_on_success():
    jarvis = FakeJarvis()
    recorder = FakeRecorder()
    api = Api(jarvis, recorder=recorder)

    result = api.start_recording()

    assert recorder.started is True
    assert result == {"ok": True}


def test_start_recording_returns_ok_false_on_exception_instead_of_raising():
    jarvis = FakeJarvis()
    api = Api(jarvis, recorder=RaisingStartRecorder())

    result = api.start_recording()

    assert result["ok"] is False
    assert "no microphone" in result["error"]


def test_stop_recording_returns_turkish_fallback_when_recorder_stop_fails():
    jarvis = FakeJarvis()
    api = Api(jarvis, recorder=RaisingStopRecorder())

    result = api.stop_recording()

    assert result == {
        "persona": "jarvis",
        "reply": "Mikrofon kullanılamıyor, yazarak devam edebilirsin.",
        "transcript": "",
        "ok": False,
    }
    assert jarvis.received == []


def test_stop_recording_returns_turkish_error_when_transcribe_or_handle_input_fails():
    jarvis = RaisingJarvis()
    recorder = FakeRecorder()

    def fake_transcribe(path):
        return "chrome'u aç"

    api = Api(jarvis, recorder=recorder, transcribe_fn=fake_transcribe)

    result = api.stop_recording()

    assert recorder.stopped is True
    assert result["persona"] == "jarvis"
    assert result["reply"] == "Bir hata oluştu: boom"
    assert result["transcript"] == ""


def test_failed_brain_reply_is_flagged_not_ok():
    jarvis = FakeJarvis()
    jarvis.last_input_failed = True
    api = Api(jarvis, recorder=FakeRecorder(), transcribe_fn=lambda path: "selam")

    assert api.send_text("selam")["ok"] is False
    assert api.stop_recording()["ok"] is False


def test_get_voice_state_reports_thread_and_playback():
    jarvis = FakeJarvis()
    jarvis.is_voice_active = lambda: True
    api = Api(jarvis, recorder=FakeRecorder(), is_playing_fn=lambda: False)

    assert api.get_voice_state() == {"active": True, "playing": False}
