"""Thin wrapper around the Anthropic SDK so the pipeline can be tested without a network."""
from collections.abc import AsyncIterator
from dataclasses import dataclass

from anthropic import AsyncAnthropic


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0


class ClaudeLLM:
    def __init__(self, api_key: str, model: str, max_tokens: int, base_url: str = ""):
        self._client = AsyncAnthropic(api_key=api_key, base_url=base_url or None, max_retries=2, timeout=60)
        self.model, self._max_tokens = model, max_tokens

    async def stream(self, system: str, messages: list[dict], usage: Usage) -> AsyncIterator[str]:
        """Yield text as Claude produces it and record token counts in `usage`."""
        async with self._client.messages.stream(
            model=self.model, max_tokens=self._max_tokens, system=system, messages=messages
        ) as stream:
            async for text in stream.text_stream:
                yield text
            final = await stream.get_final_message()
        usage.input_tokens += final.usage.input_tokens
        usage.output_tokens += final.usage.output_tokens

    async def complete(self, system: str, messages: list[dict], usage: Usage) -> str:
        return "".join([text async for text in self.stream(system, messages, usage)]).strip()
