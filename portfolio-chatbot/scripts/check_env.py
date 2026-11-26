"""Verify interpreter, dependencies, and environment."""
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
    print("\nDependencies:")
    for name in PACKAGES:
        try:
            m = importlib.import_module(name)
            ok = _line(True, name, getattr(m, "__version__", "?")) and ok
        except ImportError:
            ok = _line(False, name, "MISSING - pip install -r requirements.txt") and ok
    print("\nEnvironment:")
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
    print("\nProject layout:")
    raw = ROOT / "data" / "raw"
    _line(raw.exists(), "data/raw", "dir")
    vs = ROOT / "data" / "vectorstore"
    _line(vs.exists(), "data/vectorstore", "dir")
    print("\n" + ("PHASE 1 COMPLETE" if ok else "PHASE 1 INCOMPLETE"))
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
