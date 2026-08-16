"""
vectorstore.py — Qdrant vector store with hybrid dense+BM25 search.
"""
import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
import numpy as np
from backend.core.config import settings
from backend.core.logger import get_logger

log = get_logger(__name__)
_TEXT_INDEX_FILE = "text_index.json"


class VectorStore(ABC):
    @abstractmethod
    def upsert_batch(self, collection: str, chunk_ids: list[str], vectors: np.ndarray, payloads: list[dict[str, Any]]) -> None: ...
    @abstractmethod
    def search(self, collection: str, query_vector: np.ndarray, top_k: int, filters: dict[str, Any] | None = None, query_text: str | None = None) -> list[dict[str, Any]]: ...
    @abstractmethod
    def delete_collection(self, collection: str) -> None: ...
    @abstractmethod
    def collection_count(self, collection: str) -> int: ...


class QdrantVectorStore(VectorStore):
    def __init__(self) -> None:
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, VectorParams
        except ImportError:
            raise ImportError("pip install qdrant-client")

        settings.qdrant_local_path.mkdir(parents=True, exist_ok=True)

        if settings.qdrant_use_local:
            self._client = QdrantClient(path=str(settings.qdrant_local_path))
        else:
            self._client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)

        self._text_index_path = settings.qdrant_local_path / _TEXT_INDEX_FILE
        self._text_index: dict[str, dict[str, str]] = self._load_text_index()

        for col in (settings.qdrant_statutes_collection, settings.qdrant_precedents_collection):
            self._ensure_collection(col)

        log.info("QdrantVectorStore ready (local=%s)", settings.qdrant_use_local)

    # ── Collection management ──────────────────────────────────────────────────

    def _ensure_collection(self, name: str) -> None:
        from qdrant_client.models import Distance, VectorParams
        try:
            self._client.get_collection(name)
        except Exception:
            self._client.create_collection(
                collection_name=name,
                vectors_config=VectorParams(size=settings.embedding_dimension, distance=Distance.COSINE),
            )
            log.info("Created collection: %s", name)

    def delete_collection(self, collection: str) -> None:
        try:
            self._client.delete_collection(collection)
        except Exception:
            pass
        self._ensure_collection(collection)
        self._text_index.pop(collection, None)
        self._save_text_index()
        log.info("Reset collection: %s", collection)

    def collection_count(self, collection: str) -> int:
        try:
            return self._client.count(collection_name=collection).count
        except Exception:
            return 0

    # ── Text index (BM25) ─────────────────────────────────────────────────────

    def _load_text_index(self) -> dict[str, dict[str, str]]:
        if self._text_index_path.exists():
            try:
                return json.loads(self._text_index_path.read_text("utf-8"))
            except Exception:
                pass
        return {}

    def _save_text_index(self) -> None:
        self._text_index_path.write_text(json.dumps(self._text_index), encoding="utf-8")

    # ── Upsert ────────────────────────────────────────────────────────────────

    def upsert_batch(self, collection: str, chunk_ids: list[str], vectors: np.ndarray, payloads: list[dict[str, Any]]) -> None:
        from qdrant_client.models import PointStruct

        points = [
            PointStruct(id=chunk_ids[i], vector=vectors[i].tolist(), payload={**payloads[i], "_chunk_id": chunk_ids[i]})
            for i in range(len(chunk_ids))
        ]
        self._client.upsert(collection_name=collection, points=points)

        # Update text index for BM25
        col_index = self._text_index.setdefault(collection, {})
        for cid, payload in zip(chunk_ids, payloads):
            col_index[cid] = payload.get("text", "")
        self._save_text_index()
        log.info("Upserted %d points into '%s'", len(chunk_ids), collection)

    # ── Search ────────────────────────────────────────────────────────────────

    def search(self, collection: str, query_vector: np.ndarray, top_k: int, filters: dict[str, Any] | None = None, query_text: str | None = None) -> list[dict[str, Any]]:
        from qdrant_client.models import Filter, FieldCondition, MatchValue

        qdrant_filter = None
        if filters:
            conditions = [FieldCondition(key=k, match=MatchValue(value=v)) for k, v in filters.items()]
            qdrant_filter = Filter(must=conditions)

        fetch_k = min(top_k * 4, 100)
        res = self._client.query_points(
            collection_name=collection,
            query=query_vector.tolist(),
            limit=fetch_k,
            query_filter=qdrant_filter,
            with_payload=True,
        )
        results = res.points

        if not results:
            return []

        # Hybrid re-ranking with BM25
        if query_text and len(results) > 1:
            return self._hybrid_rerank(results, query_text, top_k, collection)

        return [
            {"chunk_id": r.payload.get("_chunk_id", str(r.id)), "score": r.score, "payload": r.payload, "text": r.payload.get("text", "")}
            for r in results[:top_k]
        ]

    def _hybrid_rerank(self, dense_results: list, query_text: str, top_k: int, collection: str) -> list[dict[str, Any]]:
        try:
            # pyrefly: ignore [missing-import]
            from rank_bm25 import BM25Okapi
        except ImportError:
            log.warning("rank_bm25 not installed — using dense-only search")
            return [{"chunk_id": r.payload.get("_chunk_id", str(r.id)), "score": r.score, "payload": r.payload, "text": r.payload.get("text", "")} for r in dense_results[:top_k]]

        col_index = self._text_index.get(collection, {})
        result_ids = [r.payload.get("_chunk_id", str(r.id)) for r in dense_results]

        # BM25 over only the retrieved candidates (fast, avoids full-corpus scan)
        texts = [col_index.get(cid, r.payload.get("text", "")) for cid, r in zip(result_ids, dense_results)]
        tokenized = [t.lower().split() for t in texts]

        if not any(tokenized):
            return [{"chunk_id": r.payload.get("_chunk_id", str(r.id)), "score": r.score, "payload": r.payload, "text": texts[i]} for i, r in enumerate(dense_results[:top_k])]

        bm25 = BM25Okapi(tokenized)
        bm25_scores = bm25.get_scores(query_text.lower().split())

        # Normalise BM25 to [0,1]
        bm25_max = max(bm25_scores) if max(bm25_scores) > 0 else 1.0
        bm25_norm = [s / bm25_max for s in bm25_scores]

        alpha = settings.hybrid_alpha
        combined = [
            {"chunk_id": rid, "score": alpha * r.score + (1 - alpha) * bm25_norm[i], "payload": r.payload, "text": texts[i]}
            for i, (rid, r) in enumerate(zip(result_ids, dense_results))
        ]
        combined.sort(key=lambda x: x["score"], reverse=True)
        return combined[:top_k]


_store: QdrantVectorStore | None = None

def get_vector_store() -> QdrantVectorStore:
    global _store
    if _store is None:
        _store = QdrantVectorStore()
    return _store
