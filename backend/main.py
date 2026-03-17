import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from api.routes import search, ingest, memory, system
from ingestion.watcher import start_watcher
from ingestion.queue import process_queue

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize Firebase Admin SDK in cloud mode
if settings.storage_backend == "firestore":
    import firebase_admin
    from firebase_admin import credentials as fb_creds

    if not firebase_admin._apps:
        if settings.firebase_credentials:
            cred = fb_creds.Certificate(settings.firebase_credentials)
        else:
            cred = fb_creds.ApplicationDefault()
        firebase_admin.initialize_app(cred, {"projectId": settings.gcp_project})
        logger.info("Firebase Admin initialized (project: %s)", settings.gcp_project)

event_queue: asyncio.Queue = asyncio.Queue(maxsize=500)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Search Memory backend on %s:%s", settings.api_host, settings.api_port)
    logger.info("Storage backend: %s", settings.storage_backend)

    worker_task = asyncio.create_task(process_queue(event_queue))
    observer = start_watcher(event_queue)

    yield

    logger.info("Shutting down...")
    observer.stop()
    observer.join()
    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Search Memory API",
    description="Semantic search across your local files using Gemini embeddings",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "https://*.web.app",
        "https://*.firebaseapp.com",
    ],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(search.router)
app.include_router(ingest.router)
app.include_router(memory.router)
app.include_router(system.router)
