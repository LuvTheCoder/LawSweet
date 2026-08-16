"""
evaluation.py — Retrieval quality metrics.
"""
from typing import Any, Callable
from backend.core.logger import get_logger

log = get_logger(__name__)


def precision_at_k(relevant: list[str], retrieved: list[str], k: int) -> float:
    top_k = retrieved[:k]
    hits = sum(1 for r in top_k if r in relevant)
    return hits / k if k > 0 else 0.0


def recall_at_k(relevant: list[str], retrieved: list[str], k: int) -> float:
    if not relevant:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for r in top_k if r in relevant)
    return hits / len(relevant)


def mrr(relevant: list[str], retrieved: list[str]) -> float:
    for i, r in enumerate(retrieved, 1):
        if r in relevant:
            return 1.0 / i
    return 0.0


def hit_rate_at_k(queries_with_relevant: list[dict[str, Any]], retrieval_fn: Callable, k: int) -> float:
    """queries_with_relevant: list of {query: str, relevant_ids: list[str]}"""
    hits = 0
    for item in queries_with_relevant:
        results = retrieval_fn(item["query"])
        retrieved_ids = [r["chunk_id"] for r in results[:k]]
        if any(rid in item["relevant_ids"] for rid in retrieved_ids):
            hits += 1
    return hits / len(queries_with_relevant) if queries_with_relevant else 0.0


def groundedness_score(llm_output: dict[str, Any], retrieved_chunks: list[dict[str, Any]]) -> float:
    valid_ids = {c.get("chunk_id", "") for c in retrieved_chunks}
    cited = set(llm_output.get("source_chunk_ids", []))
    if not cited:
        return 0.0
    return len(cited & valid_ids) / len(cited)


def citation_accuracy(llm_output: dict[str, Any], corpus_chunk_ids: set[str]) -> float:
    cited = set(llm_output.get("source_chunk_ids", []))
    if not cited:
        return 1.0
    valid = sum(1 for cid in cited if cid in corpus_chunk_ids)
    return valid / len(cited)


def run_full_evaluation(
    test_cases: list[dict[str, Any]],
    retrieval_fn: Callable,
    k: int = 5,
) -> dict[str, float]:
    p_scores, r_scores, mrr_scores = [], [], []
    for tc in test_cases:
        retrieved = [r["chunk_id"] for r in retrieval_fn(tc["query"])[:k]]
        relevant = tc["relevant_ids"]
        p_scores.append(precision_at_k(relevant, retrieved, k))
        r_scores.append(recall_at_k(relevant, retrieved, k))
        mrr_scores.append(mrr(relevant, retrieved))

    results = {
        f"precision@{k}": round(sum(p_scores) / len(p_scores), 4) if p_scores else 0.0,
        f"recall@{k}": round(sum(r_scores) / len(r_scores), 4) if r_scores else 0.0,
        "mrr": round(sum(mrr_scores) / len(mrr_scores), 4) if mrr_scores else 0.0,
        f"hit_rate@{k}": hit_rate_at_k(test_cases, retrieval_fn, k),
    }
    log.info("Evaluation results: %s", results)
    return results
