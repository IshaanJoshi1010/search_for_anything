from fastapi import APIRouter, Depends
from api.models import HealthResponse, StatsResponse
from stores import get_store
from auth import get_uid
from config import settings

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health():
    """Check that the server and storage backend are operational."""
    store = get_store()
    ok = await store.health_check()
    return HealthResponse(
        status="ok",
        chroma="connected" if ok else "error",
        backend=settings.storage_backend,
    )


@router.get("/stats", response_model=StatsResponse)
async def stats(uid: str = Depends(get_uid)):
    """Return total count and breakdown by file type."""
    store = get_store()
    data = await store.stats(uid)
    return StatsResponse(total_memories=data["total"], by_type=data["by_type"])
