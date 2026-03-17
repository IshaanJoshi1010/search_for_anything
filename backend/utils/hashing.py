import hashlib
from pathlib import Path


def file_content_hash(file_path: str) -> str:
    """MD5 hash of file contents for deduplication."""
    h = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def memory_id(file_path: str, modified_at: str) -> str:
    """Stable ID for a specific version of a file."""
    return hashlib.md5(f"{file_path}:{modified_at}".encode()).hexdigest()
