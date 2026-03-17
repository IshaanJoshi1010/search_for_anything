"""Async worker that drains the file system event queue."""
import asyncio
import logging
from pathlib import Path

from stores import get_store
from embeddings.pipeline import process_file
from utils.hashing import file_content_hash
from config import settings

logger = logging.getLogger(__name__)

INGEST_COOLDOWN = 2.0
_SKIP_MODIFY_EXTENSIONS = {".mp4", ".mov", ".m4a", ".mp3", ".wav", ".pdf", ".png", ".jpg", ".jpeg", ".gif"}


def _get_uid() -> str:
    return settings.firebase_uid or "local"


async def _ingest(file_path: str):
    if not Path(file_path).exists():
        return

    store = get_store()
    uid = _get_uid()

    try:
        current_hash = file_content_hash(file_path)
        stored_hash = await store.get_by_hash(uid, current_hash)
        if stored_hash and stored_hash == current_hash:
            logger.debug("Skipping unchanged file: %s", file_path)
            return
    except Exception as e:
        logger.debug("Dedup check failed (proceeding with ingest): %s", e)

    try:
        result = await process_file(file_path)
        await store.upsert(uid, result)
        logger.info("Ingested: %s", file_path)
    except Exception as e:
        logger.error("Failed to ingest %s: %s", file_path, e)


async def _delete(file_path: str):
    store = get_store()
    uid = _get_uid()
    try:
        resolved = str(Path(file_path).resolve())
        ids = await store.get_ids_by_path(uid, resolved)
        for mid in ids:
            await store.delete(uid, mid)
        if ids:
            logger.info("Deleted from memory: %s", file_path)
    except Exception as e:
        logger.error("Failed to delete %s: %s", file_path, e)


async def process_queue(event_queue: asyncio.Queue):
    logger.info("Event queue worker started")
    while True:
        try:
            action, file_path = await event_queue.get()

            if action == "ingest":
                await asyncio.sleep(INGEST_COOLDOWN)
                await _ingest(file_path)
            elif action == "delete":
                await _delete(file_path)

            event_queue.task_done()

        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error("Queue worker error: %s", e)
