"""File system watcher using watchdog."""
import asyncio
import logging
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from config import settings

logger = logging.getLogger(__name__)

# Only re-embed these on modification (cheap — text only)
_REEMBED_ON_MODIFY = {".txt", ".md"}


class MemoryEventHandler(FileSystemEventHandler):
    def __init__(self, event_queue: asyncio.Queue):
        self._queue = event_queue
        self._supported = set(settings.supported_extensions)

    def _is_supported(self, path: str) -> bool:
        return Path(path).suffix.lower() in self._supported

    def _put(self, action: str, path: str):
        try:
            self._queue.put_nowait((action, path))
        except asyncio.QueueFull:
            logger.warning("Event queue full, dropping event for %s", path)

    def on_created(self, event):
        if not event.is_directory and self._is_supported(event.src_path):
            self._put("ingest", event.src_path)

    def on_deleted(self, event):
        if not event.is_directory:
            self._put("delete", event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self._put("delete", event.src_path)
            if self._is_supported(event.dest_path):
                self._put("ingest", event.dest_path)

    def on_modified(self, event):
        # Only re-ingest cheap text files on modification.
        # Images/videos/audio/PDFs are expensive — rely on hash dedup instead.
        if not event.is_directory:
            ext = Path(event.src_path).suffix.lower()
            if ext in _REEMBED_ON_MODIFY:
                self._put("ingest", event.src_path)


def start_watcher(event_queue: asyncio.Queue) -> Observer:
    observer = Observer()
    handler = MemoryEventHandler(event_queue)

    for d in settings.watch_dirs:
        expanded = str(Path(d).expanduser())
        if Path(expanded).exists():
            observer.schedule(handler, expanded, recursive=True)
            logger.info("Watching: %s", expanded)
        else:
            logger.warning("Watch directory does not exist, skipping: %s", expanded)

    observer.start()
    return observer
