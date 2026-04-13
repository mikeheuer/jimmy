"""FastAPI server — the HTTP/WebSocket API that the Jimmy macOS app connects to."""

import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import structlog
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents.orchestrator import Orchestrator
from config.settings import settings
from core.models import (
    ActionApproval,
    ConversationRequest,
    ConversationResponse,
    DashboardData,
)
from core.workspace import WorkspaceManager
from docgen.generator import DocumentGenerator
from mcp_clients.manager import MCPClientManager
from memory.store import MemoryStore

logger = structlog.get_logger()

# Global instances
orchestrator: Orchestrator | None = None
memory_store: MemoryStore | None = None
mcp_manager: MCPClientManager | None = None
doc_generator: DocumentGenerator | None = None
workspace_manager: WorkspaceManager | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator, memory_store, mcp_manager, doc_generator, workspace_manager

    logger.info("jim.starting", host=settings.host, port=settings.port)

    memory_store = MemoryStore()
    mcp_manager = MCPClientManager()
    doc_generator = DocumentGenerator()
    workspace_manager = WorkspaceManager()
    orchestrator = Orchestrator(
        memory_store=memory_store,
        mcp_manager=mcp_manager,
        workspace_manager=workspace_manager,
    )

    logger.info(
        "jim.ready",
        mcp_servers=len(mcp_manager.list_available()),
        agents=len(orchestrator.agents),
        workspaces=len(workspace_manager.workspaces),
    )
    yield
    logger.info("jim.stopping")


app = FastAPI(
    title="Jimmy Backend",
    description="Agentic Chief of Staff API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to the app's origin
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health & Status ──────────────────────────────────────────────────────────


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


@app.get("/status")
async def status():
    return {
        "status": "running",
        "provider": settings.provider,
        "model": settings.get_model(),
        "qa_model": settings.get_qa_model(),
        "mcp_servers": mcp_manager.list_available() if mcp_manager else [],
        "agent_count": len(orchestrator.agents) if orchestrator else 0,
        "memory_entries": memory_store.collection.count() if memory_store else 0,
        "workspaces": workspace_manager.list_all() if workspace_manager else [],
    }


# ── Conversation ─────────────────────────────────────────────────────────────


@app.post("/chat", response_model=ConversationResponse)
async def chat(request: ConversationRequest):
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Jim is starting up")
    return await orchestrator.process(request)


# ── WebSocket for streaming conversation ─────────────────────────────────────


class ConnectionManager:
    def __init__(self):
        self.active: dict[str, WebSocket] = {}

    async def connect(self, ws: WebSocket, client_id: str):
        await ws.accept()
        self.active[client_id] = ws
        logger.info("ws.connected", client_id=client_id)

    def disconnect(self, client_id: str):
        self.active.pop(client_id, None)
        logger.info("ws.disconnected", client_id=client_id)

    async def send(self, client_id: str, data: dict):
        if client_id in self.active:
            await self.active[client_id].send_json(data)


ws_manager = ConnectionManager()


@app.websocket("/ws/{client_id}")
async def websocket_endpoint(ws: WebSocket, client_id: str):
    await ws_manager.connect(ws, client_id)
    try:
        while True:
            data = await ws.receive_json()
            msg_type = data.get("type", "chat")

            if msg_type == "chat":
                request = ConversationRequest(
                    message=data["message"],
                    conversation_id=data.get("conversation_id"),
                    context=data.get("context", {}),
                )

                # Send "thinking" status
                await ws_manager.send(client_id, {
                    "type": "status",
                    "status": "processing",
                    "message": "Jim is thinking...",
                })

                response = await orchestrator.process(request)

                await ws_manager.send(client_id, {
                    "type": "response",
                    "data": response.model_dump(mode="json"),
                })

            elif msg_type == "action_approval":
                approval = ActionApproval(**data["approval"])
                await ws_manager.send(client_id, {
                    "type": "action_result",
                    "action_id": approval.action_id,
                    "status": "approved" if approval.approved else "denied",
                })

    except WebSocketDisconnect:
        ws_manager.disconnect(client_id)


# ── Dashboard ────────────────────────────────────────────────────────────────


@app.get("/dashboard", response_model=DashboardData)
async def get_dashboard():
    """Get dashboard data — calendar, email summary, pending actions."""
    data = DashboardData()

    if mcp_manager:
        # Gather dashboard data from MCP sources
        try:
            calendar_data = await mcp_manager.gather_context("today's calendar events")
            data.calendar_events = calendar_data.get("calendar", {}).get("events", [])
        except Exception as e:
            logger.warning("dashboard.calendar_error", error=str(e))

        try:
            email_data = await mcp_manager.gather_context("email inbox summary")
            data.email_summary = email_data.get("email", {})
        except Exception as e:
            logger.warning("dashboard.email_error", error=str(e))

    return data


# ── Document Generation ──────────────────────────────────────────────────────


class WordDocRequest(BaseModel):
    title: str
    sections: list[dict[str, Any]]
    filename: str | None = None


class ExcelRequest(BaseModel):
    title: str
    sheets: list[dict[str, Any]]
    filename: str | None = None


@app.post("/docs/word")
async def create_word_doc(request: WordDocRequest):
    if not doc_generator:
        raise HTTPException(status_code=503, detail="Document generator not ready")
    path = doc_generator.create_word_doc(request.title, request.sections, request.filename)
    return {"path": str(path), "filename": path.name}


@app.post("/docs/excel")
async def create_excel(request: ExcelRequest):
    if not doc_generator:
        raise HTTPException(status_code=503, detail="Document generator not ready")
    path = doc_generator.create_excel(request.title, request.sheets, request.filename)
    return {"path": str(path), "filename": path.name}


# ── Memory ───────────────────────────────────────────────────────────────────


@app.get("/memory/search")
async def search_memory(q: str, limit: int = 5):
    if not memory_store:
        raise HTTPException(status_code=503, detail="Memory not ready")
    results = await memory_store.search(q, top_k=limit)
    return {"results": results}


@app.get("/memory/recent")
async def recent_memories(limit: int = 20):
    if not memory_store:
        raise HTTPException(status_code=503, detail="Memory not ready")
    entries = await memory_store.get_recent(limit=limit)
    return {"entries": entries}


# ── Workspaces ──────────────────────────────────────────────────────────────


class AddWorkspaceRequest(BaseModel):
    path: str
    alias: str | None = None


@app.get("/workspaces")
async def list_workspaces():
    if not workspace_manager:
        raise HTTPException(status_code=503, detail="Workspace manager not ready")
    return {"workspaces": workspace_manager.list_all()}


@app.post("/workspaces")
async def add_workspace(request: AddWorkspaceRequest):
    if not workspace_manager:
        raise HTTPException(status_code=503, detail="Workspace manager not ready")
    try:
        ws = workspace_manager.add_workspace(request.path, alias=request.alias)
        return ws.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/workspaces/{alias}")
async def remove_workspace(alias: str):
    if not workspace_manager:
        raise HTTPException(status_code=503, detail="Workspace manager not ready")
    if workspace_manager.remove_workspace(alias):
        return {"removed": alias}
    raise HTTPException(status_code=404, detail=f"Workspace '{alias}' not found")


@app.get("/workspaces/{alias}/files")
async def list_workspace_files(alias: str):
    if not workspace_manager:
        raise HTTPException(status_code=503, detail="Workspace manager not ready")
    ws = workspace_manager.workspaces.get(alias)
    if not ws:
        raise HTTPException(status_code=404, detail=f"Workspace '{alias}' not found")
    return {"files": ws.list_files()}


@app.get("/workspaces/{alias}/read")
async def read_workspace_file(alias: str, path: str):
    if not workspace_manager:
        raise HTTPException(status_code=503, detail="Workspace manager not ready")
    content = workspace_manager.read_file(alias, path)
    if content is None:
        raise HTTPException(status_code=404, detail="File not found")
    return {"content": content, "path": path, "workspace": alias}


@app.get("/workspaces/{alias}/instructions")
async def get_workspace_instructions(alias: str):
    if not workspace_manager:
        raise HTTPException(status_code=503, detail="Workspace manager not ready")
    ws = workspace_manager.workspaces.get(alias)
    if not ws:
        raise HTTPException(status_code=404, detail=f"Workspace '{alias}' not found")
    return {
        "workspace": alias,
        "has_instructions": ws.instructions is not None,
        "instructions": ws.instructions,
    }


@app.get("/workspaces/search")
async def search_workspaces(q: str):
    if not workspace_manager:
        raise HTTPException(status_code=503, detail="Workspace manager not ready")
    results = workspace_manager.search_all(q)
    return {"results": results}
