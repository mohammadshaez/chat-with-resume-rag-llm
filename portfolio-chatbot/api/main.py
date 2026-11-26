"""FastAPI app."""
from fastapi import FastAPI
app = FastAPI(title="Portfolio Chatbot API", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chat")
def chat():
    raise NotImplementedError("Phase 4: stream chain output")
