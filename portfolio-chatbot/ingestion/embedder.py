"""Build and load the persistent Chroma vector store."""
from __future__ import annotations

import shutil
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore
from langchain_openai import OpenAIEmbeddings

from app.config import settings

COLLECTION_NAME = "portfolio"


def _embeddings() -> OpenAIEmbeddings:
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.openai_api_key,
    )


def _clean_persist_dir(persist_dir: Path) -> None:
    """Wipe stale Chroma files so rebuilds don't duplicate chunks."""
    if not persist_dir.exists():
        return
    for item in persist_dir.iterdir():
        if item.name == ".gitkeep":
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()


def build_vectorstore(
    splits: list[Document],
    persist_dir: str | Path,
) -> VectorStore:
    """Embed splits and persist to Chroma. Always a fresh rebuild."""
    persist_dir = Path(persist_dir)
    persist_dir.mkdir(parents=True, exist_ok=True)
    _clean_persist_dir(persist_dir)

    return Chroma.from_documents(
        documents=splits,
        embedding=_embeddings(),
        collection_name=COLLECTION_NAME,
        persist_directory=str(persist_dir),
        collection_metadata={"hnsw:space": "cosine"},
    )


def load_vectorstore(persist_dir: str | Path) -> VectorStore:
    """Load an existing Chroma store for read-only querying."""
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=_embeddings(),
        persist_directory=str(persist_dir),
    )