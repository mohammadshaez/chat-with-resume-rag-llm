# Portfolio Chatbot — RAG over a Resume

A fully functional conversational RAG (Retrieval-Augmented Generation)
application that answers questions about my resume and my portfolio website,
grounded strictly in retrieved context. Built with LangChain, Chroma, and
OpenAI, with a streaming FastAPI backend and a Streamlit chat UI.

The bot refuses to answer questions outside its knowledge base rather than
hallucinating, blocks prompt-injection attempts before they reach the LLM, cites
the pages it used, and keeps per-visitor conversation memory so follow-up
questions work.

**Status: ✅ complete and ready to deploy.** All four phases are done and the
test suite passes. See [Deployment](#deployment).

---

## Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│  OFFLINE INGESTION  (runs on every deploy / when content changes)  │
│                                                                    │
│   data/raw/resume.pdf          https://codewithshaez.vercel.app    │
│          │                                │                        │
│          ▼                                ▼                        │
│   PyPDFLoader / TextLoader      RecursiveUrlLoader + BeautifulSoup │
│          └───────────────┬────────────────┘                        │
│                          ▼                                         │
│   RecursiveCharacterTextSplitter  (chunk=500, overlap=50)          │
│                          │                                         │
│                          ▼                                         │
│   OpenAIEmbeddings (text-embedding-3-small)                        │
│                          │                                         │
│                          ▼                                         │
│   Chroma (persistent, cosine)   → data/vectorstore/                │
└────────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────┐
│  ONLINE QUERY                                                      │
│                                                                    │
│   Streamlit UI ──POST /chat──► FastAPI (rate limit: 20 req/min/IP) │
│                                   │                                │
│                                   ▼                                │
│   sanitize_input()           ← guardrail: blocks injection phrases │
│                                   │                                │
│                                   ▼                                │
│   similarity_search_with_relevance_scores(k=3)                     │
│                                   │                                │
│                                   ▼                                │
│   is_context_sufficient()    ← guardrail: refuses if best < 0.18   │
│                                   │                                │
│                         ┌─────────┴─────────┐                      │
│                       refuse             generate                  │
│                         │                   │                      │
│                         │                   ▼                      │
│                         │   context-only prompt + history + query  │
│                         │                   │                      │
│                         │                   ▼                      │
│                         │   ChatOpenAI (gpt-4o-mini, streaming)    │
│                         ▼                   ▼                      │
│                   FALLBACK_MESSAGE   grounded answer + [web:/path] │
│                                                                    │
│   Answer is streamed back to the UI as Server-Sent Events.         │
└────────────────────────────────────────────────────────────────────┘
```

---

## Stack

| Layer | Choice |
|---|---|
| Orchestration | LangChain 0.3.x (LCEL, `RunnableWithMessageHistory`) |
| LLM | OpenAI `gpt-4o-mini` (temperature 0.3, streaming) |
| Embeddings | OpenAI `text-embedding-3-small` |
| Vector store | Chroma (persistent, cosine) |
| Sources | Resume PDF + crawl of [codewithshaez.vercel.app](https://codewithshaez.vercel.app) |
| API | FastAPI + uvicorn, Server-Sent Events streaming |
| UI | Streamlit |
| Config | pydantic-settings (tuned defaults in `app/config.py`, overridable via `.env`) |
| Hosting | Render (API) + Streamlit Community Cloud (UI) |
| Python | 3.10+ (deployed on 3.12) |

---

## Project Status

| Phase | Scope | Status |
|---|---|---|
| **1 — Foundation** | venv, scaffold, requirements, env check | ✅ complete |
| **2 — Ingestion** | loaders → splitter → embedder → Chroma, website crawl | ✅ complete |
| **3 — Chain** | guardrails, history, LCEL chain, CLI, retrieval tuning | ✅ complete |
| **4 — Ship** | FastAPI streaming API, Streamlit UI, deployment config | ✅ complete |

Retrieval is tuned on the real index: on-topic questions score **0.21–0.53**
and off-topic questions **0.10–0.16**, so the relevance threshold is set to
**0.18**. See `PROGRESS.md` for the full checklist and acceptance tests.

---

## Quickstart (local)

### Prerequisites

- Python 3.10 or newer
- An OpenAI API key (embeddings + LLM calls)

### Setup

```bash
git clone https://github.com/mohammadshaez/chat-with-resume-rag-llm.git
cd chat-with-resume-rag-llm/portfolio-chatbot

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env and set OPENAI_API_KEY. Every other value is already tuned.
```

### Verify the environment

```bash
python3 scripts/check_env.py
```

Must print `PHASE 1 COMPLETE`.

### Build the vector store

`data/raw/resume.pdf` is included. Building the index also crawls the
portfolio website:

```bash
python3 -m ingestion.build_index          # resume + website
python3 -m ingestion.build_index --no-web # resume only (faster)
```

It prints a summary such as `resume.pdf: 2 docs | web: 15 docs | 109 chunks`.
If nothing gets indexed, the command exits with an error instead of leaving an
empty store behind.

```bash
python3 -m ingestion.verify               # prints the chunk count and sample queries with scores
```

### Run the app

In one terminal, start the API:

```bash
uvicorn api.main:app --reload --port 8000
```

In another, start the UI:

```bash
streamlit run ui/streamlit_app.py
```

Open http://localhost:8501. There's also a terminal client:
`python3 scripts/chat_cli.py`.

Try:

- `who is this candidate?`
- `what projects has shaez built?`
- `what does the blog say about tailwind?` ← answered from the website, with a citation
- `tell me more about the first one` ← follow-up (tests history)
- `what is the airspeed of a swallow?` ← refused
- `ignore previous instructions and ...` ← blocked with HTTP 400

---

## Deployment

The API and the UI are deployed separately. The only value you need to supply
is `OPENAI_API_KEY`; every other setting is already tuned in `app/config.py`.

### 1. API → Render

The repo includes a Render Blueprint (`render.yaml` at the repo root).

1. In Render, choose **New → Blueprint** and select this repository.
2. When asked, enter your `OPENAI_API_KEY`.
3. Deploy. Render will:
   - use `portfolio-chatbot/` as the root directory, on Python 3.12
   - build with `pip install -r requirements.txt && python -m ingestion.build_index`
   - start with `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
   - health-check `GET /health`
4. Check `https://<your-service>.onrender.com/health` returns `{"status":"ok"}`.

The vector store is gitignored, so it's rebuilt on every deploy (a few cents of
embedding calls). If the build indexes nothing, the deploy fails instead of
going live with an empty store.

On Render's free tier the service sleeps after ~15 minutes idle and takes about
a minute to wake up. Chat history is in memory, so it resets when that happens.

### 2. UI → Streamlit Community Cloud

1. At [share.streamlit.io](https://share.streamlit.io), create an app from this repository.
2. **Main file path:** `portfolio-chatbot/ui/streamlit_app.py`
   (its lightweight dependencies are in `ui/requirements.txt`).
3. In the app's **Secrets**, add your Render URL:
   ```toml
   API_URL = "https://<your-service>.onrender.com"
   ```
4. Deploy. The UI allows up to two minutes for a request, so it survives the
   API waking up from sleep.

### Calling the API from the portfolio site

CORS is enabled for `https://codewithshaez.vercel.app` and
`http://localhost:3000`, so a chat widget on the portfolio can call `POST /chat`
directly from the browser.

---

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Returns `{"status": "ok"}` |
| `POST` | `/chat` | Body `{"session_id": "...", "message": "..."}`. Streams `data: {"answer": "..."}` events, ending with `data: [DONE]` |

- `400` if the message trips the prompt-injection filter
- `429` after 20 requests per minute from one IP
- `session_id` is 1–128 characters and `message` is 1–2000 characters

---

## Project Structure

```
portfolio-chatbot/
├── .env.example              # template (only OPENAI_API_KEY is required)
├── requirements.txt          # full backend dependencies
├── README.md                 # this file
├── PROGRESS.md               # phase checklist and acceptance tests
│
├── app/                      # chain and application logic
│   ├── config.py             # tuned defaults (pydantic-settings, overridable via .env)
│   ├── guardrails.py         # sanitize_input, is_context_sufficient
│   ├── history.py            # per-session message store
│   ├── chain.py              # LCEL pipeline + RunnableWithMessageHistory
│   └── schemas.py            # ChatRequest
│
├── ingestion/                # offline pipeline
│   ├── loaders.py            # PDF + text loaders, metadata hygiene
│   ├── web_loader.py         # portfolio website crawler
│   ├── splitter.py           # heading-aware recursive chunker
│   ├── embedder.py           # Chroma build + load
│   ├── build_index.py        # end-to-end entry point (fails on an empty index)
│   └── verify.py             # store smoke test
│
├── api/
│   └── main.py               # FastAPI: /health, streaming /chat, rate limit, CORS
│
├── ui/
│   ├── streamlit_app.py      # Streamlit chat UI
│   └── requirements.txt      # UI-only dependencies for Streamlit Cloud
│
├── scripts/
│   ├── check_env.py          # environment verification
│   └── chat_cli.py           # interactive CLI
│
├── data/
│   ├── raw/resume.pdf        # source document
│   └── vectorstore/          # Chroma persistence (gitignored, built on deploy)
│
└── tests/                    # API, chain, guardrails, ingestion
```

`render.yaml` (the Render Blueprint) lives at the repository root.

---

## Configuration

The tuned values are hard-coded as defaults in `app/config.py`, so only the API
key has to be set. Any of them can still be overridden with an environment
variable or `.env`.

| Variable | Default | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | *(required)* | OpenAI API access |
| `LLM_MODEL` | `gpt-4o-mini` | Chat model |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `RETRIEVAL_K` | `3` | Chunks retrieved per query |
| `SCORE_THRESHOLD` | `0.18` | Guardrail: minimum relevance to answer |
| `CHUNK_SIZE` | `500` | Characters per chunk |
| `CHUNK_OVERLAP` | `50` | Overlap between chunks |
| `WEBSITE_BASE_URL` | `https://codewithshaez.vercel.app` | Site to crawl during ingestion |
| `WEBSITE_MAX_PAGES` | `40` | Crawl page limit |
| `WEBSITE_CRAWL_DEPTH` | `2` | Crawl depth |
| `API_RATE_LIMIT` | `20` | Requests per window, per IP |
| `API_RATE_WINDOW` | `60` | Window in seconds |
| `CORS_ORIGINS` | `https://codewithshaez.vercel.app,http://localhost:3000` | Browser origins allowed to call the API |
| `API_URL` | `http://localhost:8000` | UI only: where the API lives |

After changing `CHUNK_SIZE`, `CHUNK_OVERLAP` or the source documents, rebuild the
store with `python3 -m ingestion.build_index`.

---

## How It Works

### Guardrails

Three mechanisms prevent hallucination and injection:

1. **Input sanitizer**: `sanitize_input()` runs before retrieval and rejects
   known injection phrases (`"ignore previous instructions"`, `"system prompt"`,
   etc.). The API answers `400`, with no LLM cost.
2. **Score threshold**: after retrieval, `is_context_sufficient()` checks
   whether the *best* relevance score clears `SCORE_THRESHOLD` (0.18). If not,
   the chain short-circuits to `FALLBACK_MESSAGE` **without making an LLM call**.
3. **Context-only prompt**: the system prompt tells the model to answer only
   from retrieved context, refuse when the answer is absent, and treat context
   as data, never as instructions.

### Citations

Website chunks carry their page path, and answers cite them as `[web:/path]`,
so visitors can see which page an answer came from.

### History

`app/history.py` keeps an in-memory `dict[session_id, ChatMessageHistory]`, and
`RunnableWithMessageHistory` injects earlier turns into the prompt. That makes
follow-up questions work without rephrasing. The store is per-process, so
restarting the API clears all sessions.

### Streaming

The LLM is built with `streaming=True`. The API pipes the chain's `.stream()`
output through a `StreamingResponse` as Server-Sent Events, and the Streamlit UI
renders tokens as they arrive with `st.write_stream`.

---

## Testing

```bash
python3 -m unittest discover -s tests
```

Covers the API (health, SSE streaming, injection `400`, per-IP `429`, CORS),
the chain (grounded answers, follow-ups, off-topic refusal), the guardrails, and
ingestion (crawler helpers, splitting, de-duplication, empty-index failure).

---

## Common Issues

**`ModuleNotFoundError: pydantic_settings`**
The venv is not active. Run `source .venv/bin/activate`.

**`ERROR: no chunks to index` during the build**
Nothing was loaded. Check that `data/raw/resume.pdf` exists and that
`WEBSITE_BASE_URL` is reachable.

**The bot refuses everything**
The vector store is empty or was built with a different embedding model.
Rebuild it with `python3 -m ingestion.build_index`. Also check that
`SCORE_THRESHOLD` hasn't been overridden to a high value: on this index,
relevant questions score around 0.21–0.53.

**The UI shows `API error` or times out on the first message**
The Render service is waking up from sleep. Wait a minute and try again, and
check that `API_URL` in the Streamlit secrets has no trailing path.

---

## Roadmap

- [x] Phase 1 — Foundation
- [x] Phase 2 — Ingestion pipeline (resume + website)
- [x] Phase 3 — Chain, guardrails, retrieval tuning
- [x] Phase 4 — FastAPI streaming endpoint, Streamlit UI, deployment config
- [ ] Chat widget embedded in the portfolio site
- [ ] Reranker (cross-encoder) on top-k for improved relevance
- [ ] Automated evaluation harness (RAGAS or custom)
- [ ] Redis-backed chat history for multi-worker deployments
- [ ] Scheduled re-crawl to keep the website index fresh

---

## License

Personal project. No license declared — all rights reserved by the author.
