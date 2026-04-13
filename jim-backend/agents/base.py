"""Base class for all specialist agents."""

import structlog

from config.settings import settings
from core.llm import LLMClient, create_client
from core.models import AgentDomain, AgentResponse

logger = structlog.get_logger()


class BaseSpecialistAgent:
    """Base specialist agent — provider-agnostic via LLMClient."""

    domain: AgentDomain = AgentDomain.GENERAL
    system_prompt: str = "You are a helpful assistant."
    name: str = "General Agent"

    def __init__(self):
        self.llm = create_client()

    async def process(self, query: str, context: dict | None = None) -> AgentResponse:
        context = context or {}
        messages = [{"role": "user", "content": self._build_prompt(query, context)}]

        logger.info(
            "agent.processing",
            agent=self.name,
            domain=self.domain,
            provider=self.llm.provider,
            model=self.llm.model,
            query_len=len(query),
        )

        # Build system prompt: base + workspace CLAUDE.md instructions
        system = self.system_prompt
        if context.get("workspace_instructions"):
            system += (
                "\n\n--- WORKSPACE INSTRUCTIONS (from CLAUDE.md) ---\n"
                "The following instructions come from the user's working folders. "
                "Respect these as directives for how to behave and respond.\n\n"
                + context["workspace_instructions"]
            )

        response = await self.llm.complete(
            system=system,
            messages=messages,
        )

        return AgentResponse(
            domain=self.domain,
            content=response.text,
            confidence=self._estimate_confidence(response.text, query),
            sources=self._extract_sources(response.text),
        )

    def _build_prompt(self, query: str, context: dict) -> str:
        parts = []
        if context.get("conversation_history"):
            parts.append("Previous conversation context:")
            for msg in context["conversation_history"][-5:]:
                parts.append(f"  {msg['role']}: {msg['content'][:200]}")
            parts.append("")
        if context.get("relevant_memory"):
            parts.append(f"Relevant memory: {context['relevant_memory']}")
            parts.append("")
        if context.get("mcp_data"):
            parts.append(f"Available data: {context['mcp_data']}")
            parts.append("")
        if context.get("workspace_files"):
            parts.append(context["workspace_files"])
            parts.append("")
        parts.append(query)
        return "\n".join(parts)

    def _estimate_confidence(self, response: str, query: str) -> float:
        hedging = ["i'm not sure", "it's unclear", "i don't have", "uncertain", "might be"]
        confidence = 0.9
        lower = response.lower()
        for phrase in hedging:
            if phrase in lower:
                confidence -= 0.15
        return max(0.1, confidence)

    def _extract_sources(self, response: str) -> list[str]:
        return []

    def can_handle(self, query: str) -> float:
        """Return 0-1 score of how well this agent can handle the query."""
        return 0.1
