"""Persistent memory store using ChromaDB for vector search."""

from pathlib import Path
from typing import Any

import chromadb
import structlog

from config.settings import settings

logger = structlog.get_logger()


class MemoryStore:
    """Persistent vector memory store for conversation history and learned context."""

    def __init__(self, persist_dir: Path | None = None):
        self.persist_dir = persist_dir or settings.memory_dir
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        self.collection = self.client.get_or_create_collection(
            name="jim_memory",
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("memory.initialized", path=str(self.persist_dir))

    async def store(self, text: str, metadata: dict[str, Any] | None = None) -> str:
        """Store a memory entry and return its ID."""
        import uuid
        from datetime import datetime

        doc_id = str(uuid.uuid4())
        meta = metadata or {}
        meta["timestamp"] = datetime.now().isoformat()

        self.collection.add(
            documents=[text],
            metadatas=[meta],
            ids=[doc_id],
        )

        logger.info("memory.stored", id=doc_id, text_len=len(text))
        return doc_id

    async def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Search memory for relevant entries."""
        if self.collection.count() == 0:
            return []

        results = self.collection.query(
            query_texts=[query],
            n_results=min(top_k, self.collection.count()),
        )

        memories = []
        if results["documents"]:
            for i, doc in enumerate(results["documents"][0]):
                memories.append({
                    "content": doc,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                    "distance": results["distances"][0][i] if results["distances"] else 0,
                })

        logger.info("memory.searched", query_len=len(query), results=len(memories))
        return memories

    async def get_recent(self, limit: int = 20) -> list[dict[str, Any]]:
        """Get recent memory entries."""
        results = self.collection.get(
            limit=limit,
            include=["documents", "metadatas"],
        )

        entries = []
        if results["documents"]:
            for i, doc in enumerate(results["documents"]):
                entries.append({
                    "content": doc,
                    "metadata": results["metadatas"][i] if results["metadatas"] else {},
                })

        return entries

    async def clear(self):
        """Clear all memories (use with caution)."""
        self.client.delete_collection("jim_memory")
        self.collection = self.client.get_or_create_collection(
            name="jim_memory",
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("memory.cleared")
