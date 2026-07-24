"""
main.py — FastAPI application entrypoint for NyayaFlow Legal Knowledge Layer.
"""
from contextlib import asynccontextmanager
from typing import AsyncIterator
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import settings
from backend.logger import configure_root_logger, get_logger

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_root_logger()
    log.info("NyayaFlow Legal Knowledge Layer starting up...")
    # Pre-load singletons at startup (avoids cold-start on first request)
    from backend.embeddings import get_embedding_model
    from backend.vectorstore import get_vector_store
    from backend.llm_client import get_llm_client
    get_vector_store()
    get_embedding_model()
    get_llm_client()
    log.info("All services initialised.")
    yield
    log.info("NyayaFlow shutting down.")


app = FastAPI(
    title="NyayaFlow — Legal Knowledge Layer",
    description="RAG-powered statute and precedent retrieval for judicial case triage.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

from backend.routes import router
app.include_router(router, prefix="/api/v1")


@app.get("/health", tags=["infra"])
async def health() -> dict:
    from backend.llm_client import get_llm_client
    from backend.vectorstore import get_vector_store
    store = get_vector_store()
    return {
        "status": "ok",
        "model": settings.ollama_model,
        "ollama_available": get_llm_client().is_available(),
        "statutes_count": store.collection_count(settings.qdrant_statutes_collection),
        "precedents_count": store.collection_count(settings.qdrant_precedents_collection),
    }
