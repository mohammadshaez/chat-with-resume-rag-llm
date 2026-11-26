"""Entry point for the offline pipeline.

Usage:
    python -m ingestion.build_index
"""
from __future__ import annotations

from app.config import settings
from ingestion.embedder import build_vectorstore
from ingestion.loaders import load_documents
from ingestion.splitter import split_documents


def main() -> None:
    print(f"1/3  Loading from {settings.raw_data_dir}")
    docs = load_documents(settings.raw_data_dir)
    print(f"     -> {len(docs)} documents\n")

    print(
        f"2/3  Splitting (chunk_size={settings.chunk_size}, "
        f"overlap={settings.chunk_overlap})"
    )
    splits = split_documents(docs, settings.chunk_size, settings.chunk_overlap)
    print(f"     -> {len(splits)} chunks\n")

    print(f"3/3  Embedding + persisting to {settings.vectorstore_dir}")
    build_vectorstore(splits, settings.vectorstore_dir)
    print("     -> done\n")

    print(f"OK. {len(splits)} chunks in {settings.vectorstore_dir}")
    print("Verify: python -m ingestion.verify")


if __name__ == "__main__":
    main()