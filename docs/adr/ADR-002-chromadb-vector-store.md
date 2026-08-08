# ADR-002: Use ChromaDB as the Vector Store

## Status

Accepted

## Context

DocPilot requires a vector store for Retrieval-Augmented Generation.

The vector store must support the storage and retrieval of indexed technical
documentation for the initial FastAPI and Docker corpus.

The retrieval pipeline requires capabilities including:

- storing embedding vectors;
- storing document chunk content;
- storing citation and filtering metadata;
- vector similarity search;
- metadata filtering;
- top-k retrieval;
- deterministic chunk upsert;
- deletion of chunks belonging to a document;
- separation between corpus versions.

The approved DocPilot architecture identifies ChromaDB as the vector database.

The `rag-ops` reference project also demonstrates the use of ChromaDB for
document embedding storage and similarity retrieval. DocPilot uses this as an
implementation reference but introduces stronger application boundaries and
corpus-versioning requirements.

## Decision

DocPilot V1 will use:

> **ChromaDB as the vector database for indexed document chunks.**

ChromaDB is responsible for storing and retrieving vectorized document
chunks used by the Retrieval Service.

The initial infrastructure adapter will be:

```text
ChromaVectorStore
```

which implements the application-level:

```text
VectorStore
```

interface.

Conceptually:

```text
RetrievalService
        ↓
    VectorStore
        ↑
ChromaVectorStore
        ↓
     ChromaDB
```

The Retrieval Service must not depend directly on the ChromaDB client.

---

## Stored Data

Each indexed chunk must contain an embedding vector and sufficient
application metadata.

The logical stored data includes:

```text
embedding vector
chunk content
document_id
chunk_id
title
source_url
section / section_path
page_number
language
product
product_version
dataset
corpus_version
checksum
chunk_index
```

Not every field must be non-null for every document type.

For example:

```text
page_number = null
```

is expected for Markdown and TXT documents.

Citation-related metadata must remain associated with the indexed chunk so
that trusted citation objects can later be created by the backend.

---

## Collection Versioning

Chroma collections must explicitly include the corpus version.

Collection naming follows:

```text
docpilot_{environment}_{dataset}_{corpus_version}
```

Example:

```text
docpilot_dev_technical_docs_v1
```

Another corpus version therefore uses a different collection:

```text
docpilot_dev_technical_docs_v2
```

Publishing `v2` must not silently overwrite `v1`.

This separation supports:

- controlled corpus publication;
- rollback;
- reproducible retrieval evaluation;
- cache invalidation by corpus version;
- debugging of index changes.

The active corpus version is managed at the application or corpus-metadata
level rather than inferred from whichever collection was most recently
modified.

---

## Deterministic Chunk Identity

DocPilot ingestion must use deterministic chunk identifiers.

Conceptually:

```text
document identity
+
stable chunk position / content identity
→ deterministic chunk_id
```

The same unchanged document processed repeatedly should produce the same
chunk identifiers.

The vector-store adapter uses those deterministic identifiers when
upserting chunks.

This requirement prevents normal ingestion reruns from creating duplicate
vectors for the same unchanged chunks.

Random identifiers generated for every ingestion run must not be used as
the long-term identity of unchanged DocPilot chunks.

---

## Upsert Behaviour

The vector-store abstraction must support idempotent upsert behaviour.

Conceptually:

```python
await vector_store.upsert(chunks)
```

If a chunk with the same deterministic identifier already exists in the
target corpus collection, its stored representation may be updated rather
than duplicated.

An ingestion rerun of unchanged content must not continuously increase the
number of vectors.

---

## Search Behaviour

The application-level vector store must eventually support operations
conceptually equivalent to:

```python
await vector_store.search(
    query_vector,
    top_k,
    filters,
)
```

Search must support:

- vector similarity;
- top-k selection;
- applicable metadata filtering.

Initial metadata filters may include:

```text
dataset
product
language
product_version
```

The vector-store adapter returns application/domain representations rather
than exposing ChromaDB objects to the Retrieval Service.

---

## Delete Behaviour

The application needs to be able to remove the vectors belonging to a
document.

Conceptually:

```python
await vector_store.delete_document(document_id)
```

Deleting or replacing a document must remove the appropriate chunks without
requiring retrieval business logic to know ChromaDB-specific APIs.

---

## Collection Statistics

The vector-store abstraction should expose limited collection information
needed for ingestion validation and operational checks.

Conceptually:

```python
await vector_store.collection_stats()
```

Useful information may include:

```text
collection name
corpus version
chunk count
```

The application API should not expose raw internal ChromaDB client objects.

---

## Metadata Rules

Metadata stored in ChromaDB must remain simple and compatible with the
selected ChromaDB representation.

Complex application structures such as a section path may be normalized
into a storage-compatible representation by the infrastructure adapter.

The domain model remains the source of truth for the application-level
representation.

Infrastructure storage limitations must not leak unnecessarily into
business logic.

---

## Embedding Boundary

ChromaDB is the vector store, but it is not the embedding business service.

Embedding is accessed separately through:

```text
EmbeddingProvider
```

The default DocPilot embedding implementation uses:

```text
BAAI/bge-m3
```

through:

```text
sentence-transformers
```

Conceptually:

```text
text
 ↓
EmbeddingProvider
 ↓
vector
 ↓
VectorStore
 ↓
ChromaDB
```

This separation allows embedding and vector-storage implementations to
evolve independently.

---

## Retrieval Boundary

The Retrieval Service must not contain code such as:

```python
import chromadb
```

for normal vector-store operations.

Instead:

```text
RetrievalService
        ↓
    VectorStore
```

The ChromaDB implementation belongs under the infrastructure layer.

Target placement:

```text
src/infrastructure/vector_store/
```

The precise file structure will be implemented in the corresponding
development step.

---

## Failure Handling

ChromaDB-specific failures must not leak directly through the business API.

The ChromaDB adapter must eventually translate infrastructure failures into
application or domain-level errors.

For example, an unavailable vector store may become an error conceptually
equivalent to:

```text
VECTOR_STORE_UNAVAILABLE
```

The API layer then maps that error to the standard DocPilot error response.

A ChromaDB failure is different from:

```text
insufficient_context
```

`insufficient_context` means retrieval worked but evidence was not
sufficient.

A vector-store failure means retrieval infrastructure did not operate
successfully.

---

## Persistence Responsibilities

ChromaDB stores indexed document vectors and associated chunk metadata.

ChromaDB is not the source of truth for:

```text
chat history
sessions
message persistence
cache entries
LLM traces
raw ingestion artifacts
```

Those responsibilities belong to other architecture components:

```text
PostgreSQL → persistent chat/history and metadata
Redis Stack → exact and semantic cache
Langfuse → observability
MinIO → ingestion artifacts
```

This separation prevents ChromaDB from becoming a general-purpose database.

---

## Consequences

### Positive

Using ChromaDB provides:

- a dedicated vector-search component;
- similarity search for RAG retrieval;
- metadata-based filtering;
- a relatively simple development setup;
- alignment with the approved DocPilot architecture;
- alignment with patterns already demonstrated in the reference project;
- clear separation between vector storage and relational persistence.

### Negative

The decision introduces:

- an additional infrastructure dependency;
- collection lifecycle management;
- metadata compatibility constraints;
- the need to handle ChromaDB availability and connection failures;
- migration effort if another vector database is selected later.

These costs are acceptable for DocPilot V1.

---

## Alternatives Considered

### PostgreSQL with pgvector

PostgreSQL with pgvector could combine relational metadata and vector storage
in the same database.

It is not selected for V1 because the approved architecture already assigns
different responsibilities:

```text
PostgreSQL → persistent history and metadata
ChromaDB    → vector retrieval
```

Changing this would modify an already approved architecture decision without
a demonstrated V1 requirement.

### FAISS

FAISS can provide efficient local vector similarity search.

It is not selected as the primary V1 vector database because DocPilot needs
a persistent vector-store service with metadata and collection management
consistent with the approved architecture.

### Redis Vector Search

Redis Stack already exists in the architecture and supports vector search.

However, Redis Stack is assigned to:

```text
exact cache
semantic cache
```

Using the same Redis instance as the primary document vector store would
merge responsibilities that the approved DocPilot architecture intentionally
keeps separate.

---

## Relationship to the rag-ops Reference

The `rag-ops` reference project demonstrates a ChromaDB-based retrieval
implementation and metadata-filtered similarity search.

DocPilot preserves the useful pattern:

```text
documents
→ embeddings
→ ChromaDB
→ similarity retrieval
```

but intentionally changes several details.

DocPilot requires:

1. a `VectorStore` application abstraction;
2. deterministic chunk identifiers;
3. idempotent upsert behaviour;
4. explicit corpus-versioned collections;
5. domain/application results rather than raw ChromaDB objects.

Reference implementation details that conflict with these requirements must
not be copied directly.

---

## Constraints

This decision establishes the following V1 constraints:

1. ChromaDB is the primary vector database for indexed technical documents.
2. Retrieval business logic must access it through `VectorStore`.
3. Chunk identifiers must be deterministic.
4. Ingestion reruns must not create duplicate unchanged chunks.
5. Corpus versions must use explicit collection separation.
6. Citation metadata required by DocPilot must remain associated with stored
   chunks.
7. ChromaDB must not become the primary chat-history or cache database.
8. ChromaDB infrastructure failures must be translated before reaching the
   public API.

---

## Decision Review

This ADR may be reconsidered if future retrieval evaluation, scalability,
operational requirements, or storage constraints demonstrate that ChromaDB
is no longer appropriate.

Changing the vector database requires a new architecture decision.

The application-level `VectorStore` boundary should minimize the impact of
such a change.