"""Split documents into overlapping chunks suitable for embedding / retrieval."""
from __future__ import annotations

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

_DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]
_WEB_SEPARATORS = ["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""]


def split_documents(
    docs: list[Document],
    chunk_size: int,
    chunk_overlap: int,
) -> list[Document]:
    """Split documents into overlapping chunks.

    Web documents (metadata['source'] == 'web') use heading-aware separators
    and have their page title prepended to the first chunk of each page.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError(
            f"chunk_overlap ({chunk_overlap}) must be smaller than "
            f"chunk_size ({chunk_size})"
        )

    default_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=_DEFAULT_SEPARATORS,
        keep_separator=True,
        length_function=len,
        add_start_index=True,
    )
    web_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=_WEB_SEPARATORS,
        keep_separator=True,
        length_function=len,
        add_start_index=True,
    )

    splits: list[Document] = []
    for doc in docs:
        if doc.metadata.get("source") == "web":
            doc_chunks = web_splitter.split_documents([doc])
            title = str(doc.metadata.get("title") or doc.metadata.get("path") or "").strip()
            if doc_chunks and title and not doc_chunks[0].page_content.startswith(title):
                doc_chunks[0].page_content = f"{title}\n\n{doc_chunks[0].page_content}"
            splits.extend(doc_chunks)
        else:
            splits.extend(default_splitter.split_documents([doc]))

    return splits
