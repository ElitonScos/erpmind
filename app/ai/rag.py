"""Retrieval-Augmented Generation over the company knowledge base.

Production deployments store document embeddings in PostgreSQL using the
``pgvector`` extension and query them with the ``<=>`` cosine operator (see
``migrations/002_pgvector.sql``). When an embedding model is configured the
retriever ranks documents by cosine similarity over OpenAI embeddings; with no
key it falls back to lexical overlap so the pipeline stays fully functional
offline and under test.
"""
from __future__ import annotations

import math
import re

from app.config import get_settings

# Company / ERP policy knowledge. In production this is ingested from the
# company's documents and chunked; kept inline here for a self-contained demo.
KNOWLEDGE: list[str] = [
    "Orders below R$50 in total are auto-confirmed; larger orders stay queued "
    "for manual review before confirmation.",
    "The reorder policy flags any product whose stock is at or below 10 units; "
    "purchasing must raise a replenishment order within 48 hours.",
    "An invoice is considered overdue 30 days after issue. Accounts receivable "
    "reports should exclude invoices already marked as paid.",
    "Shipping is only allowed for orders in the 'confirmed' status; a queued or "
    "cancelled order can never be shipped.",
    "Customers on the enterprise plan receive net-45 payment terms; all other "
    "customers default to net-30.",
]

_settings = get_settings()


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _lexical_scores(query: str, docs: list[str]) -> list[float]:
    q = set(_tokenize(query))
    scores = []
    for doc in docs:
        d = set(_tokenize(doc))
        overlap = len(q & d)
        scores.append(overlap / (math.sqrt(len(d)) or 1))
    return scores


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


class Retriever:
    """Ranks knowledge-base documents against a query."""

    def __init__(self, docs: list[str] | None = None) -> None:
        self.docs = docs if docs is not None else KNOWLEDGE
        self._embeddings: list[list[float]] | None = None

    def _ensure_embeddings(self) -> None:
        if self._embeddings is not None:
            return
        from langchain_openai import OpenAIEmbeddings  # lazy: only when LLM enabled

        model = OpenAIEmbeddings(
            model="text-embedding-3-small", api_key=_settings.openai_api_key
        )
        self._embeddings = model.embed_documents(self.docs)

    def retrieve(self, query: str, k: int = 3) -> list[str]:
        if _settings.llm_enabled:
            self._ensure_embeddings()
            from langchain_openai import OpenAIEmbeddings

            model = OpenAIEmbeddings(
                model="text-embedding-3-small", api_key=_settings.openai_api_key
            )
            q_emb = model.embed_query(query)
            scores = [_cosine(q_emb, d_emb) for d_emb in self._embeddings]
        else:
            scores = _lexical_scores(query, self.docs)

        ranked = sorted(zip(scores, self.docs), key=lambda p: p[0], reverse=True)
        return [doc for score, doc in ranked[:k] if score > 0]
