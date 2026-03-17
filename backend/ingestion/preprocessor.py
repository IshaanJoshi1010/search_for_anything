"""Per-modality text extraction for embedding."""
import logging
import tempfile
from pathlib import Path

import fitz  # PyMuPDF
import cv2

from embeddings.client import describe_image, transcribe_audio, describe_video_frame

logger = logging.getLogger(__name__)

TEXT_EXTENSIONS = {".txt", ".md"}
PDF_EXTENSIONS = {".pdf"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif"}
VIDEO_EXTENSIONS = {".mp4", ".mov"}
AUDIO_EXTENSIONS = {".m4a", ".mp3", ".wav"}

MAX_TEXT_CHARS = 8000


def extract_text_file(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()[:MAX_TEXT_CHARS]


def extract_pdf_text(file_path: str) -> str:
    try:
        doc = fitz.open(file_path)
        parts = []
        for page in doc:
            parts.append(page.get_text())
        doc.close()
        text = "\n".join(parts).strip()
        if not text:
            return f"PDF document: {Path(file_path).name}"
        return text[:MAX_TEXT_CHARS]
    except Exception as e:
        logger.warning("Failed to extract PDF text from %s: %s", file_path, e)
        return f"PDF document: {Path(file_path).name}"


async def extract_image_description(file_path: str) -> str:
    return await describe_image(file_path)


async def extract_video_description(file_path: str) -> str:
    """Extract a keyframe at 10% duration and describe it."""
    cap = cv2.VideoCapture(file_path)
    total_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    target_frame = int(total_frames * 0.1)
    cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
    ret, frame = cap.read()
    cap.release()

    if not ret:
        logger.warning("Could not extract frame from video: %s", file_path)
        return f"Video file: {Path(file_path).name}"

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp_path = tmp.name
        cv2.imwrite(tmp_path, frame)
        description = await describe_video_frame(tmp_path)
        return f"Video content: {description}"
    except Exception as e:
        logger.warning("Failed to describe video frame for %s: %s", file_path, e)
        return f"Video file: {Path(file_path).name}"
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)


async def extract_audio_transcript(file_path: str) -> str:
    return await transcribe_audio(file_path)


async def extract_text_representation(file_path: str) -> str:
    """Route a file to the appropriate text extractor."""
    ext = Path(file_path).suffix.lower()

    if ext in TEXT_EXTENSIONS:
        return extract_text_file(file_path)
    elif ext in PDF_EXTENSIONS:
        return extract_pdf_text(file_path)
    elif ext in IMAGE_EXTENSIONS:
        return await extract_image_description(file_path)
    elif ext in VIDEO_EXTENSIONS:
        return await extract_video_description(file_path)
    elif ext in AUDIO_EXTENSIONS:
        return await extract_audio_transcript(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
