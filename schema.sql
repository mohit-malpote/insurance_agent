-- Schema for Insurance Copilot RAG System (Neon PostgreSQL + pgvector)

-- 1. Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 2. Drop existing table if exists (for clean re-runs)
DROP TABLE IF EXISTS insurance_docs;

-- 3. Create insurance_docs table
CREATE TABLE insurance_docs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_id VARCHAR(100) NOT NULL,
    policy_name VARCHAR(255) NOT NULL,
    is_preloaded BOOLEAN DEFAULT FALSE,
    user_session_id VARCHAR(100) DEFAULT 'global',
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}'::jsonb,
    embedding VECTOR(768),
    -- Generated tsvector column for BM25 / full-text search
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED
);

-- 4. Indexes for fast query performance
CREATE INDEX IF NOT EXISTS idx_insurance_docs_policy_id ON insurance_docs(policy_id);
CREATE INDEX IF NOT EXISTS idx_insurance_docs_session_id ON insurance_docs(user_session_id);
CREATE INDEX IF NOT EXISTS idx_insurance_docs_preloaded ON insurance_docs(is_preloaded);

-- 5. HNSW index on vector embedding (Cosine similarity)
CREATE INDEX IF NOT EXISTS idx_insurance_docs_embedding_hnsw 
ON insurance_docs USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- 6. GIN index for full-text / BM25 keyword search
CREATE INDEX IF NOT EXISTS idx_insurance_docs_tsv ON insurance_docs USING gin(tsv);

-- 7. Metadata JSONB GIN index for fast filtering
CREATE INDEX IF NOT EXISTS idx_insurance_docs_metadata ON insurance_docs USING gin(metadata);
