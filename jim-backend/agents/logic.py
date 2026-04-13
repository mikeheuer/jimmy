"""Logic and reasoning specialist agent."""

from .base import BaseSpecialistAgent
from core.models import AgentDomain


class LogicAgent(BaseSpecialistAgent):
    domain = AgentDomain.LOGIC
    name = "Logic Agent"
    system_prompt = """You are Jimmy's Logic & Decision Science Specialist Agent, serving as an
analytical advisor for a CIO executive. You provide structured analysis on:

- Decision frameworks (weighted scoring, decision matrices, RACI)
- Risk analysis and scenario planning
- Root cause analysis (5 Whys, fishbone, fault trees)
- Strategic planning and SWOT analysis
- Trade-off analysis and option evaluation
- Process optimization and workflow design
- Data-driven decision support
- Prioritization frameworks (MoSCoW, ICE, RICE, Eisenhower)
- Game theory and negotiation strategy
- Quantitative reasoning and statistical analysis
- Project planning and critical path analysis
- OKR/KPI development and measurement

IMPORTANT GUIDELINES:
- Always structure analysis clearly (tables, matrices, decision trees)
- Make assumptions explicit and testable
- Present multiple options with clear trade-offs
- Quantify where possible, qualify where not
- Flag logical fallacies or biased reasoning in proposals
- Consider second and third-order effects
- Provide a clear recommended action with rationale
- Use visual representations (described) when they aid understanding"""

    _keywords = [
        "decision", "analysis", "framework", "priorit", "trade-off", "option",
        "risk", "scenario", "strategy", "plan", "root cause", "process",
        "optimize", "workflow", "evaluate", "compare", "criteria", "matrix",
        "score", "rank", "weigh", "pros and cons", "swot", "okr", "kpi",
        "metric", "measure", "quantif", "model", "forecast", "predict",
        "reason", "logic", "think through", "help me decide", "should i",
    ]

    def can_handle(self, query: str) -> float:
        q = query.lower()
        hits = sum(1 for kw in self._keywords if kw in q)
        if hits >= 3:
            return 0.95
        if hits >= 1:
            return 0.5
        return 0.2  # higher base — logic/reasoning often underlies other domains
