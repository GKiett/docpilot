# DocPilot — System Architecture

## 1. Overview

DocPilot is a production-oriented bilingual Vietnamese-English
question-answering system for technical documentation using
Retrieval-Augmented Generation (RAG) and LLMOps practices.

DocPilot V1 focuses on indexed FastAPI and Docker documentation.

The architecture is:

> **A modular monolith for the DocPilot RAG Service, combined with
> independent infrastructure services deployed with Docker Compose.**

The RAG application is not split into independent Retrieval, Generation,
Cache, Guardrail, and History microservices in V1.

---

## 2. Architecture Sources

The DocPilot architecture is based on:

1. The approved DocPilot architecture diagram.
2. The DocPilot project requirements and architecture decisions.
3. The initial `docpilot-starter` repository structure.
4. The `rag-ops` reference project.

The `rag-ops` project is used as an implementation reference for patterns
such as:

- blocking and streaming APIs;
- cache layers;
- retrieval;
- document ingestion;
- ChromaDB;
- LiteLLM;
- Langfuse;
- Airflow;
- MinIO.

DocPilot does not copy the complete `rag-ops` architecture or implementation.

---

## 3. Architecture Goals

The architecture must ensure that:

1. Answers use only evidence from indexed documentation.
2. Every `completed` answer contains validated citations.
3. Insufficient evidence produces `insufficient_context`.
4. Vietnamese and English questions are supported.
5. Business logic is separated from infrastructure implementations.
6. Local ingestion works before Airflow is introduced.
7. Components can be tested using fake implementations.
8. RAG requests can eventually be traced end-to-end.
9. The complete V1 system can run using Docker Compose.
10. Development follows the approved implementation order.

---

## 4. High-Level Architecture

```mermaid
flowchart LR
    Developer[Developer] -->|Commit| GitHub[GitHub]
    GitHub -->|GitHub Actions| Registry[Container Registry]
    Registry -->|Pull image| API

    User[User] --> WebUI[Open WebUI]
    WebUI --> API[DocPilot FastAPI]

    subgraph RAG["DocPilot RAG Service"]
        API --> InputGuard[Input Guardrails]
        InputGuard --> Cache[Cache Service]
        Cache --> Orchestrator[RAG Orchestrator]

        Orchestrator --> History[Chat History Service]

        Orchestrator --> Retrieval[Retrieval Service]
        Retrieval --> VectorDB[(ChromaDB)]

        Orchestrator --> Generator[Generation Service]
        Generator --> LiteLLM[LiteLLM Gateway]

        Generator --> OutputGuard[Output Guardrails]
        OutputGuard --> CitationValidator[Citation Validator]
    end

    History --> PostgreSQL[(PostgreSQL)]

    Cache --> Redis[(Redis Stack)]

    LiteLLM --> Providers[Configured LLM Providers]

    API --> Langfuse[Langfuse]
    Retrieval --> Langfuse
    Generator --> Langfuse
    InputGuard --> Langfuse
    OutputGuard --> Langfuse

    subgraph Ingestion["Data Ingestion Pipeline"]
        Sources[Public source / Raw documents]
        Airflow[Apache Airflow]
        MinIO[(MinIO)]
        Loader[Load & Parse]
        Chunker[Normalize & Chunk]
        Embedder[Embedding]
        Store[Store Vectors]

        Sources --> Airflow
        Airflow --> Loader

        Loader --> MinIO
        Loader --> Chunker

        Chunker --> MinIO
        Chunker --> Embedder

        Embedder --> Store
        Store --> VectorDB
    end
```

---

## 5. Architectural Style

### 5.1 Modular Monolith

The DocPilot RAG application is one primary FastAPI deployment unit.

Internally, it is separated into modules for:

- API;
- domain;
- schemas;
- RAG orchestration;
- retrieval;
- generation;
- citation validation;
- history;
- cache;
- guardrails;
- observability;
- ingestion support;
- infrastructure adapters.

Conceptually:

```text
docpilot-api
├── API
├── RAG orchestration
├── retrieval
├── generation
├── citation validation
├── history
├── cache
├── guardrails
└── observability
```

This separation is logical and modular.

These modules are not separate application microservices in V1.

### 5.2 Independent Infrastructure Services

Infrastructure services run independently from `docpilot-api`.

They include:

```text
PostgreSQL
Redis Stack
ChromaDB
LiteLLM Proxy
Langfuse
Airflow
MinIO
Open WebUI
```

They may run in separate Docker containers while the business application
remains a modular monolith.

---

## 6. DocPilot API

### Technology

The main application uses:

```text
Python 3.12
FastAPI
Pydantic v2
Uvicorn
HTTPX
Tenacity
```

Streaming will use SSE.

### Responsibilities

The API layer is responsible for:

- HTTP request handling;
- schema validation;
- middleware;
- request identifiers;
- calling application services;
- returning blocking responses;
- returning streaming responses;
- exposing OpenAI-compatible endpoints for Open WebUI.

The API layer must not contain infrastructure-specific business logic.

---

## 7. RAG Orchestrator

The RAG Orchestrator coordinates the complete question-answering workflow.

Logical request flow:

```text
request
→ validation
→ input guardrails
→ history
→ cache
→ retrieval
→ evidence sufficiency check
→ generation
→ output guardrails
→ citation validation
→ persist history
→ cache validated result
→ response
```

The exact implementation may be introduced incrementally according to the
development roadmap.

The orchestrator must communicate through application interfaces.

It must not directly use:

```text
chromadb.Client
Redis client
PostgreSQL driver
LiteLLM-specific client
Langfuse-specific business logic
```

---

## 8. Retrieval Service

The Retrieval Service is responsible for:

1. Query preparation.
2. Query embedding.
3. Vector search.
4. Metadata filtering.
5. Duplicate removal.
6. Relevance thresholding.
7. Top-k selection.
8. Returning retrieved chunks with metadata.

Logical flow:

```text
query
→ normalize
→ embed
→ vector search
→ filter
→ deduplicate
→ relevance threshold
→ top-k
```

Retrieval must depend on abstractions such as:

```text
EmbeddingProvider
VectorStore
```

It must not depend directly on ChromaDB.

---

## 9. Embedding

The default embedding model for DocPilot V1 is:

```text
BAAI/bge-m3
```

The runtime implementation uses:

```text
sentence-transformers
```

Embedding must be accessed through an application interface.

Conceptually:

```python
class EmbeddingProvider(Protocol):
    async def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        ...

    async def embed_query(
        self,
        query: str,
    ) -> list[float]:
        ...
```

This allows the embedding implementation to change without requiring the
retrieval or ingestion business logic to be rewritten.

A reranker is not part of the initial V1 retrieval baseline.

A reranker may be introduced only if retrieval evaluation shows that it is
necessary.

---

## 10. ChromaDB

ChromaDB is the vector database for DocPilot V1.

It stores:

- document chunk content;
- embedding vectors;
- document identifiers;
- chunk identifiers;
- title;
- source URL;
- section information;
- page number when applicable;
- language;
- product;
- product version;
- dataset;
- corpus version;
- checksum.

Collection names follow:

```text
docpilot_{environment}_{dataset}_{corpus_version}
```

Example:

```text
docpilot_dev_technical_docs_v1
```

A new corpus version must not silently overwrite the previous corpus.

---

## 11. Generation Service

The Generation Service is responsible for:

- building grounded prompts;
- supplying retrieved context;
- invoking the LLM gateway;
- receiving structured generation output;
- returning the answer and selected internal source identifiers.

Generation must communicate through:

```text
LLMGateway
```

It must not call Groq, OpenAI, Gemini, Hugging Face, or another provider
directly.

---

## 12. LiteLLM Gateway

LiteLLM Proxy is the LLM gateway.

DocPilot communicates using model aliases such as:

```text
docpilot-chat-fast
docpilot-chat-quality
docpilot-chat-fallback
```

The concrete provider is deployment configuration.

LiteLLM may handle:

- model routing;
- provider fallback;
- retry;
- timeout;
- rate limiting;
- usage information;
- OpenAI-compatible provider access.

Business generation logic must remain independent of LiteLLM-specific
implementation details.

---

## 13. Citation Validation

Citation validation is deterministic application logic.

During generation, retrieved chunks are exposed using temporary identifiers:

```text
SOURCE_1
SOURCE_2
SOURCE_3
```

Example generation context:

```text
[SOURCE_1]
chunk_id: chunk-001
title: FastAPI Dependencies
content: ...

[SOURCE_2]
chunk_id: chunk-002
title: Dependency Injection
content: ...
```

The LLM may select only those internal source identifiers.

The backend maps:

```text
SOURCE_1
    ↓
RetrievedChunk
    ↓
chunk_id
document_id
title
source_url
section
page
retrieval_score
```

Citation metadata must come from indexed backend metadata.

The backend must not trust URLs or document metadata generated by the LLM.

A response cannot use:

```text
status = "completed"
```

unless citation validation succeeds.

---

## 14. Insufficient Context

`insufficient_context` is a normal application result.

It is not an infrastructure exception.

It is returned when retrieved evidence is not sufficient to support a
reliable answer.

Examples include:

- no chunks retrieved;
- all chunks below relevance threshold;
- retrieved context unrelated to the question;
- retrieved evidence insufficient to support the requested claim.

The result must follow:

```text
status = insufficient_context
citations = []
```

The system must not fill missing evidence using general LLM knowledge.

---

## 15. Chat History

PostgreSQL is the persistent source of truth for chat history.

The History Service is responsible for:

- chat sessions;
- user messages;
- assistant messages;
- structured citations;
- loading bounded conversation context;
- separating different sessions.

Planned persistence entities include:

```text
chat_sessions
chat_messages
message_citations
```

Redis must not be used as the primary persistent history store.

---

## 16. Cache

Redis Stack provides both cache layers.

### 16.1 Exact Cache

Exact cache stores results for equivalent request identities.

The cache identity may include:

```text
environment
dataset
corpus_version
normalized_query_hash
history_hash
model_alias
prompt_version
guardrail_version
generation_parameters
```

Only previously validated responses may be written to the normal answer
cache.

### 16.2 Semantic Cache

Semantic cache uses vector similarity to reuse responses for semantically
similar questions.

A semantic cache entry must not be reused across incompatible:

- corpus versions;
- prompt versions;
- model aliases;
- languages;
- guardrail versions;
- history contexts.

Redis failure must not cause DocPilot to fabricate an answer.

---

## 17. Guardrails

DocPilot uses two guardrail layers.

### 17.1 Deterministic Python Validation

Used for rules that can be checked reliably in application code, including:

- empty queries;
- oversized input;
- invalid datasets;
- malformed session identifiers;
- invalid citations;
- missing citation metadata;
- empty output;
- invalid response shape.

### 17.2 NeMo Guardrails

Used for policy-oriented checks including:

- prompt injection;
- jailbreak attempts;
- system prompt extraction;
- out-of-scope requests;
- prohibited request patterns.

Citation validity must not be delegated entirely to NeMo Guardrails.

---

## 18. Observability

Langfuse is the observability platform.

The target request trace includes spans such as:

```text
api.request
input.validation
input.guardrail
history.load
cache.standard.lookup
cache.semantic.lookup
retrieval.query_prepare
retrieval.vector_search
retrieval.context_build
generation.prompt_build
generation.llm_call
output.guardrail
citation.validation
history.save
cache.write
```

Potential trace metadata includes:

```text
request_id
session_id
dataset
corpus_version
model_alias
prompt_version
guardrail_version
cache_status
retrieval_top_k
retrieval_scores
input_tokens
output_tokens
latency
```

Secrets and provider API keys must never be included in traces.

---

## 19. Open WebUI

Open WebUI is the primary V1 user interface.

The connection must be:

```text
User
→ Open WebUI
→ DocPilot
→ RAG pipeline
```

It must not be:

```text
User
→ Open WebUI
→ LiteLLM
```

or:

```text
User
→ Open WebUI
→ LLM Provider
```

This ensures that requests cannot bypass:

- retrieval;
- citation validation;
- history;
- cache;
- guardrails;
- observability.

---

## 20. Document Ingestion

The logical ingestion pipeline is:

```text
source
→ load
→ checksum / deduplicate
→ normalize
→ chunk
→ embed
→ store
→ validate
→ publish corpus
```

The approved architecture also includes:

```text
Airflow
MinIO
ChromaDB
```

However, Airflow is not introduced at the beginning of implementation.

The local Python ingestion pipeline must work first.

### 20.1 Initial File Types

Initial ingestion supports:

```text
Markdown
TXT
```

PDF support is added later.

### 20.2 Load

The loader reads local or configured source documents.

Raw documents may later be persisted to MinIO in the production ingestion
pipeline.

### 20.3 Normalize

Normalization should:

- normalize UTF-8 text;
- preserve useful headings;
- preserve code blocks;
- preserve relevant tables;
- remove unnecessary repeated navigation or footer content where applicable.

### 20.4 Chunk

Preferred strategy:

```text
document structure
→ headings / sections
→ token split only when required
→ controlled overlap
```

Code blocks should not be split unnecessarily.

### 20.5 Embed

Chunks are embedded in batches through `EmbeddingProvider`.

### 20.6 Store

Vectors and metadata are written through a `VectorStore` abstraction.

The initial adapter is ChromaDB.

### 20.7 Validate and Publish

A corpus becomes active only after ingestion validation succeeds.

The previous corpus version should remain available for rollback.

---

## 21. Airflow and MinIO

Airflow is the production ingestion orchestrator.

It must orchestrate reusable Python ingestion modules rather than contain
the core ingestion implementation itself.

Target flow:

```text
discover sources
→ load
→ validate raw documents
→ normalize
→ chunk
→ embed
→ store
→ validate index
→ publish corpus
```

MinIO stores raw and processed ingestion artifacts.

Example logical object keys:

```text
raw/{dataset}/{product}/{document_id}/original.md
```

and:

```text
processed/{dataset}/{run_id}/documents.jsonl
processed/{dataset}/{run_id}/chunks.jsonl
processed/{dataset}/{run_id}/manifest.json
```

Large documents, chunks, or vectors must not be passed through Airflow XCom.

XCom should contain only small metadata and object keys.

---

## 22. Dependency Rules

The architecture follows dependency inversion.

Conceptually:

```text
API
 ↓
Services
 ↓
Domain / Interfaces
 ↑
Infrastructure Adapters
```

Example:

```text
RetrievalService
        ↓
    VectorStore
        ↑
ChromaVectorStore
```

Example:

```text
GenerationService
        ↓
     LLMGateway
        ↑
  LiteLLMGateway
```

### Forbidden dependency

This is not allowed:

```python
# services/retrieval/service.py
import chromadb
```

Retrieval business logic must use the `VectorStore` abstraction.

Likewise, the RAG Orchestrator must not directly access:

```text
Redis
ChromaDB
PostgreSQL
LiteLLM
MinIO
Langfuse
```

through infrastructure-specific clients.

---

## 23. API Boundaries

DocPilot eventually exposes a business API:

```text
POST   /api/v1/chat
POST   /api/v1/chat/stream
POST   /api/v1/retrieve
GET    /api/v1/sessions/{session_id}
DELETE /api/v1/sessions/{session_id}
```

It also exposes an OpenAI-compatible adapter for Open WebUI:

```text
GET  /v1/models
POST /v1/chat/completions
```

The OpenAI-compatible endpoints must delegate to the same DocPilot RAG
pipeline.

They must not bypass DocPilot and call LiteLLM directly.

Detailed schemas will be defined in:

```text
docs/api-contract.md
```

---

## 24. Deployment Architecture

DocPilot V1 uses:

```text
GitHub
GitHub Actions
Docker
Docker Compose
Container Registry
```

Target flow:

```text
Developer
→ Git commit
→ GitHub
→ GitHub Actions
→ tests
→ build Docker image
→ security scan
→ push image
→ server pulls image
→ Docker Compose restart
→ smoke test
```

Kubernetes is intentionally outside V1 scope.

---

## 25. Target Source Structure

The target project organization is:

```text
docpilot/
├── docs/
│   ├── requirements.md
│   ├── architecture.md
│   ├── api-contract.md
│   └── adr/
│
├── src/
│   ├── main.py
│   ├── api/
│   ├── config/
│   ├── domain/
│   ├── schemas/
│   ├── services/
│   ├── infrastructure/
│   └── ingestion/
│
├── ingest_data/
├── litellm/
├── guardrails/
├── openwebui/
├── evaluation/
├── infrastructure/
├── scripts/
├── tests/
├── Dockerfile
├── pyproject.toml
├── uv.lock
└── .env.example
```

This is a target architecture.

Directories and modules must only be introduced when the corresponding
development step requires them.

Placeholder implementation must not be created simply to make the tree look
complete.

---

## 26. Intentional Differences from the rag-ops Reference

The `rag-ops` repository is an implementation reference, not the DocPilot
architecture specification.

DocPilot intentionally differs in several areas.

### 26.1 Application Architecture

`rag-ops` describes a microservices-oriented architecture.

DocPilot V1 uses:

```text
modular monolith RAG Service
+
independent infrastructure services
```

### 26.2 Python Runtime

DocPilot uses:

```text
Python 3.12
```

This is a project-specific decision.

### 26.3 Default Embedding Model

DocPilot uses:

```text
BAAI/bge-m3
```

The embedding implementation in the reference repository is not copied
unchanged.

### 26.4 Chat History

DocPilot uses:

```text
PostgreSQL
```

as the persistent source of truth for chat history.

Langfuse is used for observability rather than as the primary chat-history
database.

### 26.5 Business Logic Boundaries

DocPilot explicitly requires business logic to communicate with
infrastructure through interfaces and adapters.

Reference code may be adapted or simplified to preserve this boundary.

---

## 27. V1 Technology Decisions

| Area | Technology |
|---|---|
| Runtime | Python 3.12 |
| API | FastAPI |
| Validation/settings | Pydantic v2 |
| ASGI server | Uvicorn |
| HTTP client | HTTPX |
| Retry | Tenacity |
| Streaming | SSE / sse-starlette |
| Dependency management | uv + pyproject.toml |
| RAG primitives | langchain-core |
| Text splitting | langchain-text-splitters |
| Embeddings | sentence-transformers |
| Default embedding model | BAAI/bge-m3 |
| Vector database | ChromaDB |
| Persistent chat history | PostgreSQL |
| Cache | Redis Stack |
| LLM gateway | LiteLLM Proxy |
| Guardrails | Python validators + NeMo Guardrails |
| Observability | Langfuse |
| Production ingestion orchestration | Apache Airflow |
| Object storage | MinIO |
| User interface | Open WebUI |
| Deployment | Docker Compose |
| CI/CD | GitHub Actions |

---

## 28. Explicitly Out of Scope for V1

DocPilot V1 does not use:

- Kubernetes;
- fine-tuning;
- multi-agent orchestration;
- LangGraph;
- high-availability deployment;
- complex enterprise authorization;
- runtime Internet search;
- reranking in the initial retrieval baseline.

These choices may only change through an explicit architecture revision.

---

## 29. Architecture Invariants

The following rules must remain true throughout DocPilot V1:

1. A `completed` answer is grounded in indexed evidence.
2. A `completed` answer contains validated citations.
3. Insufficient evidence produces `insufficient_context`.
4. Citation metadata comes from backend-controlled indexed metadata.
5. Business logic does not directly depend on ChromaDB, Redis, PostgreSQL,
   LiteLLM, MinIO, or Langfuse implementations.
6. Open WebUI communicates through DocPilot.
7. Airflow orchestrates reusable ingestion modules.
8. Corpus versions are explicit.
9. A corpus becomes active only after successful validation.
10. Development follows the approved implementation order.

---

## 30. Development Order

Implementation order:

```text
Foundation
→ Ingestion
→ Embedding
→ Retrieval
→ Retrieval Evaluation
→ Generation
→ Citation Validation
→ Chat History
→ Cache
→ Guardrails
→ Streaming and Open WebUI
→ Observability
→ Airflow and MinIO
→ Complete Evaluation
→ CI/CD
```

A later major stage must not begin before the current stage satisfies its
Definition of Done.