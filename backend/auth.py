"""Request authentication — Firebase in cloud mode, no-op in local mode."""
import logging
from typing import Optional

from fastapi import Header, HTTPException
from config import settings

logger = logging.getLogger(__name__)

LOCAL_UID = "local"


async def get_uid(authorization: Optional[str] = Header(None)) -> str:
    """FastAPI dependency that returns the current user's uid."""
    if settings.storage_backend != "firestore":
        return settings.firebase_uid or LOCAL_UID

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    token = authorization[7:]
    try:
        import firebase_admin.auth as fb_auth
        decoded = fb_auth.verify_id_token(token)
        return decoded["uid"]
    except Exception as e:
        logger.warning("Token verification failed: %s", e)
        raise HTTPException(status_code=401, detail="Invalid or expired token")
