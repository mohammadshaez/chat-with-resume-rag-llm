"""Load raw sources into LangChain Documents with clean metadata."""
from __future__ import annotations

import re
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document

# Never ingest these — they're scaffolding, not content
SKIP_NAMES = {".gitkeep", "README.md", ".DS_Store"}


def load_documents(raw_dir: Path) -> list[Document]:
    """Load every supported file in raw_dir.

    Returns Documents with metadata={"source": <filename>, "page": <int>}.
    Supports .pdf (per-page), .txt/.md (whole file, page=0).
    """
    raw_dir = Path(raw_dir)
    if not raw_dir.exists():
        raise FileNotFoundError(f"raw dir not found: {raw_dir}")

    docs: list[Document] = []
    files = sorted(raw_dir.iterdir())

    for path in files:
        if (
            not path.is_file()
            or path.name in SKIP_NAMES
            or path.name.startswith(".")
        ):
            continue

        suffix = path.suffix.lower()
        try:
            if suffix == ".pdf":
                loader = PyPDFLoader(str(path))
            elif suffix in {".txt", ".md"}:
                loader = TextLoader(str(path), encoding="utf-8")
            else:
                print(f"  skip (unsupported): {path.name}")
                continue

            loaded = loader.load()
        except Exception as e:
            print(f"  skip (failed):      {path.name}  ({e})")
            continue

        for d in loaded:
            d.page_content = re.sub(r"\s+", " ", d.page_content).strip()
            d.metadata["source"] = path.name
            if d.metadata.get("page") is None:
                d.metadata["page"] = 0

        docs.extend(loaded)
        print(f"  loaded {len(loaded):>3} doc(s) from {path.name}")

    if not docs:
        raise RuntimeError(
            f"No loadable files in {raw_dir}. "
            "Add resume.pdf, website.txt, or projects.md."
        )

    return docs


def load_all(raw_dir: Path, include_web: bool = True) -> list[Document]:
    """Load local raw_dir documents and optionally append live website documents."""
    from app.config import settings
    from ingestion.web_loader import load_web_documents

    docs = load_documents(raw_dir)
    if include_web:
        docs.extend(load_web_documents(settings.website_base_url))
    return docs
