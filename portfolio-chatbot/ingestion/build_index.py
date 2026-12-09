"""Entry point for the offline pipeline.

Usage:
    python3 -m ingestion.build_index [--no-web]
"""
from __future__ import annotations

import argparse
import hashlib
from collections import Counter

from langchain_core.documents import Document

from app.config import settings
from ingestion.embedder import build_vectorstore
from ingestion.loaders import load_all
from ingestion.splitter import split_documents


def _dedupe_docs_by_url(docs: list[Document]) -> list[Document]:
    """Deduplicate web documents by canonical URL while preserving order."""
    seen_urls: set[str] = set()
    deduped: list[Document] = []
    for doc in docs:
        if doc.metadata.get("source") == "web":
            url = str(doc.metadata.get("url", ""))
            if url in seen_urls:
                continue
            seen_urls.add(url)
        deduped.append(doc)
    return deduped


def _dedupe_chunks(chunks: list[Document]) -> list[Document]:
    """Deduplicate near-identical chunks by hashing page_content[:200] + path."""
    seen_hashes: set[str] = set()
    deduped: list[Document] = []
    for chunk in chunks:
        path = str(chunk.metadata.get("path", chunk.metadata.get("source", "")))
        key = f"{chunk.page_content[:200]}|{path}".encode("utf-8")
        digest = hashlib.sha256(key).hexdigest()
        if digest in seen_hashes:
            continue
        seen_hashes.add(digest)
        deduped.append(chunk)
    return deduped


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the portfolio vector store.")
    parser.add_argument(
        "--no-web",
        action="store_true",
        help="Skip crawling the live website (fast local-only rebuild).",
    )
    args = parser.parse_args()

    print(f"1/3  Loading from {settings.raw_data_dir} (include_web={not args.no_web})")
    docs = load_all(settings.raw_data_dir, include_web=not args.no_web)
    docs = _dedupe_docs_by_url(docs)
    print(f"     -> {len(docs)} documents\n")

    print(
        f"2/3  Splitting (chunk_size={settings.chunk_size}, "
        f"overlap={settings.chunk_overlap})"
    )
    splits = split_documents(docs, settings.chunk_size, settings.chunk_overlap)
    splits = _dedupe_chunks(splits)
    print(f"     -> {len(splits)} chunks\n")

    if not splits:
        # An empty store makes the bot refuse every question, so fail the
        # build (and the deploy) instead of shipping it.
        raise SystemExit(
            "ERROR: no chunks to index. Check data/raw/ and WEBSITE_BASE_URL."
        )

    print(f"3/3  Embedding + persisting to {settings.vectorstore_dir}")
    build_vectorstore(splits, settings.vectorstore_dir)
    print("     -> done\n")

    counts = Counter(str(d.metadata.get("source", "?")) for d in docs)
    parts = [
        f"{src}: {n} {'doc' if n == 1 else 'docs'}"
        for src, n in counts.items()
    ]
    parts.append(f"{len(splits)} chunks")
    print(" | ".join(parts))
    print("Verify: python3 -m ingestion.verify")


if __name__ == "__main__":
    main()
