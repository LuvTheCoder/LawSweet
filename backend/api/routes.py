"""
routes.py — FastAPI route definitions.
"""
from fastapi import APIRouter, HTTPException

from backend.api.services import analyze_service, ingest_service, retrieve_service
from backend.core.config import settings
from backend.core.schemas import (
    AnalyzeRequest, AnalyzeResponse, IngestRequest, IngestResponse,
    RetrievalResponse, RetrieveRequest,
)
from backend.retrieval import get_vector_store

router = APIRouter()


@router.post("/ingest", response_model=IngestResponse, tags=["ingestion"])
async def ingest(request: IngestRequest) -> IngestResponse:
    try:
        return ingest_service(request.path, request.doc_type.value, request.recursive)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/retrieve", response_model=RetrievalResponse, tags=["retrieval"])
async def retrieve_endpoint(request: RetrieveRequest) -> RetrievalResponse:
    try:
        return retrieve_service(request.case_graph)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/analyze", response_model=AnalyzeResponse, tags=["analysis"])
async def analyze_endpoint(request: AnalyzeRequest) -> AnalyzeResponse:
    try:
        return analyze_service(request.case_graph, request.include_retrieval_summary)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/collections", tags=["infra"])
async def collection_stats() -> dict:
    store = get_vector_store()
    return {
        "statutes": store.collection_count(settings.qdrant_statutes_collection),
        "precedents": store.collection_count(settings.qdrant_precedents_collection),
    }
