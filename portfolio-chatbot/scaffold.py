#!/usr/bin/env python3
"""Create the full portfolio-chatbot skeleton."""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent

DIRS = [
    "data/raw",
    "data/vectorstore",
    "ingestion",
    "app",
    "api",
    "ui",
    "scripts",
    "tests",
]

FILES: dict[str, str] = {
    ".gitignore": ".venv/\n__pycache__/\n*.pyc\n.env\ndata/vectorstore/*\n!data/vectorstore/.gitkeep\n",
    ".env.example": "OPENAI_API_KEY=sk-...\nLLM_MODEL=gpt-4o-mini\nEMBEDDING_MODEL=text-embedding-3-small\nRETRIEVAL_K=3\nSCORE_THRESHOLD=0.75\nCHUNK_SIZE=500\nCHUNK_OVERLAP=50\n",
    "requirements.txt": "langchain>=0.3,<0.4\nlangchain-core>=0.3,<0.4\nlangchain-community>=0.3,<0.4\nlangchain-openai>=0.2,<0.3\nlangchain-text-splitters>=0.3,<0.4\nlangchain-chroma>=0.1,<0.3\nchromadb>=0.5,<0.7\npypdf>=4,<6\ntiktoken>=0.7,<1\npython-dotenv>=1,<2\npydantic>=2,<3\npydantic-settings>=2,<3\nfastapi>=0.115,<0.200\nuvicorn[standard]>=0.30,<1\nstreamlit>=1.38,<2\n",
    "README.md": "# Portfolio Chatbot\n\nRun: python scaffold.py, then pip install -r requirements.txt, then python scripts/check_env.py\n",
    "data/raw/.gitkeep": "",
    "data/vectorstore/.gitkeep": "",
    "ingestion/__init__.py": '"""Offline ingestion pipeline (Phase 2)."""\n',
    "ingestion/loaders.py": '"""Load raw sources into LangChain Documents."""\n\ndef load_documents(raw_dir):\n    raise NotImplementedError("Phase 2: implement loaders")\n',
    "ingestion/splitter.py": '"""Chunk Documents into retrieval-sized pieces."""\n\ndef split_documents(docs, chunk_size=500, chunk_overlap=50):\n    raise NotImplementedError("Phase 2: implement splitter")\n',
    "ingestion/embedder.py": '"""Build and load the persistent vector store."""\n\ndef build_vectorstore(splits, persist_dir):\n    raise NotImplementedError("Phase 2: implement build_vectorstore")\n\ndef load_vectorstore(persist_dir):\n    raise NotImplementedError("Phase 2: implement load_vectorstore")\n',
    "ingestion/build_index.py": '"""Run: python -m ingestion.build_index"""\n\ndef main():\n    raise NotImplementedError("Phase 2: wire stages together")\n\nif __name__ == "__main__":\n    main()\n',
    "app/__init__.py": '"""Core application package."""\n',
    "app/config.py": '''"""Central configuration."""
from __future__ import annotations
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    openai_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    vectorstore_dir: Path = ROOT / "data" / "vectorstore"
    raw_data_dir: Path = ROOT / "data" / "raw"
    retrieval_k: int = Field(default=3, ge=1, le=20)
    score_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    chunk_size: int = Field(default=500, ge=100, le=2000)
    chunk_overlap: int = Field(default=50, ge=0, le=500)
    api_rate_limit: int = 20
    api_rate_window: int = 60

settings = Settings()
''',
    "app/guardrails.py": '"""Guardrails."""\nFALLBACK_MESSAGE = "Sorry, I wasn\'t provided with information that answers your question."\n\ndef sanitize_input(text):\n    raise NotImplementedError("Phase 3: implement sanitize_input")\n\ndef is_context_sufficient(scores, threshold):\n    raise NotImplementedError("Phase 3: implement is_context_sufficient")\n',
    "app/history.py": '"""Per-session chat history."""\n\ndef get_session_history(session_id):\n    raise NotImplementedError("Phase 3: implement session history store")\n',
    "app/chain.py": '"""Assemble the conversational RAG chain."""\n\ndef build_chain(vectorstore):\n    raise NotImplementedError("Phase 3: build the chain")\n',
    "app/schemas.py": '''"""Shared request/response models."""
from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=2000)

class ChatResponse(BaseModel):
    answer: str
    sources: list[str] = []
''',
    "api/__init__.py": '"""HTTP layer (Phase 4)."""\n',
    "api/main.py": '''"""FastAPI app."""
from fastapi import FastAPI
app = FastAPI(title="Portfolio Chatbot API", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chat")
def chat():
    raise NotImplementedError("Phase 4: stream chain output")
''',
    "ui/streamlit_app.py": '''"""Streamlit frontend."""
import streamlit as st
st.set_page_config(page_title="Chat with my resume", page_icon="💬")
st.title("Chat with my resume")
st.info("Phase 4: wire this to POST /chat with streaming.")
''',
    "scripts/check_env.py": '''"""Verify interpreter, dependencies, and environment."""
import importlib, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = ["langchain", "langchain_core", "langchain_community", "langchain_openai",
            "langchain_chroma", "chromadb", "pypdf", "dotenv", "pydantic",
            "pydantic_settings", "fastapi", "uvicorn", "streamlit", "tiktoken"]

def _line(ok, label, detail=""):
    print(f"  [{'OK  ' if ok else 'FAIL'}] {label:<24} {detail}")
    return ok

def main():
    ok = True
    print(f"Python {sys.version.split()[0]}  ({sys.executable})")
    ok = _line(sys.version_info >= (3, 10), "interpreter", ">= 3.10" if sys.version_info >= (3, 10) else "need >= 3.10") and ok
    print("\\nDependencies:")
    for name in PACKAGES:
        try:
            m = importlib.import_module(name)
            ok = _line(True, name, getattr(m, "__version__", "?")) and ok
        except ImportError:
            ok = _line(False, name, "MISSING - pip install -r requirements.txt") and ok
    print("\\nEnvironment:")
    env_file = ROOT / ".env"
    ok = _line(env_file.exists(), ".env", str(env_file)) and ok
    if env_file.exists():
        try:
            from dotenv import load_dotenv
            load_dotenv(env_file)
        except ImportError:
            pass
        key = os.getenv("OPENAI_API_KEY", "")
        _line(bool(key) and not key.startswith("sk-..."), "OPENAI_API_KEY",
              "set" if key and not key.startswith("sk-...") else "placeholder")
    print("\\nProject layout:")
    raw = ROOT / "data" / "raw"
    _line(raw.exists(), "data/raw", "dir")
    vs = ROOT / "data" / "vectorstore"
    _line(vs.exists(), "data/vectorstore", "dir")
    print("\\n" + ("PHASE 1 COMPLETE" if ok else "PHASE 1 INCOMPLETE"))
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
''',
    "tests/__init__.py": "",
    "tests/test_guardrails.py": "# Phase 3 tests\n",
    "tests/test_chain.py": "# Phase 3 tests\n",
}


def print_tree(root, max_depth=3):
    skip = {".git", "__pycache__", ".venv", "venv", ".pytest_cache", ".ruff_cache"}
    def walk(d, prefix, depth):
        if depth > max_depth:
            return
        entries = sorted([p for p in d.iterdir() if p.name not in skip],
                         key=lambda p: (p.is_file(), p.name))
        for i, e in enumerate(entries):
            last = i == len(entries) - 1
            print(f"{prefix}{'└── ' if last else '├── '}{e.name}{'/' if e.is_dir() else ''}")
            if e.is_dir():
                walk(e, prefix + ("    " if last else "│   "), depth + 1)
    print(f"{root.name}/")
    walk(root, "", 1)


def main():
    for d in DIRS:
        (ROOT / d).mkdir(parents=True, exist_ok=True)
    created, skipped = [], []
    for rel, content in FILES.items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists():
            skipped.append(rel)
            continue
        p.write_text(content, encoding="utf-8")
        created.append(rel)
    env = ROOT / ".env"
    if not env.exists() and (ROOT / ".env.example").exists():
        shutil.copy(ROOT / ".env.example", env)
        created.append(".env (copied from .env.example)")
    print(f"Created {len(created)} entries, skipped {len(skipped)} existing.\\n")
    print_tree(ROOT)
    print("\\nNext: pip install -r requirements.txt && python scripts/check_env.py")


if __name__ == "__main__":
    main()
