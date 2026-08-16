"""
schemas.py — All Pydantic models for NyayaFlow Legal Knowledge Layer.

Single source of truth for every data shape crossing a module boundary.
All other modules import from here. Nothing defines its own ad-hoc dicts.

Model groups:
  1.  Enums & constants
  2.  Statute metadata
  3.  Precedent metadata
  4.  Chunk models (text + metadata, discriminated union)
  5.  Case Graph (input from upstream extraction)
  6.  Retrieval models
  7.  Reranking models
  8.  LLM output (Gemma JSON contract)
  9.  Verifier output
  10. API request / response models
"""

from __future__ import annotations

import uuid
from datetime import date
from enum import Enum
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field, field_validator, model_validator


# =============================================================================
# 1. ENUMS & CONSTANTS
# =============================================================================


class SourceType(str, Enum):
    STATUTE = "statute"
    PRECEDENT = "precedent"


class DocumentType(str, Enum):
    """Used by chunker.py and ingest.py to dispatch to the correct pipeline."""
    STATUTE = "statute"
    PRECEDENT = "precedent"


class CourtType(str, Enum):
    SUPREME_COURT = "Supreme Court"
    JURISDICTIONAL_HIGH_COURT = "Jurisdictional High Court"
    OTHER_HIGH_COURT = "Other High Court"
    CONSUMER_COMMISSION = "Consumer Commission"
    DISTRICT_COURT = "District Court"


# Authority scores used by rerank.py — canonical mapping, do not duplicate elsewhere.
COURT_AUTHORITY_SCORES: dict[CourtType, float] = {
    CourtType.SUPREME_COURT: 1.00,
    CourtType.JURISDICTIONAL_HIGH_COURT: 0.80,
    CourtType.OTHER_HIGH_COURT: 0.60,
    CourtType.CONSUMER_COMMISSION: 0.40,
    CourtType.DISTRICT_COURT: 0.20,
}


class CaseType(str, Enum):
    CONSUMER = "consumer"
    CIVIL = "civil"
    CRIMINAL = "criminal"
    GOVERNMENT = "government"
    FAMILY = "family"
    OTHER = "other"


class LegalOutputStatus(str, Enum):
    SUCCESS = "SUCCESS"
    NO_MATCHING_LAW = "NO_MATCHING_LAW"
    NO_MATCHING_PRECEDENT = "NO_MATCHING_PRECEDENT"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    ERROR = "ERROR"


class ResolutionLevelName(str, Enum):
    SETTLEMENT = "SETTLEMENT"
    ROUTINE_ADJUDICATION = "ROUTINE_ADJUDICATION"
    JUDICIAL_COPILOT = "JUDICIAL_COPILOT"
    COMPLEX_LITIGATION = "COMPLEX_LITIGATION"


class ResolutionLevelDecision(BaseModel):
    """
    Structured NyayaFlow Resolution Level decision for case triage routing.

    Level 1 — SETTLEMENT: Consumer disputes, small monetary claims, compensation, stable law, minimal factual disputes.
    Level 2 — ROUTINE_ADJUDICATION: Well-established law, low factual complexity, binding precedents exist.
    Level 3 — JUDICIAL_COPILOT: Multiple legal issues, mixed evidence, conflicting precedents, significant judicial discretion required.
    Level 4 — COMPLEX_LITIGATION: Serious criminal offences, constitutional issues, novel legal questions, public interest litigation.
    """

    level: int = Field(ge=1, le=4, description="Resolution level integer: 1 to 4")
    name: ResolutionLevelName = Field(description="Resolution level name")
    confidence: float = Field(default=0.85, ge=0.0, le=1.0, description="Confidence score (0.0 to 1.0) in the routing decision.")
    reasoning: list[str] = Field(default_factory=list, description="Concise machine-readable reasons for selecting this routing level.")


# =============================================================================
# 2. STATUTE METADATA
# =============================================================================


class StatuteMetadata(BaseModel):
    """
    Metadata payload stored alongside each statute chunk in Qdrant.

    Every field that is None will be excluded from vector DB payload filters
    to avoid false negatives. Downstream code must handle None gracefully.
    """

    source_type: Literal[SourceType.STATUTE] = SourceType.STATUTE

    # Identity
    chunk_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique ID — traceable from LLM output back to source chunk.",
    )
    document_name: str = Field(description="Source filename, e.g. 'consumer_protection_act_2019.pdf'")
    chunk_index: int = Field(ge=0, description="Zero-based position of this chunk in the document.")
    total_chunks: int = Field(ge=1)

    # Act identification
    act_name: str = Field(description="Full act name, e.g. 'Consumer Protection Act 2019'")
    act_short: str = Field(description="Short identifier, e.g. 'CPA2019'")
    year: int = Field(ge=1800, le=2100)
    effective_date: date | None = Field(
        default=None,
        description="Date from which this version of the section is in force.",
    )
    amendment_version: str | None = Field(
        default=None,
        description="Amendment identifier if this chunk reflects an amended version, e.g. '2023 Amendment'",
    )

    # Section identification
    section: str = Field(description="Section identifier, e.g. '2(7)' or '35'")
    section_title: str = Field(description="Human-readable section heading")
    chapter: str | None = Field(default=None, description="Chapter number/label if applicable")
    chapter_title: str | None = Field(default=None)
    part: str | None = Field(default=None, description="Part label, e.g. 'Part III'")

    # Retrieval support
    jurisdiction: str = Field(default="India")
    tags: list[str] = Field(
        default_factory=list,
        description="Topic tags for coarse filtering, e.g. ['consumer', 'defect', 'remedy']",
    )

    model_config = {"populate_by_name": True}

    @field_validator("section")
    @classmethod
    def section_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("section cannot be empty")
        return v.strip()


# =============================================================================
# 3. PRECEDENT METADATA
# =============================================================================


class PrecedentMetadata(BaseModel):
    """
    Metadata payload stored alongside each precedent chunk in Qdrant.

    Captures everything needed for authority-aware reranking and citation output.
    """

    source_type: Literal[SourceType.PRECEDENT] = SourceType.PRECEDENT

    # Identity
    chunk_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    document_name: str
    chunk_index: int = Field(ge=0)
    total_chunks: int = Field(ge=1)

    # Case identity
    case_name: str = Field(description="e.g. 'M/s Reckitt Benckiser (India) Ltd v. Harish Bhargava'")
    court: CourtType
    court_name: str = Field(description="Full court name, e.g. 'Supreme Court of India'")
    year: int = Field(ge=1947, le=2100)
    citation: str = Field(description="e.g. 'AIR 2023 SC 1234' or '(2019) 9 SCC 1'")

    # Legal content
    legal_issues: list[str] = Field(
        description="List of legal questions decided in this case."
    )
    material_facts: str | None = Field(
        default=None,
        description="Brief summary of key facts — embedded in chunk text, mirrored here for reranking.",
    )
    holding: str | None = Field(
        default=None,
        description="What the court decided.",
    )
    ratio: str | None = Field(
        default=None,
        description="The binding legal principle (ratio decidendi).",
    )

    # Authority & relevance signals
    authority_level: float = Field(
        description="Numeric authority score from COURT_AUTHORITY_SCORES. Set automatically.",
        ge=0.0,
        le=1.0,
    )
    jurisdiction: str = Field(default="India")
    case_type: CaseType
    applicable_acts: list[str] = Field(
        description="Acts referred to in this judgment, e.g. ['Consumer Protection Act 2019']"
    )
    applicable_sections: list[str] = Field(
        description="Specific sections cited, e.g. ['Section 2(7)', 'Section 35']"
    )
    keywords: list[str] = Field(default_factory=list)

    model_config = {"populate_by_name": True}

    @model_validator(mode="before")
    @classmethod
    def set_authority_level(cls, data: dict[str, Any]) -> dict[str, Any]:
        """Auto-populate authority_level from court if not explicitly set."""
        if "authority_level" not in data and "court" in data:
            court = CourtType(data["court"])
            data["authority_level"] = COURT_AUTHORITY_SCORES.get(court, 0.2)
        return data


# =============================================================================
# 4. CHUNK MODELS
# =============================================================================


class StatuteChunk(BaseModel):
    """A statute text chunk ready for embedding and vector DB insertion."""

    text: str = Field(description="The chunk's clean plain text (one section).")
    metadata: StatuteMetadata
    content_hash: str = Field(
        description="SHA-256 of text — used by the embedding cache to skip unchanged chunks.",
    )


class PrecedentChunk(BaseModel):
    """A precedent text chunk ready for embedding and vector DB insertion."""

    text: str = Field(description="The chunk's clean plain text.")
    metadata: PrecedentMetadata
    content_hash: str


# Discriminated union — Pydantic resolves which model to use from source_type.
AnyChunk = Annotated[
    Union[StatuteChunk, PrecedentChunk],
    Field(discriminator="source_type"),
]


# =============================================================================
# 5. CASE GRAPH
# =============================================================================


class Party(BaseModel):
    name: str
    role: str = Field(description="e.g. 'complainant', 'respondent', 'accused', 'plaintiff'")
    description: str | None = None


class CaseGraph(BaseModel):
    """
    Structured representation of a case — output from the upstream extraction layer.
    This is the primary input to the Legal Knowledge Layer.
    """

    case_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    case_type: CaseType
    jurisdiction: str = Field(default="India")

    parties: list[Party] = Field(default_factory=list)
    facts: list[str] = Field(
        description="Key factual assertions extracted from case documents."
    )
    legal_issues: list[str] = Field(
        description="Legal questions identified by upstream extraction."
    )

    # Hints from upstream — used to bias retrieval filters (not hard constraints)
    applicable_acts_hint: list[str] = Field(
        default_factory=list,
        description="Acts the upstream layer thinks are relevant. Used as soft retrieval filter.",
    )
    applicable_sections_hint: list[str] = Field(default_factory=list)

    relief_sought: str | None = None
    date_of_incident: date | None = None
    documents_submitted: list[str] = Field(
        default_factory=list,
        description="List of submitted document types, e.g. ['FIR', 'Consumer Complaint', 'Invoice']",
    )
    additional_context: dict[str, Any] = Field(default_factory=dict)


# =============================================================================
# 6. RETRIEVAL MODELS
# =============================================================================


class RetrievalResult(BaseModel):
    """A single result returned by the vector store search."""

    chunk_id: str
    score: float = Field(ge=0.0, le=1.0, description="Hybrid search score (normalised 0–1).")
    source_type: SourceType
    text: str
    metadata: StatuteMetadata | PrecedentMetadata

    @field_validator("metadata", mode="before")
    @classmethod
    def parse_metadata(cls, v: Any) -> StatuteMetadata | PrecedentMetadata:
        if isinstance(v, (StatuteMetadata, PrecedentMetadata)):
            return v
        src = v.get("source_type")
        if src == SourceType.STATUTE or src == "statute":
            return StatuteMetadata(**v)
        return PrecedentMetadata(**v)


class RetrievalResponse(BaseModel):
    """Combined statute + precedent retrieval results for a case."""

    case_id: str
    statutes: list[RetrievalResult] = Field(default_factory=list)
    precedents: list[RetrievalResult] = Field(default_factory=list)
    queries_used: list[str] = Field(
        default_factory=list,
        description="The generated queries that produced these results — useful for debugging.",
    )


# =============================================================================
# 7. RERANKING MODELS
# =============================================================================


class RerankScoreBreakdown(BaseModel):
    """Component scores for a single precedent after reranking."""

    similarity: float
    authority: float
    issue_match: float
    recency: float
    section_overlap: float
    composite: float = Field(description="Weighted sum — the final ranking score.")


class RankedPrecedent(BaseModel):
    """A precedent result annotated with its full rerank score breakdown."""

    retrieval_result: RetrievalResult
    rerank: RerankScoreBreakdown


# =============================================================================
# 8. LLM OUTPUT — GEMMA JSON CONTRACT
# =============================================================================


class StatuteReference(BaseModel):
    """A statute cited in Gemma's reasoning output."""

    act_name: str
    act_short: str
    section: str
    section_title: str
    chunk_id: str = Field(description="Must match a chunk_id in the retrieved statute set.")
    relevance: str = Field(default="", description="One-sentence explanation of why this section applies.")


class PrecedentReference(BaseModel):
    """A precedent cited in Gemma's reasoning output."""

    case_name: str
    court: str
    citation: str
    year: int
    chunk_id: str = Field(description="Must match a chunk_id in the retrieved precedent set.")
    relevance: str = Field(default="", description="How this precedent supports the reasoning.")
    authority_level: float = Field(default=0.8, ge=0.0, le=1.0)


class ReasoningStep(BaseModel):
    """One step in the chain-of-legal-reasoning Gemma produces."""

    issue: str = Field(description="The specific legal sub-question being addressed.")
    analysis: str = Field(description="Gemma's analysis, grounded only in retrieved sources.")
    applicable_statute_chunk_ids: list[str] = Field(default_factory=list)
    applicable_precedent_chunk_ids: list[str] = Field(default_factory=list)
    conclusion: str = Field(default="")


class LegalOutput(BaseModel):
    """
    The complete structured output Gemma must produce.

    This model is also used to generate the JSON schema injected into
    Gemma's strict output prompt (see prompts.py, Module 12).

    Hard rules enforced by verifier.py (not just prompted):
      - Every chunk_id in statute_references must exist in retrieved statutes.
      - Every chunk_id in precedent_references must exist in retrieved precedents.
      - confidence < settings.min_confidence_threshold → status = INSUFFICIENT_EVIDENCE
      - Empty retrieved set → status = NO_MATCHING_LAW
    """

    status: LegalOutputStatus
    case_id: str

    applicable_statutes: list[StatuteReference] = Field(default_factory=list)
    applicable_precedents: list[PrecedentReference] = Field(default_factory=list)
    legal_issues: list[str] = Field(
        description="Restated legal issues after retrieval-grounded analysis."
    )
    reasoning: list[ReasoningStep] = Field(default_factory=list)
    contradictions: list[str] = Field(
        default_factory=list,
        description="Any conflicts between cited statutes or precedents.",
    )
    resolution_level: ResolutionLevelDecision = Field(
        description="Structured NyayaFlow Resolution Level triage routing decision."
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Gemma's self-assessed confidence that retrieved sources fully cover the issues.",
    )
    relief_available: bool | None = Field(
        default=None,
        description="Whether the facts support a viable legal remedy.",
    )
    recommended_forum: str | None = Field(
        default=None,
        description="e.g. 'District Consumer Commission', 'High Court'",
    )
    # All chunk_ids actually used — verifier checks these exist
    source_chunk_ids: list[str] = Field(
        default_factory=list,
        description="Every statute + precedent chunk_id referenced anywhere in this output.",
    )
    error_message: str | None = Field(
        default=None,
        description="Populated when status is not SUCCESS.",
    )


# =============================================================================
# 9. VERIFIER OUTPUT
# =============================================================================


class CitationVerdict(BaseModel):
    chunk_id: str
    found_in_retrieved: bool
    issue: str | None = None


class VerificationResult(BaseModel):
    """
    Output from verifier.py after checking LegalOutput against retrieved chunks.
    """

    passed: bool
    legal_output: LegalOutput  # may be modified (e.g. status changed to INSUFFICIENT_EVIDENCE)
    citation_verdicts: list[CitationVerdict] = Field(default_factory=list)
    groundedness_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Fraction of output claims that map to a retrieved chunk.",
    )
    issues_found: list[str] = Field(
        default_factory=list,
        description="Human-readable list of verification failures.",
    )


# =============================================================================
# 10. API REQUEST / RESPONSE MODELS
# =============================================================================


class IngestRequest(BaseModel):
    path: str = Field(description="Absolute or relative path to a file or directory.")
    doc_type: DocumentType
    recursive: bool = Field(
        default=True,
        description="If path is a directory, recurse into subdirectories.",
    )


class IngestResponse(BaseModel):
    chunks_ingested: int
    chunks_skipped: int
    files_processed: int
    errors: list[str] = Field(default_factory=list)


class RetrieveRequest(BaseModel):
    case_graph: CaseGraph
    top_k_statutes: int | None = None
    top_k_precedents: int | None = None


class AnalyzeRequest(BaseModel):
    case_graph: CaseGraph
    include_retrieval_summary: bool = Field(
        default=False,
        description="Whether to include full text of all retrieved chunks in response (default: False).",
    )


class AnalyzeResponse(BaseModel):
    verification: VerificationResult
    retrieval_summary: RetrievalResponse | None = None
