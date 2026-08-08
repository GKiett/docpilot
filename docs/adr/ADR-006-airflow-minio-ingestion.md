# ADR-006: Use Airflow for Production Ingestion Orchestration and MinIO for Artifacts

## Status

Accepted

## Context

DocPilot requires a reproducible document ingestion pipeline.

The core ingestion logic includes:

```text
load
→ normalize
→ chunk
→ embed
→ store
→ validate
→ publish
```

The ingestion implementation must be reusable and testable without requiring
a workflow orchestrator.

The approved architecture therefore separates:

```text
ingestion business modules
```

from:

```text
production orchestration
```

The `rag-ops` reference project demonstrates Airflow-based ingestion and
MinIO-based transfer/storage of intermediate document data.

DocPilot adopts these infrastructure roles but does not copy the reference
DAG directly.

## Decision

DocPilot V1 will use:

> **Apache Airflow for production ingestion orchestration and MinIO for raw
> and processed ingestion artifacts.**

The V1 production Airflow executor decision is:

```text
LocalExecutor
```

Core loaders, normalizers, chunkers, embedders, and vector-store adapters must
remain normal Python modules that can execute without Airflow.

## Implementation Order

Airflow must not be introduced before local ingestion works.

Required development order:

```text
local Python ingestion
→ test ingestion
→ embedding and ChromaDB
→ retrieval validation
→ later Airflow orchestration
```

Airflow is an orchestrator, not the implementation of ingestion business
logic.

## Target DAG

The production flow is conceptually:

```text
discover_sources
→ load_raw_documents
→ validate_raw_documents
→ parse_and_normalize
→ chunk_documents
→ embed_chunks
→ store_vectors
→ validate_index
→ publish_corpus
→ invalidate_cache
```

The final DAG implementation may group tasks where appropriate while
preserving these responsibilities.

## MinIO Responsibilities

MinIO stores large ingestion artifacts.

Logical object keys include:

```text
raw/{dataset}/{product}/{document_id}/original.md
```

and:

```text
processed/{dataset}/{run_id}/documents.jsonl
processed/{dataset}/{run_id}/chunks.jsonl
processed/{dataset}/{run_id}/manifest.json
```

PDF artifacts may use corresponding file extensions when PDF support is added
later.

## XCom Rule

Airflow XCom must contain only small coordination information such as:

```text
run_id
object key
dataset identifier
corpus version
status
small metadata
```

Large document bodies, chunk collections, embedding vectors, and processed
artifacts must not be transported through XCom.

Those artifacts belong in MinIO or their target storage systems.

## Idempotency

Ingestion tasks must be safe to retry.

Requirements include:

- deterministic document identifiers;
- deterministic chunk identifiers;
- checksum-based unchanged-document detection;
- idempotent vector upsert;
- no duplicate chunks after normal DAG reruns.

Retry must not silently multiply the indexed corpus.

## Publication Boundary

A new corpus must not become active simply because embedding or vector storage
finished.

Publication occurs only after index validation succeeds.

Conceptually:

```text
store
→ validate
→ publish active corpus
```

A failed run must not replace the currently active validated corpus.

## Failure Handling

Airflow task failure should produce an identifiable failed ingestion run.

Where applicable, failure information may be recorded in ingestion metadata
and manifests.

An incomplete pipeline must not be presented as a successfully published
corpus.

## Separation from Application Runtime

Normal RAG queries do not depend on Airflow being actively processing a DAG.

Airflow builds and publishes corpus versions.

The DocPilot API consumes an already active corpus.

## Consequences

### Positive

- reproducible production ingestion;
- retries and task-level observability;
- large artifacts kept outside XCom;
- local ingestion remains independently testable;
- corpus publication can be controlled.

### Negative

- Airflow introduces substantial infrastructure;
- MinIO requires lifecycle and credential management;
- DAG idempotency must be designed carefully;
- production ingestion becomes operationally more complex.

## Alternatives Considered

### Put All Ingestion Logic Inside Airflow Tasks

Rejected because core ingestion would become difficult to unit test and reuse
without Airflow.

### Local Scripts Only

Useful for the baseline but rejected as the final production ingestion
orchestration because the approved V1 architecture includes Airflow.

### Store Large Intermediate Data in XCom

Rejected because XCom is intended for coordination metadata rather than large
documents, chunk collections, or vectors.

## Relationship to the Reference Project

The reference project demonstrates:

```text
Airflow
→ load/chunk
→ MinIO
→ embed/store
→ ChromaDB
```

DocPilot preserves this general infrastructure pattern.

Important intentional differences include:

- DocPilot first implements local Markdown/TXT ingestion;
- DocPilot uses deterministic identities;
- DocPilot explicitly validates before corpus publication;
- DocPilot V1 uses `LocalExecutor`.

The reference repository's current Airflow configuration uses
`SequentialExecutor`; that setting is not copied because the approved
DocPilot architecture specifies `LocalExecutor`.

## Constraints

1. Airflow is production ingestion orchestration only.
2. Core ingestion modules must run without Airflow.
3. MinIO stores raw and processed large artifacts.
4. Large data and vectors must not be transported through XCom.
5. Tasks must be idempotent.
6. Retry must not create duplicate chunks.
7. Corpus publication occurs only after validation.
8. Failed ingestion must not replace the active corpus.
9. V1 Airflow uses LocalExecutor.

## Decision Review

A different orchestration or artifact-storage system requires a new
architecture decision.