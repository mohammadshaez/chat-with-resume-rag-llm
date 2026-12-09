"""FastAPI backend with streaming /chat and per-IP rate limiting."""
from __future__ import annotations

import json
import time
from collections import defaultdict, deque
from collections.abc import Iterator

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.chain import build_chain
from app.config import settings
from app.guardrails import sanitize_input
from app.schemas import ChatRequest
from ingestion.embedder import load_vectorstore

app = FastAPI(title="Portfolio Chatbot API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

# Module-level singletons loaded once at startup
_vectorstore = load_vectorstore(settings.vectorstore_dir)
_chain = build_chain(_vectorstore)
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(client_ip: str) -> None:
    """Enforce settings.api_rate_limit requests per api_rate_window seconds."""
    now = time.monotonic()
    window_start = now - settings.api_rate_window
    bucket = _rate_buckets[client_ip]

    while bucket and bucket[0] <= window_start:
        bucket.popleft()

    if len(bucket) >= settings.api_rate_limit:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please try again later.",
        )
    bucket.append(now)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat")
def chat(body: ChatRequest, request: Request) -> StreamingResponse:
    """Validate input, enforce per-IP rate limit, and stream SSE answer chunks."""
    forwarded_for = request.headers.get("x-forwarded-for")
    client_ip = (
        forwarded_for.split(",")[0].strip()
        if forwarded_for
        else (request.client.host if request.client else "unknown")
    )
    _check_rate_limit(client_ip)

    try:
        clean_message = sanitize_input(body.message)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    def event_stream() -> Iterator[str]:
        config = {"configurable": {"session_id": body.session_id}}
        for chunk in _chain.stream({"input": clean_message}, config=config):
            if isinstance(chunk, dict):
                answer = chunk.get("answer", "")
                if answer:
                    yield f"data: {json.dumps({'answer': answer})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )
