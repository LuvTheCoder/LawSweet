"""
services.py — Business logic behind FastAPI routes.
"""
from pathlib import Path
from backend.agent import analyze
from backend.core.logger import get_logger
from backend.core.schemas import (
    AnalyzeResponse, CaseGraph, DocumentType, IngestResponse, RetrievalResponse,
)
from backend.ingestion import ingest_directory, ingest_file
from backend.retrieval import retrieve


log = get_logger(__name__)


def ingest_service(path: str, doc_type_str: str, recursive: bool = True) -> IngestResponse:
    doc_type = DocumentType(doc_type_str)
    p = Path(path)
    if p.is_dir():
        result = ingest_directory(p, doc_type, recursive)
    else:
        result = ingest_file(p, doc_type)
    errs = result.get("errors", [])
    if not isinstance(errs, list):
        errs = [str(errs)] if errs else []
    return IngestResponse(
        chunks_ingested=result.get("chunks_ingested", 0),
        chunks_skipped=result.get("chunks_skipped", 0),
        files_processed=result.get("files_processed", 1),
        errors=errs,
    )


def retrieve_service(case_graph: CaseGraph) -> RetrievalResponse:
    return retrieve(case_graph)


def analyze_service(case_graph: CaseGraph, include_retrieval_summary: bool = False) -> AnalyzeResponse:
    verification = analyze(case_graph)
    retrieval_summary = None
    if include_retrieval_summary:
        from backend.retrieval import retrieve as do_retrieve
        retrieval_summary = do_retrieve(case_graph)
    return AnalyzeResponse(verification=verification, retrieval_summary=retrieval_summary)
