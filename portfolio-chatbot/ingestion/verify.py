"""Smoke test the vector store.

Usage:
    python3 -m ingestion.verify
"""
from __future__ import annotations

from app.config import settings
from ingestion.embedder import load_vectorstore

QUERIES = ["langchain", "fastapi", "experience", "python"]


def main() -> None:
    print(f"Loading store from {settings.vectorstore_dir}")
    store = load_vectorstore(settings.vectorstore_dir)

    ids = store.get()["ids"]
    print(f"Collection size: {len(ids)} chunks\n")

    if not ids:
        raise SystemExit("Store is empty. Run: python3 -m ingestion.build_index")

    for q in QUERIES:
        print(f"--- query: {q!r} ---")
        results = store.similarity_search_with_relevance_scores(
            q, k=settings.retrieval_k
        )
        for doc, score in results:
            src = doc.metadata.get("source", "?")
            page = doc.metadata.get("page")
            page_s = f"p{page}" if page is not None else "-"
            preview = doc.page_content.replace("\n", " ")[:80]
            print(f"  [{score:.3f}] {src} {page_s} :: {preview}")
        print()


if __name__ == "__main__":
    main()
