"""Crawl the candidate's live portfolio website into clean LangChain Documents."""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse

from bs4 import BeautifulSoup
from langchain_community.document_loaders import RecursiveUrlLoader
from langchain_core.documents import Document

from app.config import settings

_DISALLOWED_PATH_RE = re.compile(r"/(api|_next|private)(/|$)")
_MIN_TEXT_LENGTH = 200


def _canonicalize_url(raw_url: str) -> str:
    """Strip fragments/query noise and normalize trailing slashes."""
    parsed = urlparse(raw_url)
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((parsed.scheme, parsed.netloc, path, "", "", ""))


def _extract_text(html: str) -> str:
    """Extract clean readable text from HTML using BeautifulSoup."""
    soup = BeautifulSoup(html, "html.parser")

    for tag_name in ("script", "style", "noscript", "nav", "footer", "header"):
        for tag in soup.find_all(tag_name):
            tag.decompose()

    for tag in soup.find_all(
        class_=lambda c: bool(
            c
            and (
                ("cookie" in c.lower())
                if isinstance(c, str)
                else any("cookie" in item.lower() for item in c)
            )
        )
    ):
        tag.decompose()

    root = (
        soup.find("main")
        or soup.find("article")
        or soup.find("body")
        or soup
    )
    return root.get_text(separator="\n", strip=True)


def _extract_title(html: str, path: str) -> str:
    """Return <title>, first <h1>, or fallback path."""
    soup = BeautifulSoup(html, "html.parser")
    if soup.title and soup.title.string and soup.title.string.strip():
        return soup.title.string.strip()
    h1 = soup.find("h1")
    if h1 and h1.get_text(strip=True):
        return h1.get_text(strip=True)
    return path


def load_web_documents(base_url: str | None = None) -> list[Document]:
    """Recursively crawl base_url (depth=settings.website_crawl_depth) and return clean Documents."""
    target_url = (base_url or settings.website_base_url).rstrip("/")
    base_netloc = urlparse(target_url).netloc
    fetched_at = datetime.now(timezone.utc).isoformat()

    exclude_dirs = (
        f"{target_url}/api",
        f"{target_url}/_next",
        f"{target_url}/private",
    )

    def _metadata_extractor(raw_html: str, url: str, *args) -> dict:
        canon = _canonicalize_url(url)
        path = urlparse(canon).path or "/"
        return {
            "source": "web",
            "url": canon,
            "path": path,
            "title": _extract_title(raw_html, path),
            "page": 0,
            "fetched_at": fetched_at,
        }

    loader = RecursiveUrlLoader(
        url=target_url,
        max_depth=settings.website_crawl_depth,
        use_async=True,
        extractor=_extract_text,
        metadata_extractor=_metadata_extractor,
        exclude_dirs=exclude_dirs,
        timeout=settings.website_timeout,
        prevent_outside=True,
        headers={
            "User-Agent": f"portfolio-rag-ingest/1.0 (+{target_url})",
        },
        check_response_status=True,
        continue_on_failure=True,
    )

    raw_docs: list[Document] = []
    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            raw_docs = []
            for doc in loader.lazy_load():
                raw_docs.append(doc)
                if len(raw_docs) >= settings.website_max_pages:
                    break
            break
        except Exception as exc:  # pragma: no cover - network retry
            last_exc = exc
            if attempt == 0:
                time.sleep(1)
            else:
                raise RuntimeError(
                    f"Failed to crawl {target_url} after 2 attempts: {last_exc}"
                ) from last_exc

    docs: list[Document] = []
    seen_urls: set[str] = set()
    for doc in raw_docs:
        url = _canonicalize_url(str(doc.metadata.get("url", "")))
        parsed = urlparse(url)
        if parsed.netloc != base_netloc:
            continue
        if _DISALLOWED_PATH_RE.search(parsed.path or "/"):
            continue
        if url in seen_urls:
            continue
        if len(doc.page_content.strip()) < _MIN_TEXT_LENGTH:
            continue

        seen_urls.add(url)
        doc.metadata = {
            "source": "web",
            "url": url,
            "path": parsed.path or "/",
            "title": str(doc.metadata.get("title") or (parsed.path or "/")),
            "page": 0,
            "fetched_at": str(doc.metadata.get("fetched_at") or fetched_at),
        }
        docs.append(doc)

    print(f"  loaded {len(docs):>3} doc(s) from {target_url}")
    return docs

