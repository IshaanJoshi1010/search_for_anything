import asyncio
import logging
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from config import settings

logger = logging.getLogger(__name__)

_client = genai.Client(api_key=settings.gemini_api_key)

TEXT_EMBED_MODEL = "text-embedding-004"
VISION_MODEL = "gemini-1.5-flash"
MAX_TEXT_CHARS = 8000
GEMINI_TIMEOUT = 60  # seconds

_retry = retry(
    stop=stop_after_attempt(settings.max_retries),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)


@_retry
async def embed_text(text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list:
    """Embed a text string using text-embedding-004."""
    loop = asyncio.get_event_loop()
    result = await asyncio.wait_for(
        loop.run_in_executor(
            None,
            lambda: _client.models.embed_content(
                model=TEXT_EMBED_MODEL,
                contents=text[:MAX_TEXT_CHARS],
                config=types.EmbedContentConfig(task_type=task_type),
            ),
        ),
        timeout=GEMINI_TIMEOUT,
    )
    return result.embeddings[0].values


@_retry
async def describe_image(image_path: str) -> str:
    """Get a detailed description of an image using Gemini Vision."""
    loop = asyncio.get_event_loop()

    def _describe():
        uploaded = _client.files.upload(file=image_path)
        try:
            response = _client.models.generate_content(
                model=VISION_MODEL,
                contents=[
                    "Describe this image in rich detail for semantic search. "
                    "Include colors, objects, people, scenes, text, and mood:",
                    uploaded,
                ],
            )
            return response.text
        finally:
            try:
                _client.files.delete(name=uploaded.name)
            except Exception as e:
                logger.debug("Could not delete uploaded file: %s", e)

    return await asyncio.wait_for(
        loop.run_in_executor(None, _describe),
        timeout=GEMINI_TIMEOUT,
    )


@_retry
async def transcribe_audio(audio_path: str) -> str:
    """Transcribe audio using Gemini."""
    loop = asyncio.get_event_loop()

    def _transcribe():
        uploaded = _client.files.upload(file=audio_path)
        try:
            response = _client.models.generate_content(
                model=VISION_MODEL,
                contents=[
                    "Transcribe this audio accurately. Include any notable sounds or context:",
                    uploaded,
                ],
            )
            return response.text
        finally:
            try:
                _client.files.delete(name=uploaded.name)
            except Exception as e:
                logger.debug("Could not delete uploaded file: %s", e)

    return await asyncio.wait_for(
        loop.run_in_executor(None, _transcribe),
        timeout=GEMINI_TIMEOUT,
    )


@_retry
async def describe_video_frame(frame_path: str) -> str:
    """Get a description of a video keyframe."""
    loop = asyncio.get_event_loop()

    def _describe():
        uploaded = _client.files.upload(file=frame_path)
        try:
            response = _client.models.generate_content(
                model=VISION_MODEL,
                contents=[
                    "This is a keyframe from a video. Describe what's happening "
                    "in detail for semantic search:",
                    uploaded,
                ],
            )
            return response.text
        finally:
            try:
                _client.files.delete(name=uploaded.name)
            except Exception as e:
                logger.debug("Could not delete uploaded file: %s", e)

    return await asyncio.wait_for(
        loop.run_in_executor(None, _describe),
        timeout=GEMINI_TIMEOUT,
    )
