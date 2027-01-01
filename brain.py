import anthropic

import config
from persona import PERSONAS
from tools.registry import TOOL_SCHEMAS, execute_tool

WEB_SEARCH_TOOL = {"type": "web_search_20260209", "name": "web_search"}

MAX_TOKENS = 16000
MAX_ITERATIONS = 20
EMPTY_REPLY_FALLBACK = "Bir cevap üretemedim, lütfen tekrar dener misin?"


class Brain:
    def __init__(self, persona_name: str = "jarvis", client=None):
        self.persona_name = persona_name
        self.client = client or anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.history: list = []

    def set_persona(self, persona_name: str) -> None:
        self.persona_name = persona_name

    def _system_prompt(self) -> str:
        return PERSONAS[self.persona_name]["system_prompt"]

    def ask(self, user_text: str) -> str:
        history_before = len(self.history)
        self.history.append({"role": "user", "content": user_text})

        for _ in range(MAX_ITERATIONS):
            try:
                response = self.client.messages.create(
                    model=config.MODEL,
                    max_tokens=MAX_TOKENS,
                    system=self._system_prompt(),
                    tools=[*TOOL_SCHEMAS, WEB_SEARCH_TOOL],
                    messages=self.history,
                )
            except Exception as exc:
                del self.history[history_before:]
                return f"Bağlantı sırasında bir hata oluştu: {exc}"

            self.history.append({"role": "assistant", "content": response.content})

            if response.stop_reason not in ("tool_use", "pause_turn"):
                text = "".join(block.text for block in response.content if block.type == "text")
                return text.strip() and text or EMPTY_REPLY_FALLBACK

            if response.stop_reason == "pause_turn":
                continue

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result_text = execute_tool(block.name, block.input)
                    tool_results.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": result_text}
                    )
            self.history.append({"role": "user", "content": tool_results})

        return EMPTY_REPLY_FALLBACK
