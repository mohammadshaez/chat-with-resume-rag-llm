from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_documents(
    docs: list[Document],
    chunk_size: int,
    chunk_overlap: int,
) -> list[Document]:
    """
    Split documents into overlapping chunks suitable for embedding / retrieval.

    Uses RecursiveCharacterTextSplitter, which tries progressively finer
    separators (paragraphs -> lines -> sentences -> words) so we only fall
    back to hard character splits when necessary. This preserves semantic
    boundaries far better than a naive character splitter.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError(
            f"chunk_overlap ({chunk_overlap}) must be smaller than "
            f"chunk_size ({chunk_size})"
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        # Order matters: try double-newline first (paragraphs),
        # then single newline, then sentences, then words, then chars.
        separators=["\n\n", "\n", ". ", " ", ""],
        # Keep the separator attached to the preceding chunk so sentences
        # don't get orphaned at chunk boundaries.
        keep_separator=True,
        length_function=len,
        # Adds `chunk_index` to each chunk's metadata (handy for debugging).
        add_start_index=True,
    )

    return splitter.split_documents(docs)