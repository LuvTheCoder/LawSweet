"""
Retrieval module: embeddings, vector database, hybrid search, reranking, context assembly, evaluation.
"""
from backend.retrieval.context_builder import build_context
from backend.retrieval.embeddings import get_embedding_model
from backend.retrieval.evaluation import mrr, precision_at_k, recall_at_k
from backend.retrieval.rerank import rerank_precedents
from backend.retrieval.retrieve import retrieve, retrieve_precedents, retrieve_statutes
from backend.retrieval.vectorstore import get_vector_store

__all__ = [
    "get_embedding_model",
    "get_vector_store",
    "rerank_precedents",
    "retrieve",
    "retrieve_statutes",
    "retrieve_precedents",
    "build_context",
    "precision_at_k",
    "recall_at_k",
    "mrr",
]
