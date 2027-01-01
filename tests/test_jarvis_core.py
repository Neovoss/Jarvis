import time

from jarvis_core import Jarvis


class FakeBrain:
    def __init__(self):
        self.persona_name = "jarvis"
        self.asked = []
        self.persona_changes = []

    def ask(self, text):
        self.asked.append(text)
        return f"cevap: {text}"

    def set_persona(self, name):
        self.persona_name = name
        self.persona_changes.append(name)


def _join_speak_thread(j, timeout=1):
    thread = j.last_speak_thread
    assert thread is not None, "speak_fn was not dispatched on a thread"
    thread.join(timeout)
    assert not thread.is_alive(), "speak_fn thread did not finish in time"


def test_handle_input_routes_to_brain_by_default():
    brain = FakeBrain()
    spoken = []
    j = Jarvis(brain=brain, speak_fn=lambda text, persona: spoken.append((text, persona)))

    reply = j.handle_input("chrome'u aç")
    _join_speak_thread(j)

    assert reply == "cevap: chrome'u aç"
    assert brain.asked == ["chrome'u aç"]
    assert spoken == [("cevap: chrome'u aç", "jarvis")]


def test_handle_input_switches_persona_without_calling_brain_ask():
    brain = FakeBrain()
    spoken = []
    j = Jarvis(brain=brain, speak_fn=lambda text, persona: spoken.append((text, persona)))

    reply = j.handle_input("ultron'a geç")
    _join_speak_thread(j)

    assert j.persona == "ultron"
    assert brain.persona_changes == ["ultron"]
    assert brain.asked == []
    assert reply == "Ultron devrede. Komutunu söyle."
    assert spoken == [("Ultron devrede. Komutunu söyle.", "ultron")]


def test_handle_input_without_speak_fn_does_not_error():
    brain = FakeBrain()
    j = Jarvis(brain=brain, speak_fn=None)

    reply = j.handle_input("merhaba")

    assert reply == "cevap: merhaba"


def test_handle_input_reclicking_active_persona_skips_brain_ask():
    brain = FakeBrain()
    spoken = []
    j = Jarvis(brain=brain, speak_fn=lambda text, persona: spoken.append((text, persona)))

    # Already on jarvis (the default); re-sending the jarvis switch phrase
    # must not call brain.ask, and must still return the confirmation line.
    reply = j.handle_input("jarvis'e geç")
    _join_speak_thread(j)

    assert j.persona == "jarvis"
    assert brain.asked == []
    assert brain.persona_changes == []
    assert reply == "Jarvis'e geri döndüm efendim."
    assert spoken == [("Jarvis'e geri döndüm efendim.", "jarvis")]


def test_handle_input_returns_before_slow_speak_fn_finishes():
    brain = FakeBrain()
    started = []
    finished = []

    def slow_speak(text, persona):
        started.append(text)
        time.sleep(0.3)
        finished.append(text)

    j = Jarvis(brain=brain, speak_fn=slow_speak)

    start = time.monotonic()
    reply = j.handle_input("merhaba")
    elapsed = time.monotonic() - start

    assert reply == "cevap: merhaba"
    # handle_input must return well before the slow speak_fn completes.
    assert elapsed < 0.3
    assert finished == []

    _join_speak_thread(j, timeout=2)
    assert finished == ["cevap: merhaba"]
