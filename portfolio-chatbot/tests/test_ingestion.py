"""Unit tests for ingestion (web_loader, splitter, build_index dedupe)."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from langchain_core.documents import Document

from ingestion.build_index import _dedupe_chunks, _dedupe_docs_by_url
from ingestion.splitter import split_documents
from ingestion.web_loader import _canonicalize_url, _extract_text, _extract_title


class TestWebLoaderHelpers(unittest.TestCase):
    def test_canonicalize_url(self) -> None:
        self.assertEqual(
            _canonicalize_url("https://example.com/blog/post1/#section?utm=1"),
            "https://example.com/blog/post1",
        )
        self.assertEqual(
            _canonicalize_url("https://example.com/"),
            "https://example.com/",
        )

    def test_extract_text_strips_boilerplate_and_prefers_main(self) -> None:
        html = """
        <html>
          <head><title>Test</title><style>.x{}</style></head>
          <body>
            <header>Top Nav</header>
            <nav>Menu</nav>
            <div class="cookie-banner">Accept cookies</div>
            <main><h1>Boardsmith</h1><p>Dashboard builder.</p></main>
            <footer>Copyright</footer>
            <script>console.log(1)</script>
          </body>
        </html>
        """
        text = _extract_text(html)
        self.assertIn("Boardsmith", text)
        self.assertIn("Dashboard builder.", text)
        for noise in ("Top Nav", "Menu", "Accept cookies", "Copyright", "console.log"):
            self.assertNotIn(noise, text)

    def test_extract_title_fallbacks(self) -> None:
        self.assertEqual(_extract_title("<title>My Blog</title><h1>H1</h1>", "/blog"), "My Blog")
        self.assertEqual(_extract_title("<h1>Heading Only</h1>", "/blog"), "Heading Only")
        self.assertEqual(_extract_title("<p>No title</p>", "/projects"), "/projects")


class TestSplitterAndDedupe(unittest.TestCase):
    def test_split_rejects_invalid_overlap(self) -> None:
        with self.assertRaises(ValueError):
            split_documents([], chunk_size=100, chunk_overlap=100)

    def test_web_title_prepended_only_to_first_chunk(self) -> None:
        long_body = ("## Section One\n\n" + ("word " * 120)).strip()
        web_doc = Document(
            page_content=long_body,
            metadata={"source": "web", "path": "/blog/post1", "title": "Tailwind Guide", "page": 0},
        )
        chunks = split_documents([web_doc], chunk_size=300, chunk_overlap=30)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(chunks[0].page_content.startswith("Tailwind Guide\n\n"))
        self.assertFalse(chunks[1].page_content.startswith("Tailwind Guide\n\n"))
        for c in chunks:
            self.assertEqual(c.metadata["source"], "web")
            self.assertEqual(c.metadata["path"], "/blog/post1")

    def test_dedupe_docs_and_chunks(self) -> None:
        docs = [
            Document(page_content="A", metadata={"source": "web", "url": "https://x.com/a"}),
            Document(page_content="A dup", metadata={"source": "web", "url": "https://x.com/a"}),
            Document(page_content="PDF1", metadata={"source": "resume.pdf", "page": 0}),
            Document(page_content="PDF2", metadata={"source": "resume.pdf", "page": 1}),
        ]
        deduped_docs = _dedupe_docs_by_url(docs)
        self.assertEqual(len(deduped_docs), 3)

        chunks = [
            Document(page_content="Same content", metadata={"source": "web", "path": "/a"}),
            Document(page_content="Same content", metadata={"source": "web", "path": "/a"}),
            Document(page_content="Same content", metadata={"source": "web", "path": "/b"}),
        ]
        deduped_chunks = _dedupe_chunks(chunks)
        self.assertEqual(len(deduped_chunks), 2)



class TestBuildIndex(unittest.TestCase):
    def test_build_fails_when_nothing_to_index(self) -> None:
        from ingestion import build_index

        with patch("ingestion.build_index.load_all", return_value=[]), patch(
            "ingestion.build_index.build_vectorstore"
        ) as build, patch("sys.argv", ["build_index", "--no-web"]):
            with self.assertRaises(SystemExit) as ctx:
                build_index.main()

        self.assertIn("no chunks", str(ctx.exception.code))
        build.assert_not_called()

if __name__ == "__main__":
    unittest.main()

