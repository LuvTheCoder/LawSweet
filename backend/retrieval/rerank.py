"""
rerank.py — Authority-aware precedent reranking.

Formula (weights from settings):
  score = w_sim   * cosine_similarity
        + w_auth  * authority_score(court)
        + w_issue * issue_match(case_issues, precedent_issues)
        + w_rec   * recency_score(year)
        + w_sec   * section_overlap(case_sections, precedent_sections)
"""
import datetime
from typing import Any
from backend.core.config import settings
from backend.core.logger import get_logger
from backend.core.schemas import (
    CaseGraph, PrecedentMetadata, RankedPrecedent, RerankScoreBreakdown,
    RetrievalResult, COURT_AUTHORITY_SCORES, CourtType,
)

log = get_logger(__name__)

_CURRENT_YEAR = datetime.date.today().year
_MAX_AGE_YEARS = 30  # precedents older than this get minimum recency score


def _issue_match(case_issues: list[str], prec_issues: list[str]) -> float:
    if not case_issues or not prec_issues:
        return 0.0
    case_tokens = set(" ".join(case_issues).lower().split())
    prec_tokens = set(" ".join(prec_issues).lower().split())
    if not case_tokens:
        return 0.0
    return len(case_tokens & prec_tokens) / len(case_tokens)


def _recency_score(year: int) -> float:
    age = max(0, _CURRENT_YEAR - year)
    return max(0.0, 1.0 - age / _MAX_AGE_YEARS)


def _section_overlap(case_sections: list[str], prec_sections: list[str]) -> float:
    if not case_sections or not prec_sections:
        return 0.0
    cs = set(s.lower().replace(" ", "") for s in case_sections)
    ps = set(s.lower().replace(" ", "") for s in prec_sections)
    if not cs:
        return 0.0
    return len(cs & ps) / len(cs)


def _authority_score(meta: PrecedentMetadata) -> float:
    try:
        court = CourtType(meta.court)
        return COURT_AUTHORITY_SCORES.get(court, 0.2)
    except Exception:
        return meta.authority_level


def rerank_precedents(
    candidates: list[RetrievalResult],
    case_graph: CaseGraph,
    top_k: int | None = None,
) -> list[RankedPrecedent]:
    if not candidates:
        return []

    top_k = top_k or settings.retrieval_final_top_k
    ranked: list[RankedPrecedent] = []

    for result in candidates:
        if not isinstance(result.metadata, PrecedentMetadata):
            continue

        meta: PrecedentMetadata = result.metadata

        sim = float(result.score)
        auth = _authority_score(meta)
        issue = _issue_match(case_graph.legal_issues, meta.legal_issues)
        rec = _recency_score(meta.year)
        sec = _section_overlap(case_graph.applicable_sections_hint, meta.applicable_sections)

        composite = (
            settings.rerank_weight_similarity * sim
            + settings.rerank_weight_authority * auth
            + settings.rerank_weight_issue_match * issue
            + settings.rerank_weight_recency * rec
            + settings.rerank_weight_section_overlap * sec
        )

        ranked.append(
            RankedPrecedent(
                retrieval_result=result,
                rerank=RerankScoreBreakdown(
                    similarity=sim,
                    authority=auth,
                    issue_match=issue,
                    recency=rec,
                    section_overlap=sec,
                    composite=composite,
                ),
            )
        )

    ranked.sort(key=lambda x: x.rerank.composite, reverse=True)
    log.info("Reranked %d precedents -> top %d", len(ranked), top_k)
    return ranked[:top_k]
