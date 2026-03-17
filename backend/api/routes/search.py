from fastapi import APIRouter, Query, Depends
from typing import List, Optional

from api.models import SearchResponse, MemoryResult
from stores import get_store
from auth import get_uid
from embeddings.client import embed_text

router = APIRouter()


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str,
    limit: int = Query(default=10, ge=1, le=50),
    file_types: Optional[List[str]] = Query(default=None),
    uid: str = Depends(get_uid),
):
    """Semantic search across all embedded memories."""
    query_embedding = await embed_text(q, task_type="RETRIEVAL_QUERY")
    store = get_store()
    raw = await store.search(uid, query_embedding, limit, file_types)

    results = [
        MemoryResult(
            id=r["id"],
            file_name=r["metadata"].get("file_name", ""),
            file_path=r["metadata"].get("file_path", ""),
            file_type=r["metadata"].get("file_type", ""),
            thumbnail_path=r["metadata"].get("thumbnail_path") or None,
            similarity=r["similarity"],
            snippet=r["document"][:300] if r.get("document") else "",
            created_at=r["metadata"].get("created_at", ""),
            modified_at=r["metadata"].get("modified_at", ""),
            file_size=int(r["metadata"].get("file_size", 0)),
        )
        for r in raw
    ]

    return SearchResponse(results=results, total=len(results), query=q)
