from fastapi import APIRouter, HTTPException, Depends
from pathlib import Path

from api.models import IngestRequest, IngestResponse
from stores import get_store
from auth import get_uid
from embeddings.pipeline import process_file
from config import settings

router = APIRouter()


@router.post("/ingest", response_model=IngestResponse)
async def ingest(request: IngestRequest, uid: str = Depends(get_uid)):
    """Embed and store a file in the memory database."""
    file_path = request.file_path

    if not Path(file_path).exists():
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

    ext = Path(file_path).suffix.lower()
    if ext not in settings.supported_extensions:
        raise HTTPException(status_code=422, detail=f"Unsupported file type: {ext}")

    try:
        result = await process_file(file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    store = get_store()
    await store.upsert(uid, result)

    return IngestResponse(
        id=result["id"],
        status="ingested",
        file_name=result["metadata"]["file_name"],
    )
