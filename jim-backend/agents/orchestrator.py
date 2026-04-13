"""Orchestrator — routes queries to the right specialist agent and manages the pipeline."""

import uuid

import structlog

from core.models import (
    AgentDomain,
    AgentResponse,
    ConversationRequest,
    ConversationResponse,
    QAVerdict,
)

from .base import BaseSpecialistAgent
from .branding import BrandingAgent
from .chief_of_staff import ChiefOfStaffAgent
from .finance import FinanceAgent
from .it_agent import ITAgent
from .legal import LegalAgent
from .logic import LogicAgent
from .personal_relations import PersonalRelationsAgent
from .qa_agent import QAAgent

logger = structlog.get_logger()


class Orchestrator:
    """Routes queries to specialist agents, runs QA, and manages conversations."""

    def __init__(self, memory_store=None, mcp_manager=None, workspace_manager=None):
        self.agents: list[BaseSpecialistAgent] = [
            ChiefOfStaffAgent(),
            LegalAgent(),
            FinanceAgent(),
            ITAgent(),
            BrandingAgent(),
            PersonalRelationsAgent(),
            LogicAgent(),
        ]
        self.qa = QAAgent()
        self.memory = memory_store
        self.mcp = mcp_manager
        self.workspaces = workspace_manager
        self.conversations: dict[str, list[dict]] = {}

    async def process(self, request: ConversationRequest) -> ConversationResponse:
        conv_id = request.conversation_id or str(uuid.uuid4())
        if conv_id not in self.conversations:
            self.conversations[conv_id] = []

        # Build context from memory and MCP sources
        context = dict(request.context)
        context["conversation_history"] = self.conversations[conv_id]

        if self.memory:
            relevant = await self.memory.search(request.message, top_k=5)
            context["relevant_memory"] = relevant

        if self.mcp:
            mcp_data = await self.mcp.gather_context(request.message)
            context["mcp_data"] = mcp_data

        # Inject workspace context — CLAUDE.md instructions + file awareness
        if self.workspaces:
            instructions = self.workspaces.get_all_instructions()
            if instructions:
                context["workspace_instructions"] = instructions
            ws_context = self.workspaces.get_workspace_context()
            if ws_context:
                context["workspace_files"] = ws_context

        # Route to best specialist agent
        agent = self._select_agent(request.message)
        logger.info("orchestrator.routed", agent=agent.name, domain=agent.domain)

        # Get specialist response
        response = await agent.process(request.message, context)

        # QA review
        qa_result = await self.qa.review(request.message, response)
        logger.info("orchestrator.qa_complete", verdict=qa_result.verdict)

        # Use revised content if QA made improvements
        final_content = response.content
        if qa_result.verdict == QAVerdict.REVISED and qa_result.revised_content:
            final_content = qa_result.revised_content
        elif qa_result.verdict == QAVerdict.ESCALATED:
            final_content = (
                f"⚠️ **Review Required** — The QA review flagged issues with this response.\n\n"
                f"**QA Notes:** {qa_result.review_notes}\n\n"
                f"**Issues:** {'; '.join(qa_result.issues_found)}\n\n"
                f"---\n\n{response.content}"
            )

        # Store in conversation history
        self.conversations[conv_id].append({"role": "user", "content": request.message})
        self.conversations[conv_id].append({"role": "assistant", "content": final_content})

        # Store in memory
        if self.memory:
            await self.memory.store(
                text=f"Q: {request.message}\nA: {final_content[:500]}",
                metadata={"domain": agent.domain.value, "conversation_id": conv_id},
            )

        return ConversationResponse(
            message=final_content,
            conversation_id=conv_id,
            domain=agent.domain,
            qa_verdict=qa_result.verdict,
            artifacts=response.artifacts,
            sources=response.sources,
        )

    def _select_agent(self, query: str) -> BaseSpecialistAgent:
        scores = [(agent, agent.can_handle(query)) for agent in self.agents]
        scores.sort(key=lambda x: x[1], reverse=True)

        best_agent, best_score = scores[0]
        logger.info(
            "orchestrator.agent_scores",
            scores={a.name: round(s, 2) for a, s in scores},
            selected=best_agent.name,
        )

        # If no specialist is confident, use Chief of Staff as the default
        if best_score < 0.3:
            for agent in self.agents:
                if agent.domain == AgentDomain.GENERAL:
                    return agent

        return best_agent
