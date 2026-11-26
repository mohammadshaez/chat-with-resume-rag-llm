"""Load raw sources into LangChain Documents with clean metadata."""
from __future__ import annotations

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
