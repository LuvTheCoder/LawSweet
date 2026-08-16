"""
verifier.py — Citation/source verification and hallucination guard.

Hard rules (code-enforced, not just prompted):
  1. NO_MATCHING_LAW        — retrieval returned zero statute chunks
  2. NO_MATCHING_PRECEDENT  — no precedents retrieved → field forced to []
  3. INSUFFICIENT_EVIDENCE  — confidence < settings.min_confidence_threshold
  4. Citation accuracy      — every chunk_id in output must exist in retrieved set
"""
from backend.core.config import settings
from backend.core.logger import get_logger
from backend.core.schemas import (
    CitationVerdict, LegalOutputStatus, LegalOutput, RetrievalResult, VerificationResult,
)

log = get_logger(__name__)


class VerificationError(Exception):
    pass


def verify(
    llm_output: LegalOutput,
    retrieved_statute_chunks: list[RetrievalResult],
    retrieved_precedent_chunks: list[RetrievalResult],
) -> VerificationResult:
    issues: list[str] = []
    verdicts: list[CitationVerdict] = []
    output = llm_output.model_copy(deep=True)

    # Build allowed chunk_id sets
    valid_statute_ids = {r.chunk_id for r in retrieved_statute_chunks}
    valid_precedent_ids = {r.chunk_id for r in retrieved_precedent_chunks}
    all_valid_ids = valid_statute_ids | valid_precedent_ids

    # Rule 1: No matching law
    if not retrieved_statute_chunks:
        output.status = LegalOutputStatus.NO_MATCHING_LAW
        output.applicable_statutes = []
        output.error_message = "No statutes retrieved from corpus."
        issues.append("No statute chunks retrieved")

    # Rule 2: No matching precedent
    if not retrieved_precedent_chunks:
        output.applicable_precedents = []

    # Rule 3: Confidence threshold
    if output.confidence < settings.min_confidence_threshold and output.status == LegalOutputStatus.SUCCESS:
        output.status = LegalOutputStatus.INSUFFICIENT_EVIDENCE
        output.error_message = f"Confidence {output.confidence:.2f} below threshold {settings.min_confidence_threshold}"
        issues.append(f"Low confidence: {output.confidence:.2f}")

    # Rule 4: Citation accuracy — check all referenced chunk_ids
    referenced_ids: set[str] = set()
    for sr in output.applicable_statutes:
        referenced_ids.add(sr.chunk_id)
    for pr in output.applicable_precedents:
        referenced_ids.add(pr.chunk_id)
    for step in output.reasoning:
        referenced_ids.update(step.applicable_statute_chunk_ids)
        referenced_ids.update(step.applicable_precedent_chunk_ids)
    referenced_ids.update(output.source_chunk_ids)

    invalid_citations: list[str] = []
    for cid in referenced_ids:
        found = cid in all_valid_ids
        verdicts.append(CitationVerdict(chunk_id=cid, found_in_retrieved=found, issue=None if found else "chunk_id not in retrieved set"))
        if not found:
            invalid_citations.append(cid)

    if invalid_citations:
        issues.append(f"Invalid chunk_ids: {invalid_citations}")
        # Remove references with invalid chunk_ids
        output.applicable_statutes = [s for s in output.applicable_statutes if s.chunk_id in all_valid_ids]
        output.applicable_precedents = [p for p in output.applicable_precedents if p.chunk_id in all_valid_ids]

    # Groundedness score: fraction of output claims with valid citations
    groundedness = (len(referenced_ids) - len(invalid_citations)) / max(len(referenced_ids), 1)

    passed = len(issues) == 0
    if not passed:
        log.warning("Verification issues: %s", issues)

    return VerificationResult(
        passed=passed,
        legal_output=output,
        citation_verdicts=verdicts,
        groundedness_score=round(groundedness, 3),
        issues_found=issues,
    )
