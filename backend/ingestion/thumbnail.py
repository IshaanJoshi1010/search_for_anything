"""Thumbnail generation for all supported file types."""
import logging
import tempfile
from pathlib import Path
from typing import Optional

import cv2
import fitz  # PyMuPDF
from PIL import Image

from config import settings

logger = logging.getLogger(__name__)
THUMB_SIZE = (256, 256)


def _ensure_thumbnail_dir():
    Path(settings.thumbnail_path).mkdir(parents=True, exist_ok=True)


def generate_thumbnail(file_path: str, memory_id: str) -> Optional[str]:
    """Generate a 256x256 thumbnail. Returns thumbnail path or None on failure."""
    _ensure_thumbnail_dir()
    ext = Path(file_path).suffix.lower()
    thumb_path = Path(settings.thumbnail_path) / f"{memory_id}.jpg"

    try:
        if ext in {".jpg", ".jpeg", ".png", ".gif"}:
            _thumbnail_image(file_path, thumb_path)
        elif ext in {".mp4", ".mov"}:
            success = _thumbnail_video(file_path, thumb_path)
            if not success:
                logger.debug("No frame extracted from video: %s", file_path)
                return None
        elif ext == ".pdf":
            _thumbnail_pdf(file_path, thumb_path)
        else:
            return None

        return str(thumb_path)

    except Exception as e:
        logger.warning("Thumbnail generation failed for %s: %s", file_path, e)
        return None


def _thumbnail_image(src: str, dest: Path):
    img = Image.open(src).convert("RGB")
    img.thumbnail(THUMB_SIZE, Image.LANCZOS)
    img.save(dest, "JPEG", quality=85)


def _thumbnail_video(src: str, dest: Path) -> bool:
    """Returns True if a thumbnail was saved, False otherwise."""
    cap = cv2.VideoCapture(src)
    total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(total * 0.1))
    ret, frame = cap.read()
    cap.release()

    if not ret:
        return False

    img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    img.thumbnail(THUMB_SIZE, Image.LANCZOS)
    img.save(dest, "JPEG", quality=85)
    return True


def _thumbnail_pdf(src: str, dest: Path):
    doc = fitz.open(src)
    page = doc[0]
    pix = page.get_pixmap(matrix=fitz.Matrix(0.5, 0.5))
    doc.close()
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp_path = tmp.name
        pix.save(tmp_path)
        _thumbnail_image(tmp_path, dest)
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)
