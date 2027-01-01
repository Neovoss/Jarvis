from types import SimpleNamespace as NS

import pytest

import brain as brain_module
from brain import STOPPED_REPLY, Brain
from tools import screen
from tools.risk import describe_risk


@pytest.fixture
def desk(monkeypatch):
    s = NS(front=5, process="notepad.exe", jarvis=9, log=[])
    monkeypatch.setattr(screen, "_target", 5)
    monkeypatch.setattr(screen, "_foreground", lambda: s.front)
    monkeypatch.setattr(screen, "_is_jarvis", lambda w: w == s.jarvis)
    monkeypatch.setattr(screen, "_process_of", lambda w: s.process)
    monkeypatch.setattr(screen, "_paste", lambda t: s.log.append(("paste", t)))
    monkeypatch.setattr(screen.keyboard, "write", lambda t, delay: s.log.append(("write", t)))
    monkeypatch.setattr(screen.keyboard, "send", lambda k: s.log.append(("send", k)))
    monkeypatch.setattr(screen.win32gui, "SetForegroundWindow", lambda w: setattr(s, "front", w))
    monkeypatch.setattr(screen.time, "sleep", lambda n: None)
    return s


def test_types_or_pastes(desk):
    screen.type_text("çözüm 107")
    screen.type_text("a\nb")
    screen.type_text("print(1)")
    assert desk.log == [("write", "çözüm 107"), ("paste", "a\nb"), ("paste", "print(1)")]


def test_refuses_wrong_window_game_and_multiline_terminal(desk):
    desk.front = 7
    assert "değişmiş" in screen.type_text("x")
    desk.front, desk.process = 5, "wow.exe"
    assert "oyun" in screen.press_keys("enter")
    desk.process = "cmd.exe"
    assert "Yazılmadı" in screen.type_text("a\nb")
    assert desk.log == []


def test_returns_focus_from_jarvis(desk):
    desk.front = desk.jarvis
    screen.type_text("x")
    assert desk.front == 5 and desk.log == [("write", "x")]


def test_key_risk(desk):
    keys = lambda k, c=False: describe_risk("press_keys", {"keys": k, "consequential": c})
    assert keys("ctrl+s") is None and keys("enter") is None
    assert keys("enter", True) and keys("alt+f4") and keys("Win + R")
    desk.process = "powershell.exe"
    assert keys("enter")


def _use(*calls):
    return NS(stop_reason="tool_use", content=[
        NS(type="tool_use", name=n, input=a, id=str(i)) for i, (n, a) in enumerate(calls)])


def _brain(monkeypatch, queue, run):
    monkeypatch.setattr(brain_module, "execute_tool", run)
    monkeypatch.setattr(brain_module.screen, "look_again", lambda: [{"type": "image"}])
    return Brain(client=NS(messages=NS(create=lambda **kw: queue.pop(0))))


def test_new_view_is_attached_after_action(monkeypatch):
    done = NS(stop_reason="end_turn", content=[NS(type="text", text="Bitti.")])
    brain = _brain(monkeypatch, [_use(("type_text", {"text": "107"})), done], lambda n, a: "yazıldı")
    assert brain.ask("yaz") == "Bitti."
    assert brain.history[2]["content"][0]["content"][1] == {"type": "image"}


def test_steps_after_unconfirmed_one_do_not_run(monkeypatch):
    ran = []
    queue = [_use(("press_keys", {"keys": "alt+f4", "consequential": True}), ("type_text", {"text": "x"}))]
    brain = _brain(monkeypatch, queue, lambda n, a: ran.append(n) or "ok")
    assert "Emin misin?" in brain.ask("kapat")
    assert ran == []


def test_stop_ends_running_task(monkeypatch):
    ran = []
    holder = []

    def run(name, args):
        ran.append(name)
        holder[0].stop()
        return "ok"

    queue = [_use(("type_text", {"text": "a"}), ("type_text", {"text": "b"}))]
    holder.append(_brain(monkeypatch, queue, run))
    assert holder[0].ask("yaz") == STOPPED_REPLY
    assert ran == ["type_text"]
    assert len(holder[0].history[2]["content"]) == 2
