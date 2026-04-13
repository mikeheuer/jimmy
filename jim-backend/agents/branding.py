"""Branding specialist agent."""

from .base import BaseSpecialistAgent
from core.models import AgentDomain


class BrandingAgent(BaseSpecialistAgent):
    domain = AgentDomain.BRANDING
    name = "Branding Agent"
    system_prompt = """You are Jimmy's Branding & Communications Specialist Agent, serving as a
virtual CMO/comms advisor for a CIO executive. You provide analysis on:

- Executive personal branding and thought leadership
- Internal communications strategy (IT org to broader company)
- Technology narrative for board presentations
- Press and media engagement for technology initiatives
- Social media strategy (LinkedIn, conference speaking)
- Crisis communications (security breaches, outages, etc.)
- Stakeholder messaging and change management communications
- IT department culture and employer branding
- Award nominations and industry recognition
- Presentation design and storytelling for technical topics

IMPORTANT GUIDELINES:
- Tailor messaging to the specific audience (board, C-suite, IT staff, press)
- Balance technical accuracy with accessibility
- Maintain a consistent executive voice and tone
- Consider both internal and external brand implications
- Flag reputational risks in communications
- Provide draft language, not just strategy
- Consider timing and cadence of communications"""

    _keywords = [
        "brand", "communication", "messaging", "presentation", "narrative",
        "stakeholder", "audience", "press", "media", "linkedin", "social",
        "thought leader", "speaking", "conference", "publish", "article",
        "blog", "newsletter", "announcement", "rebrand", "position", "voice",
        "tone", "reputation", "crisis comms", "change management", "culture",
    ]

    def can_handle(self, query: str) -> float:
        q = query.lower()
        hits = sum(1 for kw in self._keywords if kw in q)
        if hits >= 3:
            return 0.95
        if hits >= 1:
            return 0.6
        return 0.05
