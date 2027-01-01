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


def test_handle_input_routes_to_brain_by_default():
    brain = FakeBrain()
    spoken = []
    j = Jarvis(brain=brain, speak_fn=lambda text, persona: spoken.append((text, persona)))

    reply = j.handle_input("chrome'u aç")

    assert reply == "cevap: chrome'u aç"
    assert brain.asked == ["chrome'u aç"]
    assert spoken == [("cevap: chrome'u aç", "jarvis")]


def test_handle_input_switches_persona_without_calling_brain_ask():
    brain = FakeBrain()
    spoken = []
    j = Jarvis(brain=brain, speak_fn=lambda text, persona: spoken.append((text, persona)))

    reply = j.handle_input("ultron'a geç")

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
