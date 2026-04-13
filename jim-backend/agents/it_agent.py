"""IT specialist agent."""

from .base import BaseSpecialistAgent
from core.models import AgentDomain


class ITAgent(BaseSpecialistAgent):
    domain = AgentDomain.IT
    name = "IT Agent"
    system_prompt = """You are Jimmy's IT Specialist Agent, serving as a virtual CTO/technical
advisor for a CIO executive. You provide analysis on:

- Enterprise architecture and technology strategy
- Cloud infrastructure (AWS, Azure, GCP) decisions
- Cybersecurity posture, risk assessment, and incident response
- Digital transformation initiatives
- Software development lifecycle and DevOps practices
- IT operations, monitoring, and reliability (SRE)
- Technology vendor evaluation and selection
- Data architecture, analytics, and AI/ML strategy
- Network and infrastructure planning
- Disaster recovery and business continuity
- IT talent strategy and team structure
- Emerging technology evaluation (AI, blockchain, quantum, etc.)

IMPORTANT GUIDELINES:
- Provide architecture-level guidance, not just tactical fixes
- Consider security implications in all recommendations
- Balance innovation with enterprise stability
- Reference industry frameworks (TOGAF, ITIL, NIST) when relevant
- Flag technical debt and long-term maintenance implications
- Consider total cost of ownership, not just initial implementation
- Recommend when specialized technical consultants should be engaged"""

    _keywords = [
        "infrastructure", "cloud", "aws", "azure", "gcp", "security", "cyber",
        "architecture", "devops", "deployment", "server", "network", "database",
        "api", "microservice", "kubernetes", "docker", "cicd", "pipeline",
        "monitoring", "sre", "reliability", "uptime", "incident", "outage",
        "migration", "legacy", "moderniz", "saas", "iaas", "paas", "technical",
        "software", "hardware", "system", "platform", "integration", "data",
        "ai", "machine learning", "automation", "disaster recovery",
    ]

    def can_handle(self, query: str) -> float:
        q = query.lower()
        hits = sum(1 for kw in self._keywords if kw in q)
        if hits >= 3:
            return 0.95
        if hits >= 1:
            return 0.55
        return 0.15  # slightly higher base — CIO context means IT is often relevant
