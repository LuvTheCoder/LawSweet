"""
evaluate_retrieval.py — Run retrieval evaluation suite against the demo corpus.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.core.config import settings
from backend.retrieval.embeddings import get_embedding_model
from backend.retrieval.evaluation import mrr, precision_at_k, recall_at_k
from backend.retrieval.vectorstore import get_vector_store


def evaluate_sample_queries():
    store = get_vector_store()
    model = get_embedding_model()

    print("=" * 60)
    print(" NyayaFlow Legal Knowledge Layer — Retrieval Evaluation")
    print("=" * 60)

    test_queries = [
        {"query": "deficiency of service by e-commerce platform", "target_collection": settings.qdrant_precedents_collection},
        {"query": "definition of seller under Consumer Protection Act 2019", "target_collection": settings.qdrant_statutes_collection},
        {"query": "cheating by personation online fraud", "target_collection": settings.qdrant_precedents_collection},
        {"query": "RTI disclosure of tender documents", "target_collection": settings.qdrant_precedents_collection},
    ]

    for item in test_queries:
        q = item["query"]
        coll = item["target_collection"]
        vec = model.encode_query(q)
        results = store.search(coll, vec, top_k=5, query_text=q)

        print(f"\nQuery: '{q}' (Collection: {coll})")
        print(f"Retrieved {len(results)} chunks:")
        for idx, r in enumerate(results[:3], 1):
            chunk_id = r.get("chunk_id", "")
            score = round(r.get("score", 0.0), 4)
            doc_name = r.get("payload", {}).get("document_name", "N/A")
            title = r.get("payload", {}).get("section_title") or r.get("payload", {}).get("case_name") or "N/A"
            print(f"  {idx}. [Score: {score}] {doc_name} | {title} (ID: {chunk_id[:8]}...)")

    print("\n" + "=" * 60)
    print(" Evaluation Completed Successfully!")
    print("=" * 60)

if __name__ == "__main__":
    evaluate_sample_queries()
