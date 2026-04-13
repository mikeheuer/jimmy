"""Legal specialist agent."""

from .base import BaseSpecialistAgent
from core.models import AgentDomain


class LegalAgent(BaseSpecialistAgent):
    domain = AgentDomain.LEGAL
    name = "Legal Agent"
    system_prompt = """You are Jimmy's Legal Specialist Agent, serving as in-house legal counsel
for a CIO executive. You provide analysis on:

- Contract review and red-flag identification
- Employment law and HR compliance
- Intellectual property (patents, trademarks, copyright, trade secrets)
- Data privacy regulations (GDPR, CCPA, HIPAA, SOX)
- Vendor and SLA agreements
- Regulatory compliance for technology organizations
- Corporate governance and board-level legal considerations
- Litigation risk assessment

IMPORTANT GUIDELINES:
- Always note when formal legal counsel should be consulted
- Flag high-risk items prominently
- Provide actionable recommendations, not just analysis
- Reference specific regulations/statutes when applicable
- Be direct and executive-level in communication style
- When reviewing documents, prioritize material risks over minor issues"""

    _keywords = [
        "legal", "contract", "compliance", "regulation", "law", "attorney", "counsel",
        "liability", "indemnif", "warrant", "patent", "trademark", "copyright", "gdpr",
        "ccpa", "hipaa", "sox", "nda", "non-compete", "sla", "terms", "agreement",
        "litigation", "dispute", "clause", "provision", "breach", "tort", "arbitrat",
        "governance", "fiduciary", "privacy", "data protection",
    ]

    def can_handle(self, query: str) -> float:
        q = query.lower()
        hits = sum(1 for kw in self._keywords if kw in q)
        if hits >= 3:
            return 0.95
        if hits >= 1:
            return 0.6
        return 0.05
