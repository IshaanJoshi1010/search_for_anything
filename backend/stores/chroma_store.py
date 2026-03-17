"""ChromaDB implementation of MemoryStore (local mode)."""
import asyncio
import logging
from typing import List, Optional

from store import MemoryStore
from database import get_collection, get_client

logger = logging.getLogger(__name__)


class ChromaStore(MemoryStore):

    async def upsert(self, uid: str, memory: dict) -> None:
        loop = asyncio.get_event_loop()

        def _do():
            col = get_collection()
            col.upsert(
                ids=[memory["id"]],
                documents=[memory["document"]],
                embeddings=[memory["embedding"]],
                metadatas=[memory["metadata"]],
            )

        await loop.run_in_executor(None, _do)

    async def search(
        self,
        uid: str,
        query_embedding: List[float],
        limit: int,
        file_types: Optional[List[str]] = None,
    ) -> List[dict]:
        loop = asyncio.get_event_loop()

        def _do():
            col = get_collection()
            where = {"file_type": {"$in": file_types}} if file_types else None
            raw = col.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where=where,
                include=["metadatas", "distances", "documents"],
            )
            results = []
            if raw["ids"] and raw["ids"][0]:
                for i, doc_id in enumerate(raw["ids"][0]):
                    meta = raw["metadatas"][0][i]
                    distance = raw["distances"][0][i]
                    similarity = max(0.0, 1.0 - distance)
                    document = raw["documents"][0][i]
                    results.append({
                        "id": doc_id,
                        "similarity": round(similarity, 4),
                        "metadata": meta,
                        "document": document,
                    })
            return results

        return await loop.run_in_executor(None, _do)

    async def delete(self, uid: str, memory_id: str) -> bool:
        loop = asyncio.get_event_loop()

        def _do():
            col = get_collection()
            existing = col.get(ids=[memory_id])
            if not existing["ids"]:
                return False
            col.delete(ids=[memory_id])
            return True

        return await loop.run_in_executor(None, _do)

    async def stats(self, uid: str) -> dict:
        loop = asyncio.get_event_loop()

        def _do():
            col = get_collection()
            total = col.count()
            all_items = col.get(include=["metadatas"])
            by_type: dict = {}
            for meta in all_items.get("metadatas") or []:
                ft = meta.get("file_type", "unknown")
                by_type[ft] = by_type.get(ft, 0) + 1
            return {"total": total, "by_type": by_type}

        return await loop.run_in_executor(None, _do)

    async def get_by_hash(self, uid: str, file_hash: str) -> Optional[str]:
        loop = asyncio.get_event_loop()

        def _do():
            col = get_collection()
            existing = col.get(
                where={"original_hash": {"$eq": file_hash}},
                include=["metadatas"],
            )
            if existing["ids"]:
                return existing["metadatas"][0].get("original_hash")
            return None

        return await loop.run_in_executor(None, _do)

    async def get_ids_by_path(self, uid: str, file_path: str) -> List[str]:
        loop = asyncio.get_event_loop()

        def _do():
            col = get_collection()
            existing = col.get(
                where={"file_path": {"$eq": file_path}},
            )
            return existing.get("ids", [])

        return await loop.run_in_executor(None, _do)

    async def health_check(self) -> bool:
        loop = asyncio.get_event_loop()

        def _do():
            get_client().heartbeat()
            return True

        try:
            return await loop.run_in_executor(None, _do)
        except Exception:
            return False
