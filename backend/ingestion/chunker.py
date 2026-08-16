"""
chunker.py — Legal-aware document chunking for statutes and precedents.

Two distinct strategies:

1. StatuteChunker (section-boundary-aware)
   - Detects section headers via regex (handles "Section 3", "3.", "SECTION 3 —", etc.)
   - Each chunk = one complete section (header + body + all subsections)
   - Never splits a section mid-way; never merges unrelated sections
   - Very long sections (> MAX_SECTION_WORDS) are sub-chunked at paragraph breaks

2. PrecedentChunker (logical-boundary-aware, paragraph-preserving)
   - Splits on structural headings: FACTS, ISSUES, HELD, RATIO, ORDER, etc.
   - Each logical block → one chunk
   - Blocks > MAX_BLOCK_WORDS are split at paragraph breaks (not character count)

Usage:
    from backend.ingestion.chunker import get_chunker
    from backend.core.schemas import DocumentType

    chunker = get_chunker(DocumentType.STATUTE)
    raw_chunks = chunker.chunk(text, path)
    # → list of dicts: {text, chunk_index, section_header, source_path}
"""

import re
from pathlib import Path
from typing import Protocol, runtime_checkable

from backend.core.logger import get_logger
from backend.core.schemas import DocumentType

log = get_logger(__name__)

# A section exceeding this word count is sub-chunked at paragraph breaks.
# Keeps individual chunks within a manageable embedding input size.
MAX_SECTION_WORDS: int = 600

# A precedent logical block exceeding this word count is sub-chunked.
MAX_BLOCK_WORDS: int = 500


# =============================================================================
# Protocol
# =============================================================================


@runtime_checkable
class Chunker(Protocol):
    def chunk(self, text: str, source_path: Path) -> list[dict]:
        """
        Split text into legal-aware chunks.

        Returns:
            List of raw chunk dicts. Each dict contains at minimum:
              - text:           The chunk's plain text
              - chunk_index:    Zero-based position within this document
              - source_path:    str(source_path)
            Plus type-specific fields (section_header, block_type, etc.)
        """
        ...


# =============================================================================
# Helpers
# =============================================================================


def _word_count(text: str) -> int:
    return len(text.split())


def _split_at_paragraphs(text: str, max_words: int) -> list[str]:
    """
    Split text at paragraph boundaries (\n\n) so that no chunk exceeds
    max_words. Paragraphs that individually exceed max_words are kept whole
    (splitting mid-paragraph would break legal reasoning).
    """
    paragraphs = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
    chunks: list[str] = []
    current_parts: list[str] = []
    current_words = 0

    for para in paragraphs:
        para_words = _word_count(para)
        if current_words + para_words > max_words and current_parts:
            chunks.append("\n\n".join(current_parts))
            current_parts = [para]
            current_words = para_words
        else:
            current_parts.append(para)
            current_words += para_words

    if current_parts:
        chunks.append("\n\n".join(current_parts))

    return chunks


# =============================================================================
# Statute Chunker
# =============================================================================

# Regex patterns for Indian statute section headers.
# Ordered from most-specific to least-specific to avoid false positives.
_SECTION_PATTERNS: list[re.Pattern] = [
    # "Section 3 -" / "Section 3." / "Section 3A."
    re.compile(
        r"^(Section\s+\d+[A-Z]?(?:\([^)]+\))?\s*[-–—.].*?)$",
        re.IGNORECASE | re.MULTILINE,
    ),
    # "SECTION 3" (all caps, common in older acts)
    re.compile(
        r"^(SECTION\s+\d+[A-Z]?\b.*)$",
        re.MULTILINE,
    ),
    # "Sec. 3" or "Sec 3"
    re.compile(
        r"^(Sec\.?\s+\d+[A-Z]?\b.*)$",
        re.MULTILINE,
    ),
    # Standalone "3." or "3A." at line start (common in bare-text statute files)
    re.compile(
        r"^(\d+[A-Z]?\.\s+[A-Z].*)$",
        re.MULTILINE,
    ),
]

# Combined pattern used for splitting — matches any of the above
_SECTION_SPLIT_RE = re.compile(
    r"(?m)^(?=(?:Section\s+\d+[A-Z]?|SECTION\s+\d+[A-Z]?|Sec\.?\s+\d+[A-Z]?|\d+[A-Z]?\.\s+[A-Z]))",
)

# Extract just the section identifier (e.g. "3", "35A", "2(7)")
_SECTION_ID_RE = re.compile(
    r"(?:Section|SECTION|Sec\.?)\s*(\d+[A-Z]?(?:\([^)]+\))?)",
    re.IGNORECASE,
)


class StatuteChunker:
    """
    Section-boundary-aware statute chunker.

    Algorithm:
      1. Split the full document text at section headers using regex.
      2. Each split segment = one section (header line + body).
      3. Sections longer than MAX_SECTION_WORDS → sub-chunk at paragraphs.
      4. Each sub-chunk inherits the parent section header for metadata.
    """

    def chunk(self, text: str, source_path: Path) -> list[dict]:
        segments = _SECTION_SPLIT_RE.split(text)
        # First segment is the preamble / short title (before Section 1)
        raw_chunks: list[dict] = []
        chunk_index = 0

        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue

            # Extract section header (first non-empty line)
            lines = seg.splitlines()
            header = lines[0].strip() if lines else ""
            section_id = self._extract_section_id(header)

            if _word_count(seg) <= MAX_SECTION_WORDS:
                raw_chunks.append(
                    self._make_chunk(seg, chunk_index, header, section_id, source_path)
                )
                chunk_index += 1
            else:
                # Sub-chunk at paragraph breaks, each sub-chunk keeps the header
                log.debug(
                    f"Section '{section_id}' exceeds {MAX_SECTION_WORDS} words "
                    f"({_word_count(seg)}w) — sub-chunking at paragraphs"
                )
                sub_chunks = _split_at_paragraphs(seg, MAX_SECTION_WORDS)
                for sub in sub_chunks:
                    raw_chunks.append(
                        self._make_chunk(sub, chunk_index, header, section_id, source_path)
                    )
                    chunk_index += 1

        log.info(
            f"StatuteChunker: {len(raw_chunks)} chunks from '{source_path.name}'"
        )
        return raw_chunks

    def _extract_section_id(self, header: str) -> str:
        m = _SECTION_ID_RE.search(header)
        if m:
            return m.group(1)
        # fallback: first token that looks like a number
        m2 = re.search(r"\d+[A-Z]?", header)
        return m2.group(0) if m2 else "unknown"

    @staticmethod
    def _make_chunk(
        text: str,
        chunk_index: int,
        section_header: str,
        section_id: str,
        source_path: Path,
    ) -> dict:
        return {
            "text": text,
            "chunk_index": chunk_index,
            "section_header": section_header,
            "section_id": section_id,
            "source_path": str(source_path),
            "doc_type": DocumentType.STATUTE,
        }


# =============================================================================
# Precedent Chunker
# =============================================================================

# Structural headings that appear in Indian court judgments.
# Matching is case-insensitive; partial line match is fine.
_PRECEDENT_HEADING_RE = re.compile(
    r"^\s*(?:"
    r"FACTS?(?:\s+OF\s+THE\s+CASE)?|BACKGROUND|BRIEF\s+FACTS?"
    r"|ISSUES?(?:\s+(?:FOR\s+CONSIDERATION|RAISED|FRAMED))?|QUESTIONS?\s+OF\s+LAW"
    r"|ARGUMENTS?(?:\s+(?:OF|BY|FOR)\s+\w+)?|CONTENTIONS?"
    r"|ANALYSIS|DISCUSSION|REASONING"
    r"|HELD|HOLDING|DECISION|JUDGMENT|ORDER"
    r"|RATIO(?:\s+DECIDENDI)?|PRINCIPLE\s+OF\s+LAW"
    r"|RELIEF|DIRECTIONS?"
    r")\s*[:\-—]?\s*$",
    re.IGNORECASE | re.MULTILINE,
)


class PrecedentChunker:
    """
    Logical-boundary-aware precedent chunker.

    Algorithm:
      1. Scan for structural headings (FACTS, ISSUES, HELD, RATIO, etc.)
      2. Each heading starts a new logical block.
      3. Blocks longer than MAX_BLOCK_WORDS → sub-chunk at paragraph breaks.
      4. Each sub-chunk records the parent block_type for metadata.
      5. If no headings found (unstructured judgment), fall back to
         paragraph-based chunking at MAX_BLOCK_WORDS.
    """

    def chunk(self, text: str, source_path: Path) -> list[dict]:
        blocks = self._split_into_blocks(text)
        raw_chunks: list[dict] = []
        chunk_index = 0

        for block_type, block_text in blocks:
            block_text = block_text.strip()
            if not block_text:
                continue

            if _word_count(block_text) <= MAX_BLOCK_WORDS:
                raw_chunks.append(
                    self._make_chunk(block_text, chunk_index, block_type, source_path)
                )
                chunk_index += 1
            else:
                sub_chunks = _split_at_paragraphs(block_text, MAX_BLOCK_WORDS)
                for i, sub in enumerate(sub_chunks):
                    label = f"{block_type} (part {i + 1})"
                    raw_chunks.append(
                        self._make_chunk(sub, chunk_index, label, source_path)
                    )
                    chunk_index += 1

        log.info(
            f"PrecedentChunker: {len(raw_chunks)} chunks from '{source_path.name}'"
        )
        return raw_chunks

    def _split_into_blocks(self, text: str) -> list[tuple[str, str]]:
        """
        Returns list of (block_type, block_text) tuples.
        block_type is the heading text, or 'PREAMBLE' for content before first heading.
        Falls back to paragraph splits if no headings detected.
        """
        lines = text.splitlines(keepends=True)
        blocks: list[tuple[str, str]] = []
        current_type = "PREAMBLE"
        current_lines: list[str] = []

        for line in lines:
            if _PRECEDENT_HEADING_RE.match(line):
                if current_lines:
                    blocks.append((current_type, "".join(current_lines)))
                current_type = line.strip().upper().rstrip(":—-").strip()
                current_lines = []
            else:
                current_lines.append(line)

        if current_lines:
            blocks.append((current_type, "".join(current_lines)))

        # Fallback: no structural headings found
        if len(blocks) <= 1:
            log.debug("No structural headings detected — using paragraph fallback")
            para_chunks = _split_at_paragraphs(text, MAX_BLOCK_WORDS)
            return [(f"PARAGRAPH_{i}", chunk) for i, chunk in enumerate(para_chunks)]

        return blocks

    @staticmethod
    def _make_chunk(
        text: str,
        chunk_index: int,
        block_type: str,
        source_path: Path,
    ) -> dict:
        return {
            "text": text,
            "chunk_index": chunk_index,
            "block_type": block_type,
            "source_path": str(source_path),
            "doc_type": DocumentType.PRECEDENT,
        }


# =============================================================================
# Factory
# =============================================================================


_CHUNKERS: dict[DocumentType, Chunker] = {
    DocumentType.STATUTE: StatuteChunker(),
    DocumentType.PRECEDENT: PrecedentChunker(),
}


def get_chunker(doc_type: DocumentType) -> Chunker:
    """
    Return the correct chunker for the document type.

    Args:
        doc_type: DocumentType.STATUTE or DocumentType.PRECEDENT

    Returns:
        A Chunker instance (StatuteChunker or PrecedentChunker).
    """
    chunker = _CHUNKERS.get(doc_type)
    if chunker is None:
        raise ValueError(f"No chunker registered for doc_type '{doc_type}'")
    return chunker
