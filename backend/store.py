"""Abstract interface for memory storage backends."""
from abc import ABC, abstractmethod
from typing import List, Optional


class MemoryStore(ABC):

    @abstractmethod
    async def upsert(self, uid: str, memory: dict) -> None:
        """Store or update a memory record."""
        ...

    @abstractmethod
    async def search(
        self,
        uid: str,
        query_embedding: List[float],
        limit: int,
        file_types: Optional[List[str]] = None,
    ) -> List[dict]:
        """Semantic search. Returns list of {id, similarity, metadata, document}."""
        ...

    @abstractmethod
    async def delete(self, uid: str, memory_id: str) -> bool:
        """Delete a memory by id. Returns True if found and deleted."""
        ...

    @abstractmethod
    async def stats(self, uid: str) -> dict:
        """Return {total: int, by_type: dict}."""
        ...

    @abstractmethod
    async def get_by_hash(self, uid: str, file_hash: str) -> Optional[str]:
        """Return stored original_hash for the given hash, or None if not found."""
        ...

    @abstractmethod
    async def get_ids_by_path(self, uid: str, file_path: str) -> List[str]:
        """Return list of memory IDs for the given file path."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if backend is reachable."""
        ...
