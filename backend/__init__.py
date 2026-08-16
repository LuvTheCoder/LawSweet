"""
backend — NyayaFlow Legal Knowledge Layer package.

Re-exports for backward compatibility:
All core schemas, settings, logger, ingestion, retrieval, and agent APIs.
"""
from backend.core import (
    settings,
    get_logger,
    configure_root_logger,
)
from backend.core.schemas import *
from backend.ingestion import (
    load_document,
    get_chunker,
    attach_metadata,
    ingest_file,
    ingest_directory,
)
from backend.retrieval import (
    get_embedding_model,
    get_vector_store,
    rerank_precedents,
    retrieve,
    retrieve_statutes,
    retrieve_precedents,
    build_context,
)
from backend.agent import (
    get_llm_client,
    build_full_prompt,
    verify,
    analyze,
)
