"""
context_builder.py — Assembles token-budgeted context string for Gemma.

Budget priority (what gets dropped first when over budget):
  1. Precedent full text → holding + ratio only
  2. Extra precedents dropped (lowest rerank score first)
  3. Extra statute chunks dropped (lowest score first)
  4. Case graph → key facts only (drop additional_context)
"""
import json
from typing import Any
from backend.core.config import settings
from backend.core.logger import get_logger
from backend.core.schemas import CaseGraph, RankedPrecedent, RetrievalResult, PrecedentMetadata

log = get_logger(__name__)


def count_tokens(text: str) -> int:
    """Word-piece approximation: ~1.3 tokens per word."""
    return int(len(text.split()) * 1.3)


def _format_statute(result: RetrievalResult, idx: int) -> str:
    m = result.metadata
    act = getattr(m, "act_name", "Unknown Act")
    section = getattr(m, "section", "?")
    title = getattr(m, "section_title", "")
    return f"[STATUTE {idx}] chunk_id={result.chunk_id}\nAct: {act} | Section: {section} — {title}\n{result.text}"


def _format_precedent_full(rp: RankedPrecedent, idx: int) -> str:
    m = rp.retrieval_result.metadata
    if not isinstance(m, PrecedentMetadata):
        return ""
    return (
        f"[PRECEDENT {idx}] chunk_id={rp.retrieval_result.chunk_id}\n"
        f"Case: {m.case_name} | Court: {m.court.value} | Citation: {m.citation} | Year: {m.year}\n"
        f"Authority Score: {rp.rerank.composite:.2f}\n"
        f"{rp.retrieval_result.text}"
    )


def _format_precedent_summary(rp: RankedPrecedent, idx: int) -> str:
    m = rp.retrieval_result.metadata
    if not isinstance(m, PrecedentMetadata):
        return ""
    holding = m.holding or "[see full text]"
    ratio = m.ratio or "[see full text]"
    return (
        f"[PRECEDENT {idx}] chunk_id={rp.retrieval_result.chunk_id}\n"
        f"Case: {m.case_name} | {m.citation} | {m.court.value}\n"
        f"Holding: {holding}\nRatio: {ratio}"
    )


def _format_case_graph(case_graph: CaseGraph, brief: bool = False) -> str:
    facts = case_graph.facts[:3] if brief else case_graph.facts
    lines = [
        f"Case ID: {case_graph.case_id}",
        f"Type: {case_graph.case_type.value} | Jurisdiction: {case_graph.jurisdiction}",
        f"Legal Issues: {'; '.join(case_graph.legal_issues)}",
        f"Key Facts: {' | '.join(facts)}",
    ]
    if case_graph.relief_sought:
        lines.append(f"Relief Sought: {case_graph.relief_sought}")
    if not brief and case_graph.applicable_acts_hint:
        lines.append(f"Relevant Acts (hint): {', '.join(case_graph.applicable_acts_hint)}")
    return "\n".join(lines)


def build_context(
    statute_chunks: list[RetrievalResult],
    precedent_chunks: list[RankedPrecedent],
    case_graph: CaseGraph,
    token_budget: int | None = None,
) -> str:
    budget = token_budget or settings.llm_max_context_tokens
    parts: list[str] = []
    used = 0

    # 1. Case Graph (always included)
    cg_text = _format_case_graph(case_graph, brief=False)
    cg_tokens = count_tokens(cg_text)
    if cg_tokens > budget * 0.3:
        cg_text = _format_case_graph(case_graph, brief=True)
        cg_tokens = count_tokens(cg_text)
    parts.append("=== CASE INFORMATION ===\n" + cg_text)
    used += cg_tokens

    # 2. Statutes
    statute_parts: list[str] = []
    for i, s in enumerate(statute_chunks):
        text = _format_statute(s, i + 1)
        t = count_tokens(text)
        if used + t > budget * 0.6:
            break
        statute_parts.append(text)
        used += t
    if statute_parts:
        parts.append("=== RETRIEVED STATUTES ===\n" + "\n\n".join(statute_parts))

    # 3. Precedents — try full first, fall back to summary
    prec_parts: list[str] = []
    for i, rp in enumerate(precedent_chunks):
        full = _format_precedent_full(rp, i + 1)
        t = count_tokens(full)
        if used + t <= budget:
            prec_parts.append(full)
            used += t
        else:
            summary = _format_precedent_summary(rp, i + 1)
            ts = count_tokens(summary)
            if used + ts <= budget:
                prec_parts.append(summary)
                used += ts
            else:
                log.debug("Dropping precedent %d — budget exhausted", i + 1)
                break
    if prec_parts:
        parts.append("=== RETRIEVED PRECEDENTS ===\n" + "\n\n".join(prec_parts))

    context = "\n\n".join(parts)
    log.info("Context built: ~%d tokens (budget=%d)", used, budget)
    return context
