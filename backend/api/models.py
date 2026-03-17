from pydantic import BaseModel
from typing import List, Optional


class IngestRequest(BaseModel):
    file_path: str


class IngestResponse(BaseModel):
    id: str
    status: str
    file_name: str


class MemoryResult(BaseModel):
    id: str
    file_name: str
    file_path: str
    file_type: str
    thumbnail_path: Optional[str] = None
    similarity: float
    snippet: str
    created_at: str
    modified_at: str
    file_size: int


class SearchResponse(BaseModel):
    results: List[MemoryResult]
    total: int
    query: str


class DeleteResponse(BaseModel):
    id: str
    status: str


class HealthResponse(BaseModel):
    status: str
    chroma: str
    backend: str = "local"


class StatsResponse(BaseModel):
    total_memories: int
    by_type: dict
