"""
retrieve.py — Query generation + statute/precedent retrieval + merge.
"""
from typing import Any

from backend.core.config import settings
from backend.core.logger import get_logger
from backend.core.schemas import (
    CaseGraph, PrecedentMetadata, RetrievalResponse, RetrievalResult,
    SourceType, StatuteMetadata,
)
from backend.retrieval.embeddings import get_embedding_model
from backend.retrieval.vectorstore import get_vector_store

log = get_logger(__name__)


def generate_queries(case_graph: CaseGraph) -> list[str]:
    queries: list[str] = []

    for issue in case_graph.legal_issues:
        queries.append(issue)

    if case_graph.facts:
        fact_summary = " ".join(case_graph.facts[:3])
        queries.append(f"{case_graph.case_type.value} case: {fact_summary}")

    for act in case_graph.applicable_acts_hint:
        for issue in case_graph.legal_issues[:2]:
            queries.append(f"{act} {issue}")

    if case_graph.relief_sought:
        queries.append(f"relief remedy {case_graph.relief_sought}")

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for q in queries:
        if q not in seen:
            seen.add(q)
            unique.append(q)

    log.info("Generated %d queries from CaseGraph", len(unique))
    return unique


def _search_collection(queries: list[str], collection: str, top_k: int, filters: dict | None = None) -> list[dict[str, Any]]:
    model = get_embedding_model()
    store = get_vector_store()
    seen_ids: set[str] = set()
    all_results: list[dict[str, Any]] = []

    for q in queries:
        vec = model.encode_query(q)
        results = store.search(collection, vec, top_k=top_k, filters=filters, query_text=q)
        for r in results:
            cid = r["chunk_id"]
            if cid not in seen_ids:
                seen_ids.add(cid)
                all_results.append(r)

    # Sort by score descending, take top_k
    all_results.sort(key=lambda x: x["score"], reverse=True)
    return all_results[:top_k]


def _to_retrieval_result(raw: dict[str, Any]) -> RetrievalResult | None:
    try:
        payload = raw["payload"]
        src = payload.get("source_type", "statute")
        if src == "statute":
            meta = StatuteMetadata(**{k: v for k, v in payload.items() if k != "text"})
            source_type = SourceType.STATUTE
        else:
            meta = PrecedentMetadata(**{k: v for k, v in payload.items() if k != "text"})
            source_type = SourceType.PRECEDENT
        return RetrievalResult(
            chunk_id=raw["chunk_id"],
            score=min(float(raw["score"]), 1.0),
            source_type=source_type,
            text=raw.get("text", payload.get("text", "")),
            metadata=meta,
        )
    except Exception as exc:
        log.warning("Could not parse retrieval result: %s", exc)
        return None


def retrieve_statutes(queries: list[str], filters: dict | None = None) -> list[RetrievalResult]:
    raw = _search_collection(queries, settings.qdrant_statutes_collection, settings.retrieval_top_k_statutes, filters)
    results = [r for raw_r in raw if (r := _to_retrieval_result(raw_r)) is not None]
    log.info("Retrieved %d statute chunks", len(results))
    return results


def retrieve_precedents(queries: list[str], filters: dict | None = None) -> list[RetrievalResult]:
    raw = _search_collection(queries, settings.qdrant_precedents_collection, settings.retrieval_top_k_precedents, filters)
    results = [r for raw_r in raw if (r := _to_retrieval_result(raw_r)) is not None]
    log.info("Retrieved %d precedent chunks", len(results))
    return results


def retrieve(case_graph: CaseGraph) -> RetrievalResponse:
    queries = generate_queries(case_graph)

    # Build soft filters from case hints
    statute_filter = None
    if case_graph.applicable_acts_hint:
        # Filter is optional; don't hard-filter to avoid zero results
        pass

    statutes = retrieve_statutes(queries, statute_filter)
    precedents = retrieve_precedents(queries)

    return RetrievalResponse(
        case_id=case_graph.case_id,
        statutes=statutes,
        precedents=precedents,
        queries_used=queries,
    )
