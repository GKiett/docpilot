from datetime import UTC, datetime

import pytest

from src.domain.ingestion import (
    CorpusStatus,
    CorpusVersion,
    IngestionRun,
    IngestionRunStatus,
)


def test_pending_ingestion_run_can_be_created() -> None:
    run = IngestionRun(
        run_id="run-001",
        dataset="technical-docs",
        corpus_version="v1",
        status=IngestionRunStatus.PENDING,
        created_at=datetime.now(UTC),
    )

    assert run.run_id == "run-001"
    assert run.status is IngestionRunStatus.PENDING
    assert run.started_at is None
    assert run.completed_at is None


def test_running_ingestion_run_requires_started_at() -> None:
    with pytest.raises(
        ValueError,
        match="running ingestion run must have started_at",
    ):
        IngestionRun(
            run_id="run-001",
            dataset="technical-docs",
            corpus_version="v1",
            status=IngestionRunStatus.RUNNING,
            created_at=datetime.now(UTC),
        )


def test_succeeded_ingestion_run_can_store_counts() -> None:
    created_at = datetime(
        2026,
        8,
        12,
        10,
        0,
        tzinfo=UTC,
    )
    started_at = datetime(
        2026,
        8,
        12,
        10,
        1,
        tzinfo=UTC,
    )
    completed_at = datetime(
        2026,
        8,
        12,
        10,
        5,
        tzinfo=UTC,
    )

    run = IngestionRun(
        run_id="run-001",
        dataset="technical-docs",
        corpus_version="v1",
        status=IngestionRunStatus.SUCCEEDED,
        created_at=created_at,
        started_at=started_at,
        completed_at=completed_at,
        document_count=10,
        chunk_count=80,
    )

    assert run.status is IngestionRunStatus.SUCCEEDED
    assert run.document_count == 10
    assert run.chunk_count == 80


def test_failed_ingestion_run_requires_error_message() -> None:
    now = datetime.now(UTC)

    with pytest.raises(
        ValueError,
        match="failed ingestion run must contain error_message",
    ):
        IngestionRun(
            run_id="run-001",
            dataset="technical-docs",
            corpus_version="v1",
            status=IngestionRunStatus.FAILED,
            created_at=now,
            started_at=now,
            completed_at=now,
        )


def test_ingestion_run_rejects_negative_document_count() -> None:
    with pytest.raises(
        ValueError,
        match="document_count must be greater than or equal to 0",
    ):
        IngestionRun(
            run_id="run-001",
            dataset="technical-docs",
            corpus_version="v1",
            status=IngestionRunStatus.PENDING,
            created_at=datetime.now(UTC),
            document_count=-1,
        )


def test_staging_corpus_version_can_be_created() -> None:
    corpus = CorpusVersion(
        version="v1",
        dataset="technical-docs",
        collection_name="docpilot_dev_technical_docs_v1",
        embedding_model="BAAI/bge-m3",
        status=CorpusStatus.STAGING,
        created_at=datetime.now(UTC),
        source_run_id="run-001",
    )

    assert corpus.version == "v1"
    assert corpus.status is CorpusStatus.STAGING
    assert corpus.activated_at is None


def test_active_corpus_version_requires_activated_at() -> None:
    with pytest.raises(
        ValueError,
        match="active corpus must have activated_at",
    ):
        CorpusVersion(
            version="v1",
            dataset="technical-docs",
            collection_name="docpilot_dev_technical_docs_v1",
            embedding_model="BAAI/bge-m3",
            status=CorpusStatus.ACTIVE,
            created_at=datetime.now(UTC),
            source_run_id="run-001",
        )


def test_active_corpus_version_can_be_created() -> None:
    created_at = datetime(
        2026,
        8,
        12,
        10,
        0,
        tzinfo=UTC,
    )
    activated_at = datetime(
        2026,
        8,
        12,
        10,
        10,
        tzinfo=UTC,
    )

    corpus = CorpusVersion(
        version="v1",
        dataset="technical-docs",
        collection_name="docpilot_dev_technical_docs_v1",
        embedding_model="BAAI/bge-m3",
        status=CorpusStatus.ACTIVE,
        created_at=created_at,
        activated_at=activated_at,
        source_run_id="run-001",
    )

    assert corpus.status is CorpusStatus.ACTIVE
    assert corpus.activated_at == activated_at