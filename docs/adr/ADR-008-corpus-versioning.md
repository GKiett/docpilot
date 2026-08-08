# ADR-008: Use Explicit Corpus Versioning

## Status

Accepted

## Context

DocPilot answers questions from indexed documentation.

The indexed corpus can change because of:

- updated FastAPI or Docker documentation;
- changed normalization;
- changed chunking;
- changed metadata;
- re-ingestion;
- corrected source documents.

Silently modifying the only existing vector collection would make retrieval
results difficult to reproduce and would make cache entries ambiguous.

DocPilot therefore requires explicit corpus identity.

## Decision

DocPilot V1 will use:

> **Explicit corpus versioning for indexed document collections.**

Every published corpus belongs to a specific:

```text
dataset
corpus_version
```

The vector collection name includes that version.

## Collection Naming

ChromaDB collections follow:

```text
docpilot_{environment}_{dataset}_{corpus_version}
```

Example:

```text
docpilot_dev_technical_docs_v1
```

A new version may use:

```text
docpilot_dev_technical_docs_v2
```

`v2` must not silently overwrite `v1`.

## Active Corpus

Runtime retrieval operates against an explicitly active corpus version.

The application must not infer the active corpus merely from:

```text
latest modification time
largest version number
most recently created collection
```

Corpus activation is an explicit application decision backed by corpus
metadata.

## Publication Flow

A new version follows the logical flow:

```text
build
→ store vectors
→ validate index
→ publish / activate
```

Validation includes appropriate checks such as:

```text
document count
chunk count
required metadata
missing vectors
sample retrieval
```

A corpus must not become active before required validation succeeds.

## Failed Ingestion

If ingestion for a new version fails:

```text
current active corpus
```

must remain usable.

An incomplete new collection must not automatically replace it.

## Rollback

At least the previous usable corpus version should remain available so the
system can roll back when necessary.

Rollback consists conceptually of changing the active version rather than
reconstructing the entire previous corpus from scratch.

## Cache Isolation

Corpus version is part of cache identity.

Therefore:

```text
cache entry for v1
```

must not be reused as a valid:

```text
cache entry for v2
```

after a new corpus becomes active.

Old cache entries may expire naturally or be invalidated according to the
cache implementation.

Correctness does not depend solely on deleting them because the version is
part of the cache namespace/key.

## Retrieval Isolation

Queries for one corpus version must not accidentally mix document chunks from
another version.

Retrieval filters and collection selection must preserve corpus isolation.

This allows retrieval evaluation to be reproduced against a known version.

## Ingestion Metadata

PostgreSQL may track corpus and ingestion metadata such as:

```text
corpus version
dataset
ingestion run
active version
publication information
```

The exact schema is finalized during the persistence and ingestion
implementation steps.

The architectural requirement is that the active corpus identity is explicit
and persistent.

## Deterministic Documents and Chunks

Corpus versioning complements deterministic IDs.

Within a corpus version:

```text
unchanged document
→ deterministic document_id
→ deterministic chunk_id
```

Normal reruns should not create duplicates.

Across corpus versions, the system can retain reproducible collections even
when content or processing changes.

## Observability

Requests should eventually include:

```text
dataset
corpus_version
```

in tracing metadata.

This allows retrieval and answer behaviour to be associated with the exact
indexed corpus used for a request.

## Consequences

### Positive

- reproducible retrieval evaluation;
- safe corpus publication;
- rollback capability;
- cache isolation;
- easier debugging;
- prevents silent replacement of production data.

### Negative

- old collections consume storage;
- activation lifecycle must be managed;
- stale versions eventually require retention/cleanup policy;
- ingestion and cache configuration become version-aware.

## Alternatives Considered

### Single Mutable Collection

Rejected because content changes would silently alter retrieval behaviour and
make evaluation difficult to reproduce.

### Delete Old Corpus Immediately

Rejected because it would remove straightforward rollback capability.

### Encode Version Only in Document Metadata

Rejected as the primary isolation mechanism because collection-level version
separation is clearer and was already selected in the approved architecture.

## Relationship to Cache and Ingestion

Corpus versioning connects three major components:

```text
Ingestion
    ↓
publish corpus version
    ↓
Retrieval
    ↓
version-aware cache
```

When a new corpus is activated:

1. the API begins using the new active version;
2. cache identity changes to the new version;
3. old corpus data remains available according to retention/rollback policy.

## Constraints

1. Every indexed runtime corpus has an explicit version.
2. ChromaDB collection names include corpus version.
3. New versions do not silently overwrite old versions.
4. A corpus becomes active only after validation.
5. Failed ingestion does not replace the active corpus.
6. The previous usable version remains available for rollback.
7. Corpus version is part of cache identity.
8. Retrieval must not mix corpus versions.
9. Runtime traces should record the corpus version.

## Decision Review

Changing corpus lifecycle semantics requires a new architecture decision
because corpus identity affects retrieval, cache correctness, ingestion, and
evaluation.