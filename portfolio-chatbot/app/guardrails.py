"""Guardrails."""
FALLBACK_MESSAGE = "Sorry, I wasn't provided with information that answers your question."

def sanitize_input(text):
    raise NotImplementedError("Phase 3: implement sanitize_input")

def is_context_sufficient(scores, threshold):
    raise NotImplementedError("Phase 3: implement is_context_sufficient")
