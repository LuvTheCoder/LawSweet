"""
config.py — Centralised, type-validated settings for NyayaFlow Legal Knowledge Layer.

Every configurable value lives here. No magic strings anywhere else in the codebase.
Values are loaded from environment variables or the .env file at project root.

Usage:
    from backend.config import settings
    print(settings.ollama_model)
"""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root = two levels up from this file (backend/ → nyayaflow-legal-knowledge-layer/)
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # silently ignore unknown env vars — don't crash on unrelated vars
    )

    # -------------------------------------------------------------------------
    # Paths — all derived from BASE_DIR so the project is relocatable
    # -------------------------------------------------------------------------
    data_dir: Path = Field(default=BASE_DIR / "data")
    raw_statutes_dir: Path = Field(default=BASE_DIR / "data" / "raw" / "statutes")
    raw_precedents_dir: Path = Field(default=BASE_DIR / "data" / "raw" / "precedents")
    processed_dir: Path = Field(default=BASE_DIR / "data" / "processed")
    vectorstore_dir: Path = Field(default=BASE_DIR / "data" / "vectorstore")
    embedding_cache_dir: Path = Field(default=BASE_DIR / "data" / ".embedding_cache")

    # -------------------------------------------------------------------------
    # Embedding Model
    # BAAI/bge-small-en-v1.5: 33M params, 384-dim, ~130 MB RAM.
    # Best quality/size tradeoff when Gemma is running simultaneously on a laptop.
    # Swap to "BAAI/bge-base-en-v1.5" (768-dim) if you have spare RAM.
    # -------------------------------------------------------------------------
    embedding_model_name: str = Field(
        default="BAAI/bge-small-en-v1.5",
        description="HuggingFace sentence-transformers model ID.",
    )
    embedding_dimension: int = Field(
        default=384,
        description="Must match the chosen model's output dimension.",
    )
    embedding_batch_size: int = Field(
        default=32,
        description="Chunks per forward pass during ingestion. Reduce if OOM.",
    )

    # -------------------------------------------------------------------------
    # Vector Database — Qdrant (local file mode, no Docker required)
    # -------------------------------------------------------------------------
    qdrant_use_local: bool = Field(
        default=True,
        description=(
            "True → write to qdrant_local_path (no server). "
            "False → connect to qdrant_host:qdrant_port (Docker / cloud)."
        ),
    )
    qdrant_local_path: Path = Field(default=BASE_DIR / "data" / "vectorstore")
    qdrant_host: str = Field(default="localhost")
    qdrant_port: int = Field(default=6333)
    qdrant_statutes_collection: str = Field(default="nyayaflow_statutes")
    qdrant_precedents_collection: str = Field(default="nyayaflow_precedents")

    # -------------------------------------------------------------------------
    # Retrieval
    # -------------------------------------------------------------------------
    retrieval_top_k_statutes: int = Field(
        default=10,
        description="Candidates fetched from vector DB before reranking.",
    )
    retrieval_top_k_precedents: int = Field(
        default=10,
        description="Candidates fetched from vector DB before reranking.",
    )
    retrieval_final_top_k: int = Field(
        default=5,
        description="Documents passed to the Context Builder after reranking.",
    )
    hybrid_alpha: float = Field(
        default=0.7,
        description=(
            "Blend weight for dense vs sparse in hybrid search. "
            "0.7 = 70% dense + 30% BM25. Legal text benefits from BM25 for "
            "exact section numbers and defined terms."
        ),
    )

    # -------------------------------------------------------------------------
    # Precedent Reranking Weights (must sum to 1.0)
    # -------------------------------------------------------------------------
    rerank_weight_similarity: float = Field(default=0.35)
    rerank_weight_authority: float = Field(default=0.25)
    rerank_weight_issue_match: float = Field(default=0.20)
    rerank_weight_recency: float = Field(default=0.10)
    rerank_weight_section_overlap: float = Field(default=0.10)

    # -------------------------------------------------------------------------
    # LLM — Gemma via Ollama
    # -------------------------------------------------------------------------
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(
        default="gemma3:4b",
        description="Ollama model tag. Use 'gemma3:4b' for 8 GB RAM laptops.",
    )
    ollama_timeout_seconds: int = Field(default=120)
    llm_temperature: float = Field(
        default=0.1,
        description="Near-zero temperature for deterministic legal reasoning.",
    )
    llm_max_context_tokens: int = Field(
        default=6000,
        description=(
            "Hard budget for the assembled context passed to Gemma. "
            "Context Builder trims to stay under this limit."
        ),
    )

    # -------------------------------------------------------------------------
    # Confidence & Hallucination Guard
    # -------------------------------------------------------------------------
    min_confidence_threshold: float = Field(
        default=0.40,
        description=(
            "If Gemma's self-reported confidence falls below this, "
            "the Verifier forces an INSUFFICIENT_EVIDENCE response."
        ),
    )
    min_retrieved_chunks: int = Field(
        default=1,
        description=(
            "If retrieval returns fewer chunks than this, "
            "skip LLM call and return NO_MATCHING_LAW."
        ),
    )

    # -------------------------------------------------------------------------
    # FastAPI / Server
    # -------------------------------------------------------------------------
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_debug: bool = Field(default=False)
    log_level: str = Field(default="INFO")


# Single shared instance — import this everywhere.
settings = Settings()
