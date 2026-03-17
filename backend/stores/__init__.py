from store import MemoryStore
from config import settings
from typing import Optional

_store: Optional[MemoryStore] = None


def get_store() -> MemoryStore:
    global _store
    if _store is None:
        if settings.storage_backend == "firestore":
            from stores.firestore_store import FirestoreStore
            _store = FirestoreStore(
                settings.gcp_project,
                settings.firebase_credentials or None,
            )
        else:
            from stores.chroma_store import ChromaStore
            _store = ChromaStore()
    return _store
