"""Per-session chat history, keyed by session_id."""
from __future__ import annotations

from langchain_core.chat_history import (
    BaseChatMessageHistory,
    InMemoryChatMessageHistory,
)

# Module-level store survives across chain invocations in the same process.
# Swap for Redis later if you run multiple API workers.
_store: dict[str, BaseChatMessageHistory] = {}


def get_session_history(session_id: str) -> BaseChatMessageHistory:
    """Return (and lazily create) the history object for one visitor session."""
    if session_id not in _store:
        _store[session_id] = InMemoryChatMessageHistory()
    return _store[session_id]

