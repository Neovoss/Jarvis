import anthropic

import config
from persona import PERSONAS
from tools.registry import TOOL_SCHEMAS, execute_tool

WEB_SEARCH_TOOL = {"type": "web_search_20250305", "name": "web_search"}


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
        self.history.append({"role": "user", "content": user_text})

        while True:
            response = self.client.messages.create(
                model=config.MODEL,
                max_tokens=1024,
                system=self._system_prompt(),
                tools=[*TOOL_SCHEMAS, WEB_SEARCH_TOOL],
                messages=self.history,
            )
            self.history.append({"role": "assistant", "content": response.content})

            if response.stop_reason != "tool_use":
                return "".join(block.text for block in response.content if block.type == "text")

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result_text = execute_tool(block.name, block.input)
                    tool_results.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": result_text}
                    )
            self.history.append({"role": "user", "content": tool_results})
