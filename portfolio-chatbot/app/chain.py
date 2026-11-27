"""Assemble the conversational RAG chain with guardrails and memory."""
from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import (
    RunnableBranch,
    RunnableLambda,
    RunnablePassthrough,
)
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.vectorstores import VectorStore
from langchain_openai import ChatOpenAI

from app.config import settings
from app.guardrails import (
    FALLBACK_MESSAGE,
    SYSTEM_PROMPT,
    is_context_sufficient,
    sanitize_input,
)
from app.history import get_session_history


def build_chain(vectorstore: VectorStore) -> RunnableWithMessageHistory:
    """Retriever -> guardrail -> QA prompt -> streaming LLM, wrapped with memory."""

    llm = ChatOpenAI(
        model=settings.llm_model,
        temperature=0.3,
        streaming=True,
        api_key=settings.openai_api_key,
    )

    # --- 1. retrieval with scores (not just docs) ------------------------ #
    def format_docs(docs) -> str:
        if not docs:
            return "(no relevant context found)"
        formatted: list[str] = []
        for d in docs:
            if d.metadata.get("source") == "web":
                header = f"[web:{d.metadata.get('path', '/')}]"
            else:
                header = f"[{d.metadata.get('source', '?')} p{d.metadata.get('page', 0)}]"
            formatted.append(f"{header}\n{d.page_content}")
        return "\n\n".join(formatted)
        
    def retrieve_with_scores(input_dict: dict) -> dict:
        query = input_dict["input"]
        results = vectorstore.similarity_search_with_relevance_scores(
            query, k=settings.retrieval_k
        )
        docs = [doc for doc, _ in results]
        scores = [score for _, score in results]
        print(f"[debug] query={query!r} scores={[f'{s:.3f}' for s in scores]}")
        return {"docs": docs, "scores": scores}

    # --- 2. QA prompt (context-only guardrail) --------------------------- #
    attribution_note = (
        "When the context includes a `[web:/path]` header, you may mention "
        "that the information comes from the portfolio site; when it includes "
        "a PDF header, you may mention the resume."
    )
    qa_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", f"{SYSTEM_PROMPT} {attribution_note}\n\nContext:\n{{context}}"),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ]
    )

    # --- 3. guardrail branch: refuse before calling the LLM -------------- #
    def context_is_good(x: dict) -> bool:
        return is_context_sufficient(
            x["retrieved"]["scores"], settings.score_threshold
        )

    # --- 4. assemble the LCEL pipeline ----------------------------------- #
    chain = (
        # a) sanitize the raw input first
        RunnableLambda(lambda x: {**x, "input": sanitize_input(x["input"])})
        # b) retrieve docs + scores
        | RunnablePassthrough.assign(
            retrieved=RunnableLambda(retrieve_with_scores)
        )
        # c) format the context string
        | RunnablePassthrough.assign(
            context=RunnableLambda(
                lambda x: format_docs(x["retrieved"]["docs"])
            )
        )
        # d) branch: bad context -> fallback, good context -> generate
        | RunnableBranch(
            (
                lambda x: not context_is_good(x),
                RunnableLambda(lambda _x: {"answer": FALLBACK_MESSAGE}),
            ),
            qa_prompt
            | llm
            | StrOutputParser()
            | RunnableLambda(lambda answer: {"answer": answer}),
        )
    )

    # --- 5. wrap with message history ------------------------------------ #
    return RunnableWithMessageHistory(
        chain,
        get_session_history,
        input_messages_key="input",
        history_messages_key="chat_history",
        output_messages_key="answer",
    )

