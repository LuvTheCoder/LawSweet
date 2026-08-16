"""
ingest.py — Full ingestion pipeline orchestrator.
load_document → chunk → attach_metadata → embed → upsert_batch
"""
from pathlib import Path
from typing import Any

from backend.core.config import settings
from backend.core.logger import get_logger
from backend.core.schemas import DocumentType
from backend.ingestion.chunker import get_chunker
from backend.ingestion.loaders import load_document, SUPPORTED_EXTENSIONS
from backend.ingestion.metadata import attach_metadata
from backend.retrieval.embeddings import get_embedding_model
from backend.retrieval.vectorstore import get_vector_store

log = get_logger(__name__)

_COLLECTION_MAP = {
    DocumentType.STATUTE: settings.qdrant_statutes_collection,
    DocumentType.PRECEDENT: settings.qdrant_precedents_collection,
}


def ingest_file(path: Path, doc_type: DocumentType) -> dict[str, int]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    log.info("Ingesting %s (%s)", path.name, doc_type.value)

    text = load_document(path)
    if not text.strip():
        log.warning("%s produced empty text — skipping", path.name)
        return {"chunks_ingested": 0, "chunks_skipped": 0, "files_processed": 1, "errors": [f"{path.name}: empty"]}

    chunker = get_chunker(doc_type)
    raw_chunks = chunker.chunk(text, path)

    typed_chunks = attach_metadata(raw_chunks, doc_type, path)
    if not typed_chunks:
        return {"chunks_ingested": 0, "chunks_skipped": 0, "files_processed": 1, "errors": []}

    model = get_embedding_model()
    store = get_vector_store()
    collection = _COLLECTION_MAP[doc_type]

    texts = [c.text for c in typed_chunks]
    hashes = [c.content_hash for c in typed_chunks]
    vectors = model.encode(texts, content_hashes=hashes, show_progress=True)

    chunk_ids = [c.metadata.chunk_id for c in typed_chunks]
    payloads: list[dict[str, Any]] = []
    for c in typed_chunks:
        p = c.metadata.model_dump()
        p["text"] = c.text
        p["content_hash"] = c.content_hash
        payloads.append(p)

    store.upsert_batch(collection, chunk_ids, vectors, payloads)
    log.info("Ingested %d chunks from %s", len(typed_chunks), path.name)
    return {"chunks_ingested": len(typed_chunks), "chunks_skipped": 0, "files_processed": 1, "errors": []}


def ingest_directory(directory: Path, doc_type: DocumentType, recursive: bool = True) -> dict[str, int]:
    directory = Path(directory)
    pattern = "**/*" if recursive else "*"
    files = [f for f in directory.glob(pattern) if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS and not f.name.endswith(".json")]

    totals: dict[str, int] = {"chunks_ingested": 0, "chunks_skipped": 0, "files_processed": 0, "errors": 0}
    for f in files:
        try:
            result = ingest_file(f, doc_type)
            for k in ("chunks_ingested", "chunks_skipped", "files_processed"):
                totals[k] += result.get(k, 0)
        except Exception as exc:
            log.error("Failed to ingest %s: %s", f.name, exc)
            totals["errors"] += 1

    log.info("Directory ingest done: %s", totals)
    return totals
