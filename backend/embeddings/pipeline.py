"""End-to-end pipeline: file path → (text_repr, embedding, thumbnail_path, metadata)."""
import os
from datetime import datetime
from pathlib import Path

from config import settings
from embeddings.client import embed_text
from ingestion.preprocessor import extract_text_representation
from ingestion.thumbnail import generate_thumbnail
from utils.hashing import file_content_hash, memory_id


async def process_file(file_path: str) -> dict:
    """
    Process a single file for storage in ChromaDB.

    Returns a dict ready for collection.upsert():
    {
        "id": str,
        "document": str,
        "embedding": list[float],
        "metadata": dict,
    }
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    stat = path.stat()
    modified_at = datetime.fromtimestamp(stat.st_mtime).isoformat()
    created_at = datetime.fromtimestamp(stat.st_ctime).isoformat()
    file_size = stat.st_size
    original_hash = file_content_hash(file_path)
    mid = memory_id(file_path, modified_at)

    # Extract text representation (may call Gemini for vision/audio)
    text = await extract_text_representation(file_path)

    # Generate embedding
    embedding = await embed_text(text)

    # Generate thumbnail (best-effort)
    thumb_path = generate_thumbnail(file_path, mid) or ""

    metadata = {
        "file_path": str(path.resolve()),
        "file_name": path.name,
        "file_type": path.suffix.lower(),
        "created_at": created_at,
        "modified_at": modified_at,
        "thumbnail_path": thumb_path,
        "file_size": file_size,
        "original_hash": original_hash,
    }

    return {
        "id": mid,
        "document": text,
        "embedding": embedding,
        "metadata": metadata,
    }
