from fastapi import APIRouter, HTTPException, Depends
from api.models import DeleteResponse
from stores import get_store
from auth import get_uid

router = APIRouter()


@router.delete("/memory/{memory_id}", response_model=DeleteResponse)
async def delete_memory(memory_id: str, uid: str = Depends(get_uid)):
    """Remove a memory from the database by ID."""
    store = get_store()
    deleted = await store.delete(uid, memory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Memory not found: {memory_id}")
    return DeleteResponse(id=memory_id, status="deleted")
