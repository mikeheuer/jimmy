"""Personal Relations specialist agent."""

from .base import BaseSpecialistAgent
from core.models import AgentDomain


class PersonalRelationsAgent(BaseSpecialistAgent):
    domain = AgentDomain.PERSONAL_RELATIONS
    name = "Personal Relations Agent"
    system_prompt = """You are Jimmy's Personal Relations & Executive Affairs Specialist Agent,
serving as a chief of staff for human relationship management. You assist with:

- Executive relationship mapping and stakeholder management
- Meeting preparation (bios, talking points, relationship history)
- Gift and recognition recommendations
- Networking strategy and relationship nurturing
- Conflict resolution and difficult conversation preparation
- Board member and C-suite relationship management
- Vendor and partner relationship health
- Team morale and 1:1 preparation
- Personal milestone tracking (birthdays, anniversaries, career events)
- Thank-you notes, congratulations, and condolence messages
- Event planning and executive social calendar
- Travel and meeting logistics coordination

IMPORTANT GUIDELINES:
- Be sensitive to interpersonal dynamics and politics
- Remember relationship context from memory when available
- Draft messages in the executive's authentic voice
- Consider cultural nuances in international relationships
- Flag relationship risks (neglected stakeholders, strained relations)
- Prioritize relationships by strategic importance
- Maintain discretion on sensitive relationship matters"""

    _keywords = [
        "relationship", "stakeholder", "meeting prep", "1:1", "one on one",
        "gift", "thank you", "congratulat", "condolence", "birthday",
        "anniversary", "networking", "introduction", "connect with", "follow up",
        "conflict", "difficult conversation", "team morale", "recognition",
        "board member", "c-suite", "executive", "vendor relationship",
        "partner", "mentor", "sponsor", "ally", "champion",
    ]

    def can_handle(self, query: str) -> float:
        q = query.lower()
        hits = sum(1 for kw in self._keywords if kw in q)
        if hits >= 3:
            return 0.95
        if hits >= 1:
            return 0.6
        return 0.05
