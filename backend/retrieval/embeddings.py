"""
embeddings.py — Embedding model wrapper with persistent cache and batched encoding.

Public API:
    model = get_embedding_model()           # singleton, loads once
    vectors = model.encode(texts)           # document embedding (batched, cached)
    query_vec = model.encode_query(query)   # query embedding (with BGE prefix)

Model: BAAI/bge-small-en-v1.5 (default, configurable in settings)
  - 33M params, 384-dim output
  - Vectors are L2-normalised at encode time → cosine sim = dot product in Qdrant

Cache:
  - Location: settings.embedding_cache_dir / embedding_cache.pkl
  - Key: SHA-256 content_hash (from metadata.py, no redundant rehashing)
  - Value: vector stored as list[float] to avoid numpy version pickle issues
  - Saved to disk after every encode() batch that produces new embeddings
  - Re-ingesting the same document skips encoding for unchanged chunks

BGE query prefix (critical):
  BGE models use asymmetric retrieval. Queries must be prefixed with:
    "Represent this sentence for searching relevant passages: "
  Documents must NOT use this prefix.
  encode() → documents (no prefix)
  encode_query() → queries (prefix added automatically)
"""

import hashlib
import pickle
from pathlib import Path
from typing import Sequence

import numpy as np

from backend.core.config import settings
from backend.core.logger import get_logger

log = get_logger(__name__)

# BGE-family models that require the asymmetric query prefix.
_BGE_MODELS: frozenset[str] = frozenset(
    {
        "BAAI/bge-small-en-v1.5",
        "BAAI/bge-base-en-v1.5",
        "BAAI/bge-large-en-v1.5",
        "BAAI/bge-m3",
    }
)

_BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_CACHE_FILENAME = "embedding_cache.pkl"


# =============================================================================
# EmbeddingModel
# =============================================================================


class EmbeddingModel:
    """
    Singleton wrapper around a sentence-transformers model.

    Do not instantiate directly — use get_embedding_model() to get the shared
    instance. Model loading takes 3-10 seconds; it should happen once at app
    startup, not on every request.
    """

    def __init__(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise ImportError(
                "sentence-transformers is required: pip install sentence-transformers"
            )

        model_name = settings.embedding_model_name
        log.info(f"Loading embedding model: {model_name} ...")

        # device=None lets sentence-transformers auto-detect CPU/GPU.
        # On a laptop with Gemma running, CPU is the safe default.
        self._model = SentenceTransformer(model_name, device=None)
        self._model_name = model_name
        self._use_query_prefix: bool = model_name in _BGE_MODELS

        self._cache_path: Path = settings.embedding_cache_dir / _CACHE_FILENAME
        self._cache: dict[str, list[float]] = self._load_cache()

        log.info(
            f"Embedding model ready | dim={settings.embedding_dimension} | "
            f"cached={len(self._cache)} | query_prefix={self._use_query_prefix}"
        )

    # ── Cache I/O ──────────────────────────────────────────────────────────────

    def _load_cache(self) -> dict[str, list[float]]:
        settings.embedding_cache_dir.mkdir(parents=True, exist_ok=True)
        if self._cache_path.exists():
            try:
                with open(self._cache_path, "rb") as f:
                    cache: dict[str, list[float]] = pickle.load(f)
                log.info(f"Embedding cache loaded: {len(cache)} entries")
                return cache
            except Exception as exc:
                log.warning(f"Cache unreadable, starting fresh: {exc}")
        return {}

    def _save_cache(self) -> None:
        with open(self._cache_path, "wb") as f:
            pickle.dump(self._cache, f, protocol=pickle.HIGHEST_PROTOCOL)
        log.debug(f"Cache saved: {len(self._cache)} entries → {self._cache_path}")

    # ── Encoding ───────────────────────────────────────────────────────────────

    def encode(
        self,
        texts: Sequence[str],
        content_hashes: Sequence[str] | None = None,
        show_progress: bool = False,
    ) -> np.ndarray:
        """
        Encode a sequence of document texts to embedding vectors.

        Cache-aware: texts whose content_hash is already in the cache are
        served from disk without calling the model.

        Args:
            texts:           Sequence of chunk texts to embed.
            content_hashes:  Pre-computed SHA-256 hashes (from StatuteChunk /
                             PrecedentChunk .content_hash). If provided, used
                             as cache keys — avoids redundant hashing.
                             If None, hashes are computed internally.
            show_progress:   Show tqdm progress bar during encoding.

        Returns:
            np.ndarray of shape (len(texts), settings.embedding_dimension),
            dtype float32, L2-normalised.
        """
        texts_list = list(texts)
        n = len(texts_list)

        if n == 0:
            return np.zeros(
                (0, settings.embedding_dimension), dtype=np.float32
            )

        # Build cache keys
        if content_hashes is not None:
            keys = list(content_hashes)
        else:
            keys = [
                hashlib.sha256(t.encode("utf-8")).hexdigest() for t in texts_list
            ]

        result = np.zeros((n, settings.embedding_dimension), dtype=np.float32)
        uncached_idx: list[int] = []
        uncached_texts: list[str] = []

        # Cache lookup pass
        for i, (text, key) in enumerate(zip(texts_list, keys)):
            if key in self._cache:
                result[i] = np.array(self._cache[key], dtype=np.float32)
            else:
                uncached_idx.append(i)
                uncached_texts.append(text)

        cache_hits = n - len(uncached_idx)
        if uncached_idx:
            log.info(
                f"Encoding {len(uncached_texts)} new texts "
                f"({cache_hits} served from cache)"
            )
            new_vectors = self._encode_batch(uncached_texts, show_progress)

            for list_pos, (doc_idx, vec) in enumerate(
                zip(uncached_idx, new_vectors)
            ):
                result[doc_idx] = vec
                self._cache[keys[doc_idx]] = vec.tolist()

            self._save_cache()
        else:
            log.debug(f"All {n} texts served from embedding cache")

        return result

    def _encode_batch(
        self, texts: list[str], show_progress: bool
    ) -> np.ndarray:
        """
        Call the model in batches of settings.embedding_batch_size.
        Returns np.ndarray shape (len(texts), dim), float32, normalised.
        """
        try:
            from tqdm import tqdm
        except ImportError:
            tqdm = None  # type: ignore[assignment]

        batch_size = settings.embedding_batch_size
        batches = [
            texts[i : i + batch_size] for i in range(0, len(texts), batch_size)
        ]

        all_vecs: list[np.ndarray] = []
        iterator = (
            tqdm(batches, desc="Embedding", unit="batch")
            if show_progress and tqdm is not None
            else batches
        )

        for batch in iterator:
            vecs = self._model.encode(
                batch,
                batch_size=batch_size,
                normalize_embeddings=True,   # L2-norm → cosine = dot product
                show_progress_bar=False,
                convert_to_numpy=True,
            )
            all_vecs.append(vecs.astype(np.float32))

        return np.vstack(all_vecs)

    def encode_query(self, query: str) -> np.ndarray:
        """
        Encode a single retrieval query to a vector.

        BGE models use asymmetric retrieval: query vectors and document vectors
        live in different sub-spaces unless the query prefix is applied here.
        Omitting this prefix silently reduces retrieval quality.

        Args:
            query: The raw query string (no prefix needed — added here).

        Returns:
            np.ndarray of shape (embedding_dimension,), float32, L2-normalised.
        """
        if self._use_query_prefix:
            query = _BGE_QUERY_PREFIX + query

        vec = self._model.encode(
            query,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return vec.astype(np.float32)

    # ── Properties & utilities ────────────────────────────────────────────────

    @property
    def dimension(self) -> int:
        """Embedding output dimension (must match settings.embedding_dimension)."""
        return settings.embedding_dimension

    @property
    def model_name(self) -> str:
        return self._model_name

    def cache_stats(self) -> dict[str, int | str]:
        """Return human-readable cache statistics."""
        size_bytes = (
            self._cache_path.stat().st_size if self._cache_path.exists() else 0
        )
        return {
            "cached_vectors": len(self._cache),
            "cache_file": str(self._cache_path),
            "cache_size_mb": round(size_bytes / 1_048_576, 2),
        }

    def clear_cache(self) -> None:
        """
        Delete all cached embeddings and reset in-memory cache.
        Use with caution — forces full re-embedding on next ingest run.
        """
        self._cache.clear()
        if self._cache_path.exists():
            self._cache_path.unlink()
        log.warning("Embedding cache cleared.")


# =============================================================================
# Singleton access
# =============================================================================

_instance: EmbeddingModel | None = None


def get_embedding_model() -> EmbeddingModel:
    """
    Return the shared EmbeddingModel instance (loaded lazily on first call).

    This is the only function other modules should call. The model is loaded
    once and reused for the lifetime of the process.
    """
    global _instance
    if _instance is None:
        _instance = EmbeddingModel()
    return _instance
