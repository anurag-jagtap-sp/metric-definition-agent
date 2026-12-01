"""State store on PostgreSQL with pgvector: documents, chunks, formula candidates, embeddings.

Runs on a local PostgreSQL now and on Cloud SQL later. Only STATE_DATABASE_URL changes.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import psycopg

SCHEMA_TEMPLATE = """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id text PRIMARY KEY,
    space_key text NOT NULL,
    title text NOT NULL,
    url text NOT NULL,
    author text,
    last_modified timestamptz
);

CREATE TABLE IF NOT EXISTS document_versions (
    document_id text NOT NULL REFERENCES documents (id),
    version int NOT NULL,
    fetched_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (document_id, version)
);

CREATE TABLE IF NOT EXISTS chunks (
    id bigserial PRIMARY KEY,
    document_id text NOT NULL,
    version int NOT NULL,
    ordinal int NOT NULL,
    section_path text NOT NULL,
    body text NOT NULL,
    body_tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED,
    FOREIGN KEY (document_id, version) REFERENCES document_versions (document_id, version),
    UNIQUE (document_id, version, ordinal)
);
CREATE INDEX IF NOT EXISTS chunks_body_tsv ON chunks USING gin (body_tsv);

CREATE TABLE IF NOT EXISTS formula_candidates (
    id bigserial PRIMARY KEY,
    chunk_id bigint NOT NULL REFERENCES chunks (id),
    span text NOT NULL,
    detector text NOT NULL,
    status text NOT NULL DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS embeddings (
    chunk_id bigint PRIMARY KEY REFERENCES chunks (id),
    embedding vector({dimensions}) NOT NULL
);

CREATE TABLE IF NOT EXISTS ingest_runs (
    id bigserial PRIMARY KEY,
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    status text NOT NULL DEFAULT 'running',
    stats jsonb
);
"""


@dataclass(frozen=True)
class Document:
    id: str
    space_key: str
    title: str
    url: str
    author: str | None
    last_modified: datetime | None


@dataclass(frozen=True)
class Chunk:
    ordinal: int
    section_path: str
    body: str
    embedding: Sequence[float] | None = None


@dataclass(frozen=True)
class Hit:
    chunk_id: int
    document_id: str
    section_path: str
    body: str
    score: float


def connect(url: str, schema: str | None = None) -> psycopg.Connection:
    """Open a connection. `schema` puts that schema first on the search path (used by tests)."""
    options = f"-c search_path={schema},public" if schema else None
    return psycopg.connect(url, options=options)


def create_schema(conn: psycopg.Connection, dimensions: int) -> None:
    """Create the tables and indexes if missing. `dimensions` must match the embedding model."""
    conn.execute(SCHEMA_TEMPLATE.format(dimensions=int(dimensions)))
    conn.commit()


def save_document_version(
    conn: psycopg.Connection, document: Document, version: int, chunks: Sequence[Chunk]
) -> None:
    """Store one version of a page with its chunks, replacing earlier chunks of that version."""
    with conn.transaction():
        conn.execute(
            """
            INSERT INTO documents (id, space_key, title, url, author, last_modified)
            VALUES (%(id)s, %(space_key)s, %(title)s, %(url)s, %(author)s, %(last_modified)s)
            ON CONFLICT (id) DO UPDATE SET
                title = EXCLUDED.title,
                url = EXCLUDED.url,
                author = EXCLUDED.author,
                last_modified = EXCLUDED.last_modified
            """,
            document.__dict__,
        )
        conn.execute(
            """
            INSERT INTO document_versions (document_id, version) VALUES (%s, %s)
            ON CONFLICT (document_id, version) DO NOTHING
            """,
            (document.id, version),
        )
        conn.execute(
            """
            DELETE FROM embeddings WHERE chunk_id IN (
                SELECT id FROM chunks WHERE document_id = %s AND version = %s
            )
            """,
            (document.id, version),
        )
        conn.execute(
            "DELETE FROM chunks WHERE document_id = %s AND version = %s",
            (document.id, version),
        )
        for chunk in chunks:
            chunk_id = conn.execute(
                """
                INSERT INTO chunks (document_id, version, ordinal, section_path, body)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (document.id, version, chunk.ordinal, chunk.section_path, chunk.body),
            ).fetchone()[0]
            if chunk.embedding is not None:
                conn.execute(
                    "INSERT INTO embeddings (chunk_id, embedding) VALUES (%s, %s::vector)",
                    (chunk_id, _vector_literal(chunk.embedding)),
                )


def keyword_search(conn: psycopg.Connection, query: str, k: int) -> list[Hit]:
    """Full-text search over chunk bodies, best match first."""
    rows = conn.execute(
        """
        SELECT id, document_id, section_path, body,
               ts_rank_cd(body_tsv, websearch_to_tsquery('english', %(query)s)) AS score
        FROM chunks
        WHERE body_tsv @@ websearch_to_tsquery('english', %(query)s)
        ORDER BY score DESC
        LIMIT %(k)s
        """,
        {"query": query, "k": k},
    ).fetchall()
    return [Hit(*row) for row in rows]


def vector_search(conn: psycopg.Connection, embedding: Sequence[float], k: int) -> list[Hit]:
    """Nearest chunks by cosine similarity, most similar first."""
    rows = conn.execute(
        """
        SELECT c.id, c.document_id, c.section_path, c.body,
               1 - (e.embedding <=> %(query)s::vector) AS score
        FROM embeddings e JOIN chunks c ON c.id = e.chunk_id
        ORDER BY e.embedding <=> %(query)s::vector
        LIMIT %(k)s
        """,
        {"query": _vector_literal(embedding), "k": k},
    ).fetchall()
    return [Hit(*row) for row in rows]


def _vector_literal(values: Sequence[float]) -> str:
    return "[" + ",".join(str(float(value)) for value in values) + "]"
