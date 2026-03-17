from pydantic_settings import BaseSettings
from pathlib import Path
from typing import List


class Settings(BaseSettings):
    gemini_api_key: str
    chroma_path: str = str(Path.home() / ".search_memory" / "chroma")
    thumbnail_path: str = str(Path.home() / ".search_memory" / "thumbnails")
    api_host: str = "127.0.0.1"
    api_port: int = 8765
    watch_dirs: List[str] = [
        "~/Downloads",
        "~/Documents",
        "~/Pictures",
        "~/Desktop",
        "~/Movies",
    ]
    supported_extensions: List[str] = [
        ".pdf", ".txt", ".md",
        ".png", ".jpg", ".jpeg", ".gif",
        ".mp4", ".mov",
        ".m4a", ".mp3", ".wav",
    ]
    embed_batch_size: int = 10
    max_retries: int = 3

    # Cloud / GCP settings
    storage_backend: str = "local"   # "local" | "firestore"
    gcp_project: str = ""
    firebase_uid: str = "local"      # Set to your Firebase UID in cloud mode
    firebase_credentials: str = ""   # Path to service account JSON (optional, uses ADC if empty)

    model_config = {
        "env_file": [
            ".env",
            str(Path(__file__).parent.parent / ".env"),  # repo root
        ]
    }


settings = Settings()
