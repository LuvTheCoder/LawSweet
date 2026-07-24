"""
metadata.py — Metadata extraction and attachment for statute and precedent chunks.

Sidecar JSON pattern:
  Every raw document can have a companion .json file with the same stem:
    data/raw/statutes/consumer_protection_act_2019.pdf
    data/raw/statutes/consumer_protection_act_2019.json   ← sidecar

  Sidecar JSON supplies document-level metadata that cannot be reliably
  regex-parsed from raw text (act_name, citation, court, case_name, etc.).
  Any field in the sidecar overrides the auto-extracted value.

  For statutes:  sidecar fields → StatuteMetadata fields
  For precedents: sidecar fields → PrecedentMetadata fields

Chunk-level metadata (section_id, chunk_index, content_hash, chunk_id)
is always extracted programmatically from the chunk dict produced by chunker.py.

Usage:
    from backend.metadata import attach_metadata
    from backend.schemas import DocumentType

    annotated_chunks = attach_metadata(raw_chunks, DocumentType.STATUTE, source_path)
    # returns list[StatuteChunk | PrecedentChunk]
"""

import hashlib
import json
import re
import uuid
from pathlib import Path
from typing import Any

from backend.logger import get_logger
from backend.schemas import (
    CaseType,
    CourtType,
    COURT_AUTHORITY_SCORES,
    DocumentType,
    PrecedentChunk,
    PrecedentMetadata,
    StatuteChunk,
    StatuteMetadata,
)

log = get_logger(__name__)


# =============================================================================
# Helpers
# =============================================================================


def _content_hash(text: str) -> str:
    """SHA-256 of the chunk text. Used by the embedding cache (Module 5)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_sidecar(source_path: Path) -> dict[str, Any]:
    """
    Load the companion .json sidecar file if it exists.
    Returns an empty dict if no sidecar is found.
    """
    sidecar = source_path.with_suffix(".json")
    if sidecar.exists():
        try:
            data = json.loads(sidecar.read_text(encoding="utf-8"))
            log.debug(f"Loaded sidecar: {sidecar.name}")
            return data
        except json.JSONDecodeError as exc:
            log.warning(f"Could not parse sidecar {sidecar.name}: {exc}")
    return {}


def _stem_to_act_info(stem: str) -> dict[str, Any]:
    """
    Best-effort parse of document stem → act_name, act_short, year.

    Filename convention:  consumer_protection_act_2019
    Result: act_name="Consumer Protection Act 2019", act_short="CPA2019", year=2019

    Overridden by sidecar if present.
    """
    # Extract trailing 4-digit year
    year_match = re.search(r"(\d{4})$", stem)
    year = int(year_match.group(1)) if year_match else 2000

    # Capitalise and clean
    name_part = re.sub(r"[_\-]+", " ", stem).title()
    # Remove duplicate year if it's at the end
    act_name = name_part.strip()

    # Build short code: capital letters from each word + year
    words = act_name.split()
    initials = "".join(w[0].upper() for w in words if w[0].isalpha())
    act_short = f"{initials}{year}"

    return {"act_name": act_name, "act_short": act_short, "year": year}


# =============================================================================
# Statute Metadata Extraction
# =============================================================================


def _extract_chapter(text: str) -> tuple[str | None, str | None]:
    """
    Try to extract a chapter reference from section text.
    e.g. "Chapter III — Consumer Disputes Redressal Commission"
    """
    m = re.search(
        r"Chapter\s+([IVXLCDM\d]+)\s*[-–—]?\s*(.+?)(?:\n|$)",
        text,
        re.IGNORECASE,
    )
    if m:
        return m.group(1).strip(), m.group(2).strip()[:80]
    return None, None


def extract_statute_metadata(
    chunk: dict[str, Any],
    source_path: Path,
    sidecar: dict[str, Any],
    total_chunks: int,
) -> StatuteMetadata:
    """
    Build a StatuteMetadata for a single statute chunk.

    Priority: sidecar values > auto-extracted values > defaults.

    Args:
        chunk:        Raw chunk dict from StatuteChunker.
        source_path:  Origin file path.
        sidecar:      Parsed sidecar JSON (may be empty dict).
        total_chunks: Total chunks in this document (for metadata).
    """
    text = chunk["text"]
    stem = source_path.stem

    # Document-level auto-parse (overridden by sidecar)
    auto = _stem_to_act_info(stem)

    chapter, chapter_title = _extract_chapter(text)

    # Sidecar takes priority for document-level fields
    act_name = sidecar.get("act_name", auto["act_name"])
    act_short = sidecar.get("act_short", auto["act_short"])
    year = sidecar.get("year", auto["year"])

    # Section-level fields come from the chunker output
    section_id = chunk.get("section_id", "unknown")
    section_header = chunk.get("section_header", "")

    # Extract section title from header (everything after "Section N —")
    section_title_match = re.search(
        r"(?:Section|Sec\.?)\s+\d+[A-Z]?\s*[-–—.]\s*(.+)", section_header, re.IGNORECASE
    )
    section_title = (
        section_title_match.group(1).strip()[:120]
        if section_title_match
        else section_header[:120]
    )

    return StatuteMetadata(
        chunk_id=str(uuid.uuid4()),
        document_name=source_path.name,
        chunk_index=chunk["chunk_index"],
        total_chunks=total_chunks,
        act_name=act_name,
        act_short=act_short,
        year=year,
        effective_date=sidecar.get("effective_date"),
        amendment_version=sidecar.get("amendment_version"),
        section=section_id,
        section_title=sidecar.get("section_title", section_title),
        chapter=sidecar.get("chapter", chapter),
        chapter_title=sidecar.get("chapter_title", chapter_title),
        part=sidecar.get("part"),
        jurisdiction=sidecar.get("jurisdiction", "India"),
        tags=sidecar.get("tags", []),
    )


# =============================================================================
# Precedent Metadata Extraction
# =============================================================================


def _detect_court(text: str, sidecar: dict[str, Any]) -> CourtType:
    """Detect court type from text or sidecar."""
    raw = sidecar.get("court", "") or text[:500]
    raw_lower = raw.lower()
    if "supreme court" in raw_lower:
        return CourtType.SUPREME_COURT
    if "high court" in raw_lower:
        # Jurisdictional vs other — sidecar must disambiguate if needed
        if sidecar.get("is_jurisdictional_high_court", False):
            return CourtType.JURISDICTIONAL_HIGH_COURT
        return CourtType.OTHER_HIGH_COURT
    if "consumer" in raw_lower and ("commission" in raw_lower or "forum" in raw_lower):
        return CourtType.CONSUMER_COMMISSION
    if "district" in raw_lower:
        return CourtType.DISTRICT_COURT
    # Default to Other High Court if ambiguous
    return CourtType.OTHER_HIGH_COURT


def _detect_year(text: str, sidecar: dict[str, Any]) -> int:
    """Extract year from sidecar or text (first 4-digit year 1950-2030)."""
    if "year" in sidecar:
        return int(sidecar["year"])
    m = re.search(r"\b(19[5-9]\d|20[0-2]\d)\b", text[:300])
    return int(m.group(1)) if m else 2000


def _detect_case_type(text: str, sidecar: dict[str, Any]) -> CaseType:
    if "case_type" in sidecar:
        return CaseType(sidecar["case_type"])
    low = text[:1000].lower()
    if any(w in low for w in ["consumer", "defect", "complaint", "unfair trade"]):
        return CaseType.CONSUMER
    if any(w in low for w in ["ipc", "crpc", "bnss", "accused", "fir", "criminal"]):
        return CaseType.CRIMINAL
    if any(w in low for w in ["contract", "suit", "plaintiff", "defendant", "civil"]):
        return CaseType.CIVIL
    return CaseType.OTHER


def extract_precedent_metadata(
    chunk: dict[str, Any],
    source_path: Path,
    sidecar: dict[str, Any],
    total_chunks: int,
) -> PrecedentMetadata:
    """
    Build a PrecedentMetadata for a single precedent chunk.

    Precedent metadata is heavily sidecar-dependent. Key fields like
    case_name, citation, holding, and ratio SHOULD be supplied via sidecar.
    Auto-extraction from raw text is a best-effort fallback only.

    Minimum viable sidecar:
    {
        "case_name": "...",
        "citation": "...",
        "court": "Supreme Court",
        "year": 2023,
        "legal_issues": ["..."],
        "case_type": "consumer",
        "applicable_acts": ["Consumer Protection Act 2019"],
        "applicable_sections": ["Section 2(7)", "Section 35"]
    }
    """
    text = chunk["text"]
    block_type = chunk.get("block_type", "UNKNOWN")

    court = _detect_court(text, sidecar)
    authority_level = COURT_AUTHORITY_SCORES[court]

    return PrecedentMetadata(
        chunk_id=str(uuid.uuid4()),
        document_name=source_path.name,
        chunk_index=chunk["chunk_index"],
        total_chunks=total_chunks,
        case_name=sidecar.get("case_name", source_path.stem.replace("_", " ").title()),
        court=court,
        court_name=sidecar.get("court_name", court.value),
        year=_detect_year(text, sidecar),
        citation=sidecar.get("citation", "Citation not provided"),
        legal_issues=sidecar.get("legal_issues", []),
        material_facts=sidecar.get("material_facts"),
        holding=sidecar.get("holding") if block_type in ("HELD", "HOLDING", "DECISION") else None,
        ratio=sidecar.get("ratio") if block_type in ("RATIO", "RATIO DECIDENDI") else None,
        authority_level=authority_level,
        jurisdiction=sidecar.get("jurisdiction", "India"),
        case_type=_detect_case_type(text, sidecar),
        applicable_acts=sidecar.get("applicable_acts", []),
        applicable_sections=sidecar.get("applicable_sections", []),
        keywords=sidecar.get("keywords", []),
    )


# =============================================================================
# Main Entry Point
# =============================================================================


def attach_metadata(
    raw_chunks: list[dict[str, Any]],
    doc_type: DocumentType,
    source_path: Path,
) -> list[StatuteChunk] | list[PrecedentChunk]:
    """
    Attach validated metadata to every raw chunk from the chunker.

    Args:
        raw_chunks:   Output of StatuteChunker.chunk() or PrecedentChunker.chunk().
        doc_type:     STATUTE or PRECEDENT.
        source_path:  Origin file path (used to locate the sidecar JSON).

    Returns:
        List of StatuteChunk or PrecedentChunk Pydantic models,
        fully validated and ready for embedding + vector DB insertion.
    """
    sidecar = _load_sidecar(source_path)
    total = len(raw_chunks)
    result: list[StatuteChunk | PrecedentChunk] = []

    for chunk in raw_chunks:
        text = chunk["text"]
        h = _content_hash(text)

        if doc_type == DocumentType.STATUTE:
            meta = extract_statute_metadata(chunk, source_path, sidecar, total)
            result.append(StatuteChunk(text=text, metadata=meta, content_hash=h))
        else:
            meta = extract_precedent_metadata(chunk, source_path, sidecar, total)
            result.append(PrecedentChunk(text=text, metadata=meta, content_hash=h))

    log.info(
        f"attach_metadata: {len(result)} {doc_type.value} chunks annotated "
        f"from '{source_path.name}'"
    )
    return result  # type: ignore[return-value]
