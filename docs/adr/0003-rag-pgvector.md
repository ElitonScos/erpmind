# ADR 0003 - RAG over pgvector with a lexical fallback

## Status
Accepted

## Context
Policy questions ("can a queued order ship?", "what are the payment terms?")
must be answered from company documents, not invented by the model. We already
run PostgreSQL for the ERP data.

## Decision
Store knowledge-base chunks and their embeddings in PostgreSQL using the
`pgvector` extension, and retrieve them with the cosine operator (`<=>`) and an
IVFFlat index (`migrations/002_pgvector.sql`). Embeddings use
`text-embedding-3-small`.

When no embedding model is configured, the retriever falls back to lexical
overlap scoring so the pipeline stays functional offline and under test.

## Consequences
- One datastore for both transactional and vector data - less operational
  surface than adding a dedicated vector database.
- pgvector's IVFFlat scales to large corpora; for very large / high-QPS
  workloads a dedicated vector DB (Qdrant, Weaviate) could be revisited.
- The lexical fallback is not semantic; it exists for resilience and testing,
  not as the production retrieval quality bar.
