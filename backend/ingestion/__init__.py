"""
Ingestion module: document loaders, chunking, metadata attachment, and ingestion pipeline.
"""
from backend.ingestion.chunker import get_chunker
from backend.ingestion.ingest import ingest_directory, ingest_file
from backend.ingestion.loaders import load_document
from backend.ingestion.metadata import attach_metadata

__all__ = [
    "load_document",
    "get_chunker",
    "attach_metadata",
    "ingest_file",
    "ingest_directory",
]
