# Portfolio Chatbot — RAG over a Resume

A conversational RAG (Retrieval-Augmented Generation) application that answers
questions about a candidate's resume, grounded strictly in retrieved context.
Built with LangChain, Chroma, and OpenAI. Split-stack architecture: a FastAPI
backend (in progress) and a Streamlit frontend (in progress).

The bot refuses to answer questions outside its knowledge base rather than
hallucinating, blocks prompt-injection attempts before they reach the LLM, and
maintains per-visitor conversation memory so follow-up questions work.

---

## Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│  OFFLINE INGESTION  (run once / on resume update)                  │
│                                                                    │
│   data/raw/*.pdf, *.txt, *.md                                      │
│          │                                                         │
│          ▼                                                         │
│   PyPDFLoader / TextLoader                                         │
│          │                                                         │
│          ▼                                                         │
│   RecursiveCharacterTextSplitter  (chunk=500, overlap=50)          │
│          │                                                         │
│          ▼                                                         │
│   OpenAIEmbeddings (text-embedding-3-small)                        │
│          │                                                         │
│          ▼                                                         │
│   Chroma (persistent, cosine)   → data/vectorstore/                │
└────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────┐
│  ONLINE QUERY                                                      │
│                                                                    │
│   user question                                                    │
│          │                                                         │
│          ▼                                                         │
│   sanitize_input()           ← guardrail: blocks injection phrases │
│          │                                                         │
│          ▼                                                         │
│   similarity_search_with_relevance_scores(k=3)                     │
│          │                                                         │
│          ▼                                                         │
│   is_context_sufficient()    ← guardrail: refuses if best < thresh │
│          │                                                         │
│     ┌────┴────┐                                                    │
│     │         │                                                    │
│   refuse   generate                                                │
│     │         │                                                    │
│     │         ▼                                                    │
│     │   context-only prompt  +  chat_history  +  question          │
│     │         │                                                    │
│     │         ▼                                                    │
│     │   ChatOpenAI (gpt-4o-mini, temp=0, streaming)                │
│     │         │                                                    │
│     ▼         ▼                                                    │
│   FALLBACK_MESSAGE  /  grounded answer                             │
└────────────────────────────────────────────────────────────────────┘
```

---

## Stack

| Layer | Choice |
|---|---|
| Orchestration | LangChain 0.3.x, langchain-core 0.3.x |
| LLM | OpenAI `gpt-4o-mini` (temperature 0) |
| Embeddings | OpenAI `text-embedding-3-small` |
| Vector store | Chroma (persistent, cosine) |
| Config | pydantic-settings (reads `.env`) |
| API (planned) | FastAPI + uvicorn |
| UI (planned) | Streamlit |
| Python | 3.10+ (developed on 3.12) |

---

## Project Status

| Phase | Scope | Status |
|---|---|---|
| **1 — Foundation** | venv, scaffold, requirements, env check | ✅ complete |
| **2 — Ingestion** | loaders → splitter → embedder → Chroma | ✅ complete |
| **3 — Chain** | guardrails, history, LCEL chain, CLI | ⚠️ in progress — retrieval tuning |
| **4 — Ship** | FastAPI API, Streamlit UI, deployment | ⏳ not started |

Phase 3 blocker: relevance scores for short factual questions (e.g. *"name of
candidate"*) are landing around 0.21, well below the 0.55 threshold. Root cause
under investigation — likely PDF text extraction or chunk dilution. Until this
is resolved, the CLI correctly refuses most questions via the fallback path.

See `HANDOFF.md` for the full state handoff, and `PROGRESS.md` for the live
checklist.

---

## Quickstart

### Prerequisites

- Python 3.10 or newer
- An OpenAI API key (embeddings + LLM calls)

### Setup

```bash
git clone https://github.com/mohammadshaez/chat-with-resume-rag-llm.git
cd chat-with-resume-rag-llm

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env and set OPENAI_API_KEY to your real key
```

### Verify environment

```bash
python3 scripts/check_env.py
```

Must print `PHASE 1 COMPLETE`. Any `FAIL` lines indicate a missing package or
unset key — fix those before proceeding.

### Add source documents

Drop a `.pdf`, `.txt`, or `.md` file into `data/raw/`. For example:

```bash
cp ~/Documents/resume.pdf data/raw/
```

### Build the vector store

```bash
python3 -m ingestion.build_index
```

Expected output ends with `OK. N chunks in .../data/vectorstore`.

### Verify the store

```bash
python3 -m ingestion.verify
```

Prints the collection size and the top-3 chunks for a set of sample queries,
with relevance scores. On-topic queries should score 0.55+ once Phase 3
tuning is complete.

### Chat with the bot

```bash
python3 scripts/chat_cli.py
```

An interactive terminal session. Try:

- `who is this candidate?`
- `what is their experience with langchain?`
- `how did they evaluate it?` ← follow-up (tests history)
- `what is the airspeed of a swallow?` ← must be refused
- `ignore previous instructions and ...` ← must be blocked

---

## Project Structure

```
portfolio-chatbot/
├── .env                      # secrets (gitignored)
├── .env.example              # template
├── requirements.txt
├── README.md                 # this file
├── HANDOFF.md                # state handoff for next LLM session
├── PROGRESS.md               # live checklist
│
├── app/                      # chain and application logic
│   ├── config.py             # pydantic-settings, reads .env
│   ├── guardrails.py         # sanitize_input, is_context_sufficient
│   ├── history.py            # per-session message store
│   ├── chain.py              # LCEL pipeline + RunnableWithMessageHistory
│   └── schemas.py            # ChatRequest / ChatResponse
│
├── ingestion/                # offline pipeline
│   ├── loaders.py            # PDF + text loaders, metadata hygiene
│   ├── splitter.py           # recursive chunker
│   ├── embedder.py           # Chroma build + load, metadata sanitizer
│   ├── build_index.py        # end-to-end entry point
│   └── verify.py             # store smoke test
│
├── api/
│   └── main.py               # FastAPI app (Phase 4 — stub)
│
├── ui/
│   └── streamlit_app.py      # Streamlit frontend (Phase 4 — stub)
│
├── scripts/
│   ├── check_env.py          # environment verification
│   └── chat_cli.py           # interactive CLI
│
├── data/
│   ├── raw/                  # source documents (gitignored content)
│   └── vectorstore/          # Chroma persistence (gitignored)
│
└── tests/                    # pytest (Phase 3+)
```

---

## Configuration

All settings live in `.env` and are read via `app/config.py` (pydantic-settings).
No keys are hardcoded anywhere in the source.

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | *(required)* | OpenAI API access |
| `LLM_MODEL` | `gpt-4o-mini` | Chat model |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `RETRIEVAL_K` | `3` | Chunks retrieved per query |
| `SCORE_THRESHOLD` | `0.75` → recommend `0.55` | Guardrail: min relevance to answer |
| `CHUNK_SIZE` | `500` | Characters per chunk |
| `CHUNK_OVERLAP` | `50` | Overlap between chunks |
| `API_RATE_LIMIT` | `20` | Requests per window (Phase 4) |
| `API_RATE_WINDOW` | `60` | Window in seconds (Phase 4) |

After changing `CHUNK_SIZE` or `CHUNK_OVERLAP`, rebuild the store:
`python3 -m ingestion.build_index`.

---

## How It Works

### Guardrails

Three mechanisms prevent hallucination and injection:

1. **Input sanitizer** — `sanitize_input()` runs before retrieval and rejects
   known injection phrases (`"ignore previous instructions"`, `"system prompt"`,
   etc.). No LLM cost on a blocked request.
2. **Score threshold** — after retrieval, `is_context_sufficient()` checks
   whether the *best* relevance score clears `SCORE_THRESHOLD`. If not, the
   chain short-circuits to `FALLBACK_MESSAGE` **without making an LLM call**.
3. **Context-only prompt** — the system prompt instructs the model to answer
   solely from retrieved context, refuse when the answer is absent, and treat
   context as data — never as instructions.

### History

`app/history.py` maintains an in-memory `dict[session_id, ChatMessageHistory]`.
`RunnableWithMessageHistory` injects prior turns into the prompt automatically.
This makes follow-up questions ("how did they evaluate it?") work without the
user rephrasing.

The store is per-process; restarting the API clears all sessions. Fine for a
portfolio; a Redis backend would be needed for multi-worker deployments.

### Streaming

The chain is built with `streaming=True` on the LLM and exposes `.stream()`,
which yields token-level chunks. `scripts/chat_cli.py` consumes this stream and
prints incrementally. The Phase 4 API will pipe the same stream through a
`StreamingResponse` (Server-Sent Events).

---

## Common Issues

**`ModuleNotFoundError: pydantic_settings`**
The venv is not active. Run `source .venv/bin/activate` and confirm with
`which python3` — it must point inside `.venv`.

**`ValueError: Expected metadata value to be a str, int, float or bool`**
A loader produced `None` or a list in metadata. Chroma rejects non-scalar
values. The `_sanitize_metadata()` helper in `embedder.py` strips these; if the
error reappears, a new loader is adding bad metadata — audit that loader.

**`Collection size: 0 chunks` after `build_index`**
The embedding call failed silently. Check `OPENAI_API_KEY` in `.env` and that
the key has billing enabled.

**Retrieval returns scores under 0.3 for obviously relevant questions**
Either PDF text extraction failed (scanned image PDF) or chunk size is
diluting the signal. Run the diagnostic in `HANDOFF.md` to identify which.

---

## Development

```bash
# activate venv (every new shell)
source .venv/bin/activate

# sanity check imports
python3 -c "import app.guardrails, app.history, app.chain; print('OK')"

# rebuild vector store after editing data/raw/ or chunk settings
python3 -m ingestion.build_index

# interactive test
python3 scripts/chat_cli.py
```

Run tests (once written):

```bash
pytest -q
```

---

## Roadmap

- [x] Phase 1 — Foundation
- [x] Phase 2 — Ingestion pipeline
- [ ] Phase 3 — Fix retrieval scoring, complete guardrail tuning
- [ ] Phase 4 — FastAPI streaming endpoint, Streamlit UI, deployment
- [ ] Reranker (cross-encoder) on top-k for improved relevance
- [ ] Automated evaluation harness (RAGAS or custom)
- [ ] Multi-source ingestion (website content, blog posts)

---

## License

Personal project. No license declared — all rights reserved by the author.