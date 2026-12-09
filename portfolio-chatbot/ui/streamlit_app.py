"""Streamlit frontend."""
from __future__ import annotations

import json
import os
import uuid
from collections.abc import Iterator

import httpx
import streamlit as st



def _api_url() -> str:
    """API_URL from Streamlit secrets (Streamlit Cloud), then env, then localhost."""
    try:
        if "API_URL" in st.secrets:
            return str(st.secrets["API_URL"])
    except Exception:  # no secrets.toml locally; the error type varies by version
        pass
    return os.getenv("API_URL", "http://localhost:8000")


API_URL = _api_url().rstrip("/")

st.set_page_config(page_title="Chat with my resume", page_icon="💬")
st.title("Chat with my resume")

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


def _stream_chat(session_id: str, message: str) -> Iterator[str]:
    """Stream SSE answer tokens from the FastAPI /chat endpoint."""
    with httpx.stream(
        "POST",
        f"{API_URL}/chat",
        json={"session_id": session_id, "message": message},
        # Generous: a sleeping free-tier backend can take ~1 minute to wake up.
        timeout=httpx.Timeout(120.0, connect=90.0),
    ) as response:
        if response.status_code != 200:
            detail = response.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"API error ({response.status_code}): {detail}")

        for line in response.iter_lines():
            if not line or not line.startswith("data: "):
                continue
            payload = line[6:]
            if payload == "[DONE]":
                break
            data = json.loads(payload)
            token = data.get("answer", "")
            if token:
                yield token


if prompt := st.chat_input("Ask a question about the resume..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            full_answer = st.write_stream(
                _stream_chat(st.session_state.session_id, prompt)
            )
        except Exception as exc:
            full_answer = f"Error: {exc}"
            st.error(full_answer)

    st.session_state.messages.append(
        {"role": "assistant", "content": full_answer}
    )
