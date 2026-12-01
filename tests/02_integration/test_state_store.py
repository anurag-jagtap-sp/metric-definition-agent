from datetime import UTC, datetime

from metric_agent import store

PAGE = store.Document(
    id="1001",
    space_key="IT",
    title="ARR definition",
    url="https://example.atlassian.net/wiki/spaces/IT/pages/1001",
    author="someone",
    last_modified=datetime(2026, 11, 1, tzinfo=UTC),
)

CHUNKS = [
    store.Chunk(
        ordinal=0,
        section_path="Finance KPIs > ARR > Definition",
        body="ARR is calculated as the sum of annualised contract value.",
        embedding=[1.0, 0.0, 0.0],
    ),
    store.Chunk(
        ordinal=1,
        section_path="Finance KPIs > Churn",
        body="Churn rate is the share of accounts lost in the period.",
        embedding=[0.0, 1.0, 0.0],
    ),
]


def test_keyword_search_finds_matching_chunk(conn):
    store.save_document_version(conn, PAGE, version=1, chunks=CHUNKS)

    hits = store.keyword_search(conn, "annualised contract value", k=5)

    assert [hit.section_path for hit in hits] == ["Finance KPIs > ARR > Definition"]
    assert hits[0].document_id == "1001"


def test_vector_search_returns_nearest_chunk_first(conn):
    store.save_document_version(conn, PAGE, version=1, chunks=CHUNKS)

    hits = store.vector_search(conn, [0.1, 0.9, 0.0], k=2)

    assert [hit.section_path for hit in hits] == [
        "Finance KPIs > Churn",
        "Finance KPIs > ARR > Definition",
    ]


def test_new_version_replaces_chunks_of_same_version(conn):
    store.save_document_version(conn, PAGE, version=1, chunks=CHUNKS)
    store.save_document_version(conn, PAGE, version=1, chunks=CHUNKS[:1])

    count = conn.execute("SELECT count(*) FROM chunks WHERE document_id = '1001'").fetchone()[0]
    assert count == 1


def test_older_version_is_kept_alongside_new_one(conn):
    store.save_document_version(conn, PAGE, version=1, chunks=CHUNKS)
    store.save_document_version(conn, PAGE, version=2, chunks=CHUNKS[:1])

    versions = conn.execute(
        "SELECT version FROM document_versions WHERE document_id = '1001' ORDER BY version"
    ).fetchall()
    assert versions == [(1,), (2,)]
