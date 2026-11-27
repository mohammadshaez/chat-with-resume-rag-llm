"""Interactive CLI for testing the chain end-to-end.

Usage:
    python3 scripts/chat_cli.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# allow "python3 scripts/chat_cli.py" to import the app/ package
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.chain import build_chain
from app.config import settings
from ingestion.embedder import load_vectorstore

SESSION_ID = "cli-user"


def main() -> None:
    print(f"Loading vector store from {settings.vectorstore_dir} ...")
    store = load_vectorstore(settings.vectorstore_dir)
    n = len(store.get()["ids"])
    if n == 0:
        raise SystemExit("Store is empty. Run: python3 -m ingestion.build_index")

    print(f"Loaded {n} chunks. Building chain ...\n")
    chain = build_chain(store)

    print("Chat ready. Type 'exit' or Ctrl-D to quit.")
    print("Try:  who is this candidate?")
    print("      what is their experience with langchain?")
    print("      how did they evaluate it?   <- follow-up test")
    print("      what is the airspeed of a swallow?   <- refusal test\n")

    config = {"configurable": {"session_id": SESSION_ID}}

    while True:
        try:
            user = input("you > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not user:
            continue
        if user.lower() in {"exit", "quit"}:
            break

        print("bot > ", end="", flush=True)
        try:
            for chunk in chain.stream({"input": user}, config=config):
                # RunnableWithMessageHistory streams the "answer" key
                if isinstance(chunk, dict) and "answer" in chunk:
                    print(chunk["answer"], end="", flush=True)
            print()
        except ValueError as e:
            # sanitize_input raised
            print(f"[blocked] {e}")
        except Exception as e:
            print(f"\n[error] {type(e).__name__}: {e}")
        print()


if __name__ == "__main__":
    main()
