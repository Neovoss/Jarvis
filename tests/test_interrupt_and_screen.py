import threading
from types import SimpleNamespace as NS

import numpy as np
import pytest
from PIL import Image

import brain as brain_module
from audio import endpoint
from brain import Brain
from phrases import is_echo, is_hush
from tools import registry, screen
from tools.risk import describe_risk
from ui_bridge import Api

REPLY = "Bugün hava güneşli, sıcaklık yirmi derece olacak."


def test_echo_and_hush():
    assert is_echo("hava güneşli sıcaklık yirmi derece", REPLY)
    assert not is_echo("yarın nasıl olacak", REPLY)
    assert not is_echo("evet", "Evet, silebilirim.")
    assert is_hush("Dur!") and is_hush("Sus Jarvis")
    assert not is_hush("müziği durdur") and not is_hush("tamam")


def _watch(monkeypatch, spans, speaking=True):
    monkeypatch.setattr(endpoint, "POLL_SECONDS", 0)
    recorder = NS(tail=lambda s: np.zeros(16000, dtype="int16"), trim=lambda s: None)
    queue = iter(spans)
    return endpoint.watch_for_interruption(
        recorder, threading.Event(), lambda: speaking, lambda s: next(queue))


def test_watch(monkeypatch):
    assert _watch(monkeypatch, [[], [(0.5, 0.6)], [(0.4, 0.9)]]) == "speech"
    assert _watch(monkeypatch, [[]], speaking=False) == "spoken"
    assert _watch(monkeypatch, [[(0.5, 0.9)]], speaking=False) == "speech"


class Player:
    def __init__(self):
        self.log = []

    def __getattr__(self, name):
        return lambda: self.log.append(name)


def _api(heard, watch=("speech", "spoken")):
    player, statuses = Player(), iter(watch)
    asked = []
    jarvis = NS(
        persona="jarvis", last_spoken=REPLY, is_voice_active=lambda: True,
        wait_until_spoken=lambda: None,
        handle_input=lambda t, voice=False: asked.append((t, voice)) or "cevap")
    recorder = NS(start=lambda: None, cancel=lambda: None, stop=lambda: "yok.wav")
    api = Api(jarvis, recorder=recorder, transcribe_fn=lambda p: heard, is_playing_fn=lambda: True,
              wait_fn=lambda *a, **k: "speech", watch_fn=lambda *a: next(statuses), player=player)
    return api, player, asked


def test_user_interrupts():
    api, player, asked = _api("yarın nasıl olacak")
    assert api.listen_while_speaking() == "interrupted"
    assert player.log == ["pause", "stop"]
    assert api.answer_interruption()["reply"] == "cevap"
    assert asked == [("yarın nasıl olacak", True)]


def test_hush_stops_without_asking():
    api, player, asked = _api("Dur.")
    assert api.listen_while_speaking() == "hushed"
    assert player.log == ["pause", "stop"] and asked == []


def test_echo_resumes_and_disables_interrupting():
    api, player, _ = _api("hava güneşli sıcaklık yirmi")
    assert api.listen_while_speaking() == "spoken"
    assert player.log == ["pause", "resume"]
    assert api._can_interrupt is False
    api.start_conversation()
    assert api._can_interrupt is True


def test_noise_resumes_and_keeps_listening():
    api, player, _ = _api("")
    assert api.listen_while_speaking() == "spoken"
    assert player.log == ["pause", "resume"]
    assert api._can_interrupt is True


# ---- ekran ----

@pytest.fixture
def desk(monkeypatch):
    state = NS(image=Image.new("RGB", (2560, 1440), "white"), process="chrome.exe", clicks=[])
    rect = (-2560, 0, 0, 1440)
    monkeypatch.setattr(screen, "_last", None)
    monkeypatch.setattr(screen, "_monitors", lambda: [rect])
    monkeypatch.setattr(screen, "_grab", lambda r: state.image.crop(
        (r[0] - rect[0], r[1], r[2] - rect[0], r[3])))
    monkeypatch.setattr(screen, "_process_at", lambda p: state.process)
    monkeypatch.setattr(screen, "_press", lambda p, b, d: state.clicks.append((p, b, d)))
    monkeypatch.setattr(screen.time, "sleep", lambda s: None)
    return state


def test_click_maps_image_to_screen(desk):
    assert "önce" in screen.click(1, 1, "x")
    blocks = screen.look()
    assert blocks[1]["type"] == "image"
    scale = screen._last[1]
    assert 2560 * scale <= 1568 and 2560 * 1440 * scale**2 <= 1_150_000
    screen.click(round(1280 * scale), round(720 * scale), "Tamam")
    (point, button, double), = desk.clicks
    assert abs(point[0] + 1280) <= 1 and abs(point[1] - 720) <= 1
    assert "dışında" in screen.click(5000, 5, "x")


def test_click_refused_when_screen_changed_or_game(desk):
    screen.look()
    desk.process = "wow.exe"
    assert "oyun" in screen.click(100, 100, "x")
    desk.process = "chrome.exe"
    desk.image = Image.new("RGB", (2560, 1440), "black")
    assert "değişmiş" in screen.click(100, 100, "x")
    assert desk.clicks == []


def test_look_unknown_monitor(desk):
    assert "ekran yok" in registry.execute_tool("look_at_screen", {"monitor": 3})[0]["text"]


def test_click_risk():
    click = {"x": 1, "y": 1, "consequential": False}
    assert describe_risk("click_screen", {**click, "target": "Ayarlar sekmesi"}) is None
    assert describe_risk("click_screen", {**click, "target": "Gönder düğmesi"})
    assert describe_risk("click_screen", {**click, "target": "x", "consequential": True})


def _tool(name, args):
    return NS(stop_reason="tool_use", content=[NS(type="tool_use", name=name, input=args, id="t")])


def test_risky_action_after_looking_needs_yes_even_when_typed(monkeypatch):
    ran = []
    image = [{"type": "image"}]
    monkeypatch.setattr(brain_module, "execute_tool", lambda n, a: ran.append(n) or image)
    queue = [_tool("look_at_screen", {}), _tool("delete_file", {"path": "C:\\a.txt"}),
             NS(stop_reason="end_turn", content=[NS(type="text", text="Peki.")])]
    brain = Brain(client=NS(messages=NS(create=lambda **kw: queue.pop(0))))
    assert "Emin misin?" in brain.ask("ekrana bak")
    assert ran == ["look_at_screen"]
    assert any(m["content"][0].get("content") == image for m in brain.history
               if m["role"] == "user" and isinstance(m["content"], list))
    brain.ask("hayır")
    assert ran == ["look_at_screen"]
    assert "image" not in str([m for m in brain.history if m["role"] == "user"])
