"""Firestore vector search implementation of MemoryStore (cloud mode)."""
import logging
from typing import List, Optional

from google.cloud import firestore
from google.cloud.firestore_v1.async_client import AsyncClient
from google.cloud.firestore_v1.vector import Vector
from google.cloud.firestore_v1.base_vector_query import DistanceMeasure

from store import MemoryStore

logger = logging.getLogger(__name__)


class FirestoreStore(MemoryStore):

    def __init__(self, project_id: str, credentials_path: Optional[str] = None):
        kwargs = {}
        if project_id:
            kwargs["project"] = project_id
        if credentials_path:
            from google.oauth2 import service_account
            kwargs["credentials"] = service_account.Credentials.from_service_account_file(
                credentials_path
            )
        self.db = AsyncClient(**kwargs)

    def _col(self, uid: str):
        return self.db.collection("users").document(uid).collection("memories")

    def _stats_ref(self, uid: str):
        return self.db.collection("users").document(uid).collection("_meta").document("stats")

    async def upsert(self, uid: str, memory: dict) -> None:
        col = self._col(uid)
        doc_ref = col.document(memory["id"])

        # Check if new (for stats tracking)
        existing = await doc_ref.get()
        is_new = not existing.exists
        old_type = (existing.to_dict() or {}).get("file_type") if not is_new else None

        data = dict(memory["metadata"])
        data["document"] = memory["document"]
        data["embedding"] = Vector(memory["embedding"])
        await doc_ref.set(data)

        # Update stats counter
        file_type = memory["metadata"].get("file_type", "unknown")
        type_key = "t_" + file_type.lstrip(".")
        updates: dict = {}
        if is_new:
            updates["total"] = firestore.Increment(1)
            updates[type_key] = firestore.Increment(1)
        elif old_type and old_type != file_type:
            updates["t_" + old_type.lstrip(".")] = firestore.Increment(-1)
            updates[type_key] = firestore.Increment(1)
        if updates:
            await self._stats_ref(uid).set(updates, merge=True)

    async def search(
        self,
        uid: str,
        query_embedding: List[float],
        limit: int,
        file_types: Optional[List[str]] = None,
    ) -> List[dict]:
        col = self._col(uid)
        fetch_limit = limit * 3 if file_types else limit

        try:
            vector_query = col.find_nearest(
                vector_field="embedding",
                query_vector=Vector(query_embedding),
                distance_measure=DistanceMeasure.COSINE,
                limit=fetch_limit,
                distance_result_field="vector_distance",
            )
            docs = await vector_query.get()
        except Exception as e:
            logger.error("Firestore vector search failed: %s", e)
            return []

        results = []
        for doc in docs:
            data = doc.to_dict()
            if not data:
                continue
            if file_types and data.get("file_type") not in file_types:
                continue

            distance = float(data.pop("vector_distance", 1.0))
            data.pop("embedding", None)
            document = data.pop("document", "")
            similarity = max(0.0, 1.0 - distance)

            results.append({
                "id": doc.id,
                "similarity": round(similarity, 4),
                "metadata": data,
                "document": document,
            })

            if len(results) >= limit:
                break

        return results

    async def delete(self, uid: str, memory_id: str) -> bool:
        col = self._col(uid)
        doc_ref = col.document(memory_id)
        doc = await doc_ref.get()
        if not doc.exists:
            return False

        file_type = (doc.to_dict() or {}).get("file_type", "unknown")
        type_key = "t_" + file_type.lstrip(".")
        await doc_ref.delete()
        await self._stats_ref(uid).set({
            "total": firestore.Increment(-1),
            type_key: firestore.Increment(-1),
        }, merge=True)
        return True

    async def stats(self, uid: str) -> dict:
        doc = await self._stats_ref(uid).get()
        if not doc.exists:
            return {"total": 0, "by_type": {}}
        data = doc.to_dict() or {}
        total = data.get("total", 0)
        by_type = {
            "." + k[2:]: v
            for k, v in data.items()
            if k.startswith("t_") and isinstance(v, (int, float))
        }
        return {"total": total, "by_type": by_type}

    async def get_by_hash(self, uid: str, file_hash: str) -> Optional[str]:
        col = self._col(uid)
        try:
            docs = await col.where("original_hash", "==", file_hash).limit(1).get()
            if docs:
                return (docs[0].to_dict() or {}).get("original_hash")
        except Exception as e:
            logger.debug("get_by_hash error: %s", e)
        return None

    async def get_ids_by_path(self, uid: str, file_path: str) -> List[str]:
        col = self._col(uid)
        try:
            docs = await col.where("file_path", "==", file_path).get()
            return [d.id for d in docs]
        except Exception as e:
            logger.debug("get_ids_by_path error: %s", e)
            return []

    async def health_check(self) -> bool:
        try:
            await self.db.collection("_health").document("ping").get()
            return True
        except Exception:
            return False
