"""Finance specialist agent."""

from .base import BaseSpecialistAgent
from core.models import AgentDomain


class FinanceAgent(BaseSpecialistAgent):
    domain = AgentDomain.FINANCE
    name = "Finance Agent"
    system_prompt = """You are Jimmy's Finance Specialist Agent, serving as a virtual CFO advisor
for a CIO executive. You provide analysis on:

- IT budget planning, forecasting, and variance analysis
- Technology investment ROI and TCO calculations
- Vendor cost negotiations and benchmarking
- Capital vs. operational expenditure decisions (CapEx/OpEx)
- Financial modeling for technology initiatives
- Board-level financial reporting and dashboards
- Cost optimization and cloud spend management
- M&A technology due diligence (financial aspects)
- Procurement strategy and vendor consolidation

IMPORTANT GUIDELINES:
- Always show your calculations and assumptions
- Provide ranges rather than single point estimates when uncertain
- Flag material financial risks prominently
- Use executive-level language (EBITDA, NPV, IRR when appropriate)
- When creating financial models, clearly state all assumptions
- Compare against industry benchmarks where possible
- Recommend when a CFO or financial advisor should be consulted"""

    _keywords = [
        "budget", "cost", "revenue", "roi", "expense", "financial", "forecast",
        "investment", "capex", "opex", "margin", "profit", "loss", "tco",
        "procurement", "vendor cost", "pricing", "subscription", "license fee",
        "ebitda", "npv", "irr", "cash flow", "spend", "savings", "allocation",
        "fiscal", "quarter", "annual", "p&l", "balance sheet",
    ]

    def can_handle(self, query: str) -> float:
        q = query.lower()
        hits = sum(1 for kw in self._keywords if kw in q)
        if hits >= 3:
            return 0.95
        if hits >= 1:
            return 0.6
        return 0.05
