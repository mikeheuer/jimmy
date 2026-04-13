"""LLM provider abstraction — supports Anthropic and OpenAI."""

from dataclasses import dataclass

import anthropic
import openai
import structlog

from config.settings import settings

logger = structlog.get_logger()


@dataclass
class LLMResponse:
    text: str
    model: str
    provider: str


class LLMClient:
    """Unified async LLM client that routes to Anthropic or OpenAI."""

    def __init__(self, model_override: str | None = None):
        self.provider = settings.provider
        self.model = model_override or settings.get_model()

        if self.provider == "openai":
            self._openai = openai.AsyncOpenAI(api_key=settings.openai_api_key)
            self._anthropic = None
        else:
            self._anthropic = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
            self._openai = None

    async def complete(
        self,
        system: str,
        messages: list[dict[str, str]],
        max_tokens: int = 4096,
    ) -> LLMResponse:
        if self.provider == "openai":
            return await self._complete_openai(system, messages, max_tokens)
        return await self._complete_anthropic(system, messages, max_tokens)

    async def _complete_anthropic(
        self, system: str, messages: list[dict[str, str]], max_tokens: int
    ) -> LLMResponse:
        response = await self._anthropic.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
        )
        return LLMResponse(
            text=response.content[0].text,
            model=self.model,
            provider="anthropic",
        )

    async def _complete_openai(
        self, system: str, messages: list[dict[str, str]], max_tokens: int
    ) -> LLMResponse:
        oai_messages = [{"role": "system", "content": system}]
        for msg in messages:
            oai_messages.append({"role": msg["role"], "content": msg["content"]})

        response = await self._openai.chat.completions.create(
            model=self.model,
            messages=oai_messages,
            max_tokens=max_tokens,
        )
        return LLMResponse(
            text=response.choices[0].message.content,
            model=self.model,
            provider="openai",
        )


def create_client(model_override: str | None = None) -> LLMClient:
    """Factory to create an LLM client using current settings."""
    return LLMClient(model_override=model_override)


def create_qa_client() -> LLMClient:
    """Factory to create an LLM client for the QA agent."""
    return LLMClient(model_override=settings.get_qa_model())
