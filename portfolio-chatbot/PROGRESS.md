# Project Progress — Portfolio Chatbot RAG

Last updated: 2026-11-27T21:14:00+05:30

## Phase 1 — Foundation ✅ COMPLETE
- [x] venv created and activated
- [x] scaffold.py generated 26 files
- [x] requirements.txt installed
- [x] check_env.py passes

## Phase 2 — Ingestion ✅ COMPLETE
- [x] loaders.py — PyPDFLoader + TextLoader, whitespace normalized, page=None sanitized to 0
- [x] splitter.py — RecursiveCharacterTextSplitter, 15 chunks from resume.pdf
- [x] embedder.py — Chroma persisted (cosine space), metadata sanitized (no None)
- [x] build_index.py — end-to-end pipeline works
- [x] verify.py — store loads, 15 chunks confirmed

## Phase 3 — Chain / Guardrails / History ✅ COMPLETE
- [x] app/guardrails.py written (sanitize_input, is_context_sufficient)
- [x] app/history.py written (in-memory dict keyed by session_id)
- [x] app/chain.py written (RunnableWithMessageHistory + RunnableBranch, duplicate helper removed)
- [x] scripts/chat_cli.py verified end-to-end (grounded answer, follow-up memory, off-topic fallback, injection block)
- [x] Resolved retrieval issue: `resume.pdf` had `\n \n` word-per-line artifacts (cleaned in `loaders.py` + rebuilt index), and `SCORE_THRESHOLD=0.18` separates on-topic (`0.208–0.526`) from off-topic (`0.103–0.157`).

## Phase 3.5 — Website Ingestion ✅ COMPLETE
- [x] `ingestion/web_loader.py` — `RecursiveUrlLoader` (depth 2, `use_async=True`, `prevent_outside=True`) + BeautifulSoup extractor
- [x] metadata contract — `source=web`, `url`, `path`, `title`, `page=0`, `fetched_at`
- [x] `ingestion/splitter.py` — heading-aware separators for web docs, title prepended to first chunk
- [x] `ingestion/build_index.py` — `--no-web` flag, per-source summary (`resume.pdf: 2 docs | web: 15 docs | 109 chunks`), URL & chunk dedupe
- [x] `app/config.py` / `.env` / `.env.example` — `website_*` fields added
- [x] `app/chain.py` — `[web:/path]` citations in `format_docs()` and source-attribution note in `qa_prompt`
- [x] Verification — all 6 acceptance tests passed:
  | Query | Top Score | Top Hit |
  | --- | --- | --- |
  | `what does the blog say about tailwind` | `0.572` | `web` (`/blog/post15`) |
  | `what projects has shaez built` | `0.596` / `0.497` | `resume.pdf` / `web` (`/projects`) |
  | `what is the airspeed of a swallow` | `0.190` | `web` (`/projects/next-gen-ai-dev-kit`) |

### Freshness note
The website crawl is a one-shot offline step. Keeping the index current requires re-running `python3 -m ingestion.build_index` and redeploying the backend (or adding a scheduled GitHub Action later).

## Phase 4 — API + UI + Deploy ✅ COMPLETE
- [x] api/main.py — FastAPI `GET /health` and `POST /chat` SSE streaming
- [x] api/main.py — per-IP rate limiting (429) and input sanitization (400)
- [x] ui/streamlit_app.py — chat UI with `session_state`, streaming SSE client, `API_URL` env var
- [x] Deployment config — `render.yaml` Blueprint for the API (builds the index on deploy, fails on an empty index), `ui/requirements.txt` + `API_URL` secret for Streamlit Community Cloud
- [x] CORS for the portfolio site, tuned defaults (`SCORE_THRESHOLD=0.18`, `RETRIEVAL_K=3`) hard-coded in `app/config.py`

## Blockers / Notes
- Deferred: reranker, eval harness, Redis-backed chat history (in-memory only for single-process Phase 4).
- Note: `resume.pdf` does not mention `LangChain`, so `langchain` queries score low; AI/LLM queries (`0.356`) and name/candidate queries (`0.208–0.526`) retrieve accurately.
