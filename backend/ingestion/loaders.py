"""
loaders.py — Document loaders for PDF, DOCX, TXT, Markdown with OCR fallback.

Single public entry point: load_document(path) → str

All loaders return clean, normalised plain text ready for chunking.
The concrete loader is selected by file extension — callers don't
need to know which loader is used.

OCR fallback: scanned PDFs (avg < 50 chars/page) are rendered as
images and passed to pytesseract. Tesseract must be installed on the
system (brew install tesseract / apt install tesseract-ocr).
"""

import io
import re
from pathlib import Path
from typing import Protocol, runtime_checkable

from backend.core.logger import get_logger

log = get_logger(__name__)

# If an extracted PDF page averages fewer than this many characters,
# we treat it as a scanned/image PDF and fall back to OCR.
_OCR_THRESHOLD_CHARS_PER_PAGE: int = 50

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset(
    {".pdf", ".docx", ".txt", ".md", ".markdown"}
)


# =============================================================================
# Text cleaning — applied by every loader before returning
# =============================================================================


def _clean(text: str) -> str:
    """
    Normalise raw extracted text:
      - CRLF / CR → LF
      - Form-feed (PDF page break marker) → newline
      - Soft hyphens → removed
      - Runs of spaces/tabs → single space
      - Trailing whitespace stripped per line
      - 3+ consecutive newlines → 2 (preserve paragraph breaks, kill page noise)
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\x0c", "\n")    # form-feed
    text = text.replace("\u00ad", "")   # soft hyphen
    text = re.sub(r"[ \t]+", " ", text)
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# =============================================================================
# Loader Protocol
# =============================================================================


@runtime_checkable
class DocumentLoader(Protocol):
    """Interface every concrete loader must satisfy."""

    def load(self, path: Path) -> str:
        """
        Load a document from disk, return normalised plain text.

        Args:
            path: Absolute path to the source file.

        Returns:
            Clean UTF-8 text ready for chunking.

        Raises:
            FileNotFoundError: if path does not exist.
            ImportError: if a required library is missing.
            RuntimeError: on unrecoverable extraction failure.
        """
        ...


# =============================================================================
# PDF Loader
# =============================================================================


class PDFLoader:
    """
    Loads PDFs using PyMuPDF (fitz).

    Why PyMuPDF over PyPDF2:
      - Handles malformed / password-less encrypted PDFs gracefully
      - Preserves multi-column layout better (common in Indian court judgments)
      - 3-5x faster on large documents
      - Active maintenance; PyPDF2 is effectively abandoned

    OCR fallback for scanned documents:
      Each page is rendered at 200 DPI in grayscale and passed to
      pytesseract. 200 DPI balances OCR accuracy vs. RAM / speed on a laptop.
    """

    def load(self, path: Path) -> str:
        try:
            import fitz  # PyMuPDF
        except ImportError:
            raise ImportError(
                "pymupdf is required: pip install pymupdf"
            )

        log.info(f"Loading PDF: {path.name}")

        try:
            doc = fitz.open(str(path))
        except Exception as exc:
            raise RuntimeError(f"Failed to open PDF '{path}': {exc}") from exc

        pages_text: list[str] = []
        for page in doc:
            pages_text.append(page.get_text("text"))  # type: ignore[attr-defined]
        doc.close()

        raw = "\n\n".join(pages_text)
        n_pages = max(len(pages_text), 1)
        avg_chars = len(raw.strip()) / n_pages

        if avg_chars < _OCR_THRESHOLD_CHARS_PER_PAGE:
            log.warning(
                f"{path.name}: avg {avg_chars:.0f} chars/page — "
                "likely scanned. Falling back to OCR."
            )
            raw = self._ocr(path)

        return _clean(raw)

    def _ocr(self, path: Path) -> str:
        """
        OCR fallback: render each page as a PIL image → pytesseract.

        Requirements:
          - pip install pytesseract Pillow
          - Tesseract binary: https://github.com/tesseract-ocr/tesseract
        """
        try:
            import fitz
            import pytesseract
            from PIL import Image
        except ImportError as exc:
            raise ImportError(
                f"OCR dependencies missing ({exc}). "
                "Run: pip install pytesseract Pillow   "
                "and install the Tesseract binary."
            ) from exc

        log.info(f"Running OCR on: {path.name}")
        doc = fitz.open(str(path))
        pages_text: list[str] = []
        total = len(doc)

        for i, page in enumerate(doc):
            # 200/72 ≈ 2.78x scale → renders at ~200 DPI
            mat = fitz.Matrix(200 / 72, 200 / 72)  # type: ignore[attr-defined]
            pix = page.get_pixmap(matrix=mat, colorspace=fitz.csGRAY)  # type: ignore[attr-defined]
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            text = pytesseract.image_to_string(img, lang="eng")
            pages_text.append(text)
            log.debug(f"OCR: page {i + 1}/{total}")

        doc.close()
        return "\n\n".join(pages_text)


# =============================================================================
# DOCX Loader
# =============================================================================


class DOCXLoader:
    """
    Loads .docx files using python-docx.

    Extracts:
      1. Body paragraphs — preserving paragraph breaks
      2. Tables — joined with " | " per row (penalty tables, schedule tables)

    Headers and footers are intentionally skipped — they repeat on every
    page and would pollute chunk text with court names, case numbers, etc.
    """

    def load(self, path: Path) -> str:
        try:
            from docx import Document
        except ImportError:
            raise ImportError(
                "python-docx is required: pip install python-docx"
            )

        log.info(f"Loading DOCX: {path.name}")

        try:
            doc = Document(str(path))
        except Exception as exc:
            raise RuntimeError(
                f"Failed to open DOCX '{path}': {exc}"
            ) from exc

        parts: list[str] = []

        # Body paragraphs
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                parts.append(text)

        # Tables (common in Indian statutes: schedules, penalty grids)
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))

        return _clean("\n\n".join(parts))


# =============================================================================
# TXT Loader
# =============================================================================


class TXTLoader:
    """
    Loads plain text files.
    Tries UTF-8 first; falls back to latin-1 for older court documents.
    """

    def load(self, path: Path) -> str:
        log.info(f"Loading TXT: {path.name}")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            log.warning(
                f"{path.name}: UTF-8 decode failed, retrying with latin-1"
            )
            text = path.read_text(encoding="latin-1")
        return _clean(text)


# =============================================================================
# Markdown Loader
# =============================================================================


class MarkdownLoader:
    """
    Loads Markdown files and strips syntax noise.

    Heading text is PRESERVED as plain lines — the statute chunker in
    Module 4 uses heading patterns (e.g. '## Section 3 — Definitions')
    as section boundary signals.

    What is stripped:
      - Fenced and inline code blocks
      - Image syntax
      - Link syntax (link text kept)
      - Bold / italic markers
      - Horizontal rules
    """

    # Order matters: fenced blocks first (greedy, DOTALL)
    _FENCED_CODE = re.compile(r"```.*?```", re.DOTALL)
    _INLINE_CODE = re.compile(r"`[^`\n]+`")
    _IMAGES = re.compile(r"!\[[^\]]*\]\([^)]*\)")
    _LINKS = re.compile(r"\[([^\]]+)\]\([^)]*\)")        # keep link text
    _BOLD_ITALIC = re.compile(r"\*{1,3}([^*\n]+)\*{1,3}|_{1,3}([^_\n]+)_{1,3}")
    _HRULE = re.compile(r"^\s*[-*_]{3,}\s*$", re.MULTILINE)
    _HEADING_HASHES = re.compile(r"^#{1,6}\s+", re.MULTILINE)  # remove # but keep text

    def load(self, path: Path) -> str:
        log.info(f"Loading Markdown: {path.name}")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = path.read_text(encoding="latin-1")

        text = self._FENCED_CODE.sub("", text)
        text = self._INLINE_CODE.sub("", text)
        text = self._IMAGES.sub("", text)
        text = self._LINKS.sub(r"\1", text)              # keep link text
        text = self._BOLD_ITALIC.sub(
            lambda m: m.group(1) or m.group(2) or "", text
        )
        text = self._HRULE.sub("", text)
        text = self._HEADING_HASHES.sub("", text)        # strip # marks, keep heading
        return _clean(text)


# =============================================================================
# Dispatcher — single public entry point
# =============================================================================


_LOADERS: dict[str, DocumentLoader] = {
    ".pdf":      PDFLoader(),
    ".docx":     DOCXLoader(),
    ".txt":      TXTLoader(),
    ".md":       MarkdownLoader(),
    ".markdown": MarkdownLoader(),
}


def load_document(path: Path) -> str:
    """
    Auto-detect file type and return clean plain text.

    This is the ONLY function other modules should call.
    The concrete loader used is an implementation detail.

    Args:
        path: Path to the source document (PDF, DOCX, TXT, or MD).

    Returns:
        Normalised UTF-8 plain text, ready for chunking.

    Raises:
        FileNotFoundError: if the file does not exist.
        ValueError: if the extension is not in SUPPORTED_EXTENSIONS.
        RuntimeError: on unrecoverable extraction failure.
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Document not found: {path}")

    ext = path.suffix.lower()
    loader = _LOADERS.get(ext)

    if loader is None:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Supported extensions: {sorted(SUPPORTED_EXTENSIONS)}"
        )

    log.debug(f"Dispatching '{path.name}' to {type(loader).__name__}")
    return loader.load(path)
