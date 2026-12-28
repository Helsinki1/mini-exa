BEGIN;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    url text UNIQUE NOT NULL CHECK (btrim(url) <> ''),
    title text,
    content text NOT NULL CHECK (btrim(content) <> ''),
    published_at timestamptz,
    search_vector tsvector GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(title, '') || ' ' || content)
    ) STORED,
    embedding vector(1024),
    embedding_model_id text,
    CHECK ((embedding IS NULL) = (embedding_model_id IS NULL)),
    CHECK (vector_norm(embedding) > 0)
);

CREATE INDEX documents_lexemes ON documents USING gin (search_vector);
COMMIT;
