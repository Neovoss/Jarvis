import threading

from brain import Brain
from persona import confirmation_line, detect_persona_switch


class Jarvis:
    def __init__(self, brain=None, speak_fn=None, default_persona: str = "jarvis"):
        self.persona = default_persona
        self.brain = brain or Brain(persona_name=default_persona)
        self.speak_fn = speak_fn
        self.last_speak_thread = None

    def handle_input(self, text: str) -> str:
        switch_target = detect_persona_switch(text)
        if switch_target:
            if switch_target != self.persona:
                self.persona = switch_target
                self.brain.set_persona(switch_target)
            reply = confirmation_line(switch_target)
        else:
            reply = self.brain.ask(text)

        if self.speak_fn:
            thread = threading.Thread(target=self.speak_fn, args=(reply, self.persona), daemon=True)
            self.last_speak_thread = thread
            thread.start()
        return reply
