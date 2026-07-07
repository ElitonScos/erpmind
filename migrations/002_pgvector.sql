-- Production vector store for RAG.
-- Enables the pgvector extension and a table to hold knowledge-base chunks and
-- their embeddings. The application ranks documents with the cosine operator:
--
--   SELECT content
--   FROM knowledge_chunks
--   ORDER BY embedding <=> :query_embedding
--   LIMIT :k;
--
-- text-embedding-3-small produces 1536-dimensional vectors.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id          BIGSERIAL PRIMARY KEY,
    content     TEXT NOT NULL,
    embedding   vector(1536) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Approximate nearest-neighbour index for fast similarity search at scale.
CREATE INDEX IF NOT EXISTS knowledge_chunks_embedding_idx
    ON knowledge_chunks
    USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);
