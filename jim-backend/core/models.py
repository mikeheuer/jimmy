"""Shared data models for Jim backend."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AgentDomain(str, Enum):
    LEGAL = "legal"
    FINANCE = "finance"
    IT = "it"
    BRANDING = "branding"
    PERSONAL_RELATIONS = "personal_relations"
    LOGIC = "logic"
    GENERAL = "general"


class QAVerdict(str, Enum):
    APPROVED = "approved"
    REVISED = "revised"
    ESCALATED = "escalated"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: "")
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentResponse(BaseModel):
    domain: AgentDomain
    content: str
    confidence: float = 1.0
    sources: list[str] = Field(default_factory=list)
    artifacts: list[dict[str, Any]] = Field(default_factory=list)


class QAResult(BaseModel):
    verdict: QAVerdict
    original_response: AgentResponse
    revised_content: str | None = None
    issues_found: list[str] = Field(default_factory=list)
    review_notes: str = ""


class ConversationRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)


class ConversationResponse(BaseModel):
    message: str
    conversation_id: str
    domain: AgentDomain
    qa_verdict: QAVerdict
    artifacts: list[dict[str, Any]] = Field(default_factory=list)
    actions_requested: list[dict[str, Any]] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)


class ActionRequest(BaseModel):
    action_id: str
    action_type: str
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    requires_approval: bool = True


class ActionApproval(BaseModel):
    action_id: str
    approved: bool
    notes: str = ""


class DashboardData(BaseModel):
    calendar_events: list[dict[str, Any]] = Field(default_factory=list)
    email_summary: dict[str, Any] = Field(default_factory=dict)
    recent_messages: list[dict[str, Any]] = Field(default_factory=list)
    pending_actions: list[ActionRequest] = Field(default_factory=list)
    daily_brief: str = ""
