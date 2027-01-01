import threading
import time
from types import SimpleNamespace as NS

from PIL import Image, ImageDraw

import brain as brain_module
from brain import CAMERA_BLOCKED, Brain
from jarvis_core import Jarvis
from live import LiveFeed, describe_step
from tools import watch as watch_module
from tools.health import Alarms
from tools.risk import describe_risk
from tools.watch import Watcher, changed_pixels
from ui_bridge import Api

PICTURE = Image.new("RGB", (400, 200))
VIEW = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "QQ=="}}]


# ---- panel ----

def test_feed_returns_only_what_is_new():
    feed = LiveFeed()
    feed.add("bir")
    feed.show(VIEW, "Ekran")
    first = feed.since(0, 0)
    assert [e["text"] for e in first["events"]] == ["bir"]
    assert first["image"]["src"].endswith("QQ==")
    feed.add("iki")
    feed.mark(0.5, 0.25)
    later = feed.since(first["events"][-1]["id"], first["image"]["id"])
    assert [e["text"] for e in later["events"]] == ["iki"]
    assert later["image"]["mark"] == [0.5, 0.25]
    assert feed.since(2, later["image"]["id"]) == {"events": [], "image": None}


def test_step_text_survives_missing_fields():
    assert describe_step("type_text", {"text": "42"}) == "Yazıyor: 42"
    assert describe_step("open_app", {}) == "open_app"


# ---- izleme ----

class Source:
    def __init__(self, changes):
        self.changes = list(changes)
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.closed = True

    def grab(self):
        return PICTURE

    def changed(self, *_):
        return self.changes.pop(0) if self.changes else False


def _watcher(monkeypatch, answers, changes=()):
    monkeypatch.setattr(watch_module, "POLL_SECONDS", 0.01)
    monkeypatch.setattr(watch_module, "MIN_INTERVAL", 0)
    source, prompts, alerts = Source(changes), [], []
    answers = iter(answers)

    def create(**request):
        prompts.append(request["messages"][0]["content"][1]["text"])
        answer = next(answers)
        if isinstance(answer, Exception):
            raise answer
        return NS(stop_reason="end_turn", content=[NS(type="text", text=answer)])

    watcher = Watcher(open_source=lambda *_: source)
    watcher.client = NS(with_options=lambda **_: NS(messages=NS(create=create)))
    watcher.on_alert = alerts.append
    return watcher, source, prompts, alerts


def _until(condition):
    deadline = time.monotonic() + 3
    while not condition() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert condition()


NO, YES = '{"met": false, "message": "yüzde 40"}', '{"met": true, "message": "İndirme bitti."}'


def test_watch_asks_only_on_change_and_alerts_once(monkeypatch):
    watcher, source, prompts, alerts = _watcher(monkeypatch, [NO, YES], [False, False, True])
    assert "izleniyor" in watcher.start("screen", "indirme bitsin")
    _until(lambda: alerts)
    _until(lambda: source.closed)
    assert alerts == ["İndirme bitti."] and len(prompts) == 2
    assert "yüzde 40" in prompts[1]
    assert watcher.active() == []


def test_repeating_watch_continues_until_stopped(monkeypatch):
    watcher, source, prompts, alerts = _watcher(monkeypatch, [YES, NO], [True])
    watcher.start("camera", "biri girsin", repeat=True)
    _until(lambda: len(prompts) == 2)
    assert "zaten verildi" in prompts[1]
    assert watcher.active()[0]["source"] == "camera"
    assert watcher.stop() == "İzleme durduruldu."
    assert source.closed and alerts == ["İndirme bitti."]
    assert watcher.stop() == "Süren bir izleme yok."


def test_lasting_failure_is_reported(monkeypatch):
    watcher, _source, prompts, alerts = _watcher(monkeypatch, [RuntimeError("bağlantı yok")] * 9)
    watcher.start("screen", "x")
    _until(lambda: alerts)
    assert len(prompts) == watch_module.MAX_FAILURES and "bağlantı yok" in alerts[0]


def test_camera_problem_is_returned_to_the_caller(monkeypatch):
    watcher, *_ = _watcher(monkeypatch, [])

    class Broken(Source):
        def __enter__(self):
            raise RuntimeError("Kamera açılamadı")

    watcher._open_source = lambda *_: Broken([])
    assert watcher.start("camera", "x") == "Başlamadı: Kamera açılamadı"
    assert watcher.active() == []


def test_changed_pixels_ignores_jarvis_window_and_caret():
    after = PICTURE.copy()
    ImageDraw.Draw(after).rectangle((10, 10, 30, 30), fill="white")
    assert changed_pixels(PICTURE, after, is_own=lambda x, y: False) >= watch_module.SCREEN_PIXELS
    assert changed_pixels(PICTURE, after, is_own=lambda x, y: True) == 0
    caret = PICTURE.copy()
    ImageDraw.Draw(caret).line((10, 10, 10, 30), fill="white")
    assert changed_pixels(PICTURE, caret, is_own=lambda x, y: False) < watch_module.SCREEN_PIXELS


# ---- bilgisayarın durumu ----

def test_alarm_needs_a_lasting_problem_and_does_not_nag():
    now = [0]
    alarms = Alarms(clock=lambda: now[0])
    hot = {"gpu_temp": 90, "ram": 40, "cpu": 20}
    assert alarms.check(hot) == []
    now[0] = 20
    alarms.check({**hot, "gpu_temp": 60})
    now[0] = 40
    assert alarms.check(hot) == []
    now[0] = 75
    assert "90 dereceye" in alarms.check(hot)[0]
    now[0] = 200
    assert alarms.check(hot) == []


# ---- uyarı ve güvenlik ----

def _brain(*responses):
    responses, calls = iter(responses), []
    client = NS(messages=NS(create=lambda **k: calls.append(k) or next(responses)))
    return Brain(client=client)


def _use(name, **args):
    return NS(stop_reason="tool_use", content=[NS(type="tool_use", name=name, input=args, id="1")])


DONE = NS(stop_reason="end_turn", content=[NS(type="text", text="Tamam.")])


def test_camera_watch_always_needs_yes():
    assert describe_risk("start_watch", {"source": "camera"})
    assert describe_risk("start_watch", {"source": "screen"}) is None
    assert "Emin misin" in _brain(_use("start_watch", source="camera", what="x")).ask("odayı izle")


def test_screen_content_cannot_open_the_camera(monkeypatch):
    ran = []
    monkeypatch.setattr(brain_module, "execute_tool", lambda n, a: ran.append(n) or VIEW)
    brain = _brain(_use("look_at_screen"), _use("look_at_camera"), DONE)
    brain.ask("ekrana bak")
    assert ran == ["look_at_screen"]
    assert brain.history[4]["content"][0]["content"] == CAMERA_BLOCKED


def test_alert_reaches_brain_and_cannot_be_mistaken_for_consent(monkeypatch):
    ran = []
    monkeypatch.setattr(brain_module, "execute_tool", lambda n, a: ran.append(n) or "ok")
    brain = _brain(_use("start_watch", source="camera", what="x"), DONE)
    spoken = []
    jarvis = Jarvis(brain=brain, speak_fn=lambda t, p: spoken.append(t))
    jarvis.handle_input("odayı izle")
    jarvis.alert("İndirme bitti.")
    jarvis.handle_input("evet")
    jarvis.wait_until_spoken()
    assert ran == []
    assert "İndirme bitti." in brain.history[-2]["content"]
    assert spoken[1] == "İndirme bitti."


def test_alert_heard_from_the_speaker_is_not_answered():
    asked = []
    jarvis = Jarvis(brain=NS(ask=lambda t: asked.append(t) or "c", voice_mode=False, notify=lambda t: None),
                    speak_fn=lambda t, p: None)
    heard = iter(["indirme bitti", "teşekkürler"])
    api = Api(jarvis, recorder=NS(stop=lambda: "yok.wav"), transcribe_fn=lambda p: next(heard))
    jarvis.alert("İndirme bitti.")
    assert api.stop_recording(True)["skipped"]
    api.stop_recording(True)
    assert asked == ["teşekkürler"]


def test_reply_waits_for_alert():
    log, gate = [], threading.Event()

    def speak(text, _persona):
        log.append(f"+{text}")
        if text == "uyarı":
            gate.wait(2)
        log.append(f"-{text}")

    jarvis = Jarvis(brain=NS(notify=lambda t: None), speak_fn=speak)
    jarvis.alert("uyarı")
    jarvis.say("cevap")
    gate.set()
    jarvis.wait_until_spoken()
    assert log == ["+uyarı", "-uyarı", "+cevap", "-cevap"]
