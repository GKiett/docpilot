# DocPilot — Requirements

## 1. Project Overview

### 1.1 Project Name

**DocPilot – Hệ thống trợ lý hỏi đáp tài liệu kỹ thuật song ngữ sử dụng RAG và LLMOps**

English name:

**DocPilot: A Production-Oriented Bilingual RAG Assistant for Technical Documentation**

### 1.2 Problem Statement

Developers often need to search through large amounts of technical documentation to find reliable answers.

DocPilot provides a question-answering interface over indexed technical documentation and uses Retrieval-Augmented Generation (RAG) to produce answers grounded only in retrieved document content.

The system must not use unsupported model knowledge as evidence.

---

## 2. Goals

DocPilot V1 must:

1. Answer questions about indexed FastAPI and Docker documentation.
2. Support questions and answers in Vietnamese and English.
3. Retrieve relevant content from indexed technical documents.
4. Generate answers only from retrieved document context.
5. Attach valid citations to every successfully generated answer.
6. Return `insufficient_context` when indexed documentation does not provide enough evidence.
7. Support conversation history.
8. Support exact and semantic caching.
9. Apply input and output guardrails.
10. Support blocking and streaming responses.
11. Provide tracing and observability for the RAG pipeline.
12. Provide a reproducible document ingestion pipeline.
13. Support automated testing and CI/CD.

---

## 3. V1 Scope

### 3.1 Documentation Domains

The initial supported documentation domains are:

* FastAPI.
* Docker.

Requests outside the indexed and supported documentation scope must not be answered using general model knowledge.

### 3.2 Supported Languages

DocPilot must support:

* Vietnamese (`vi`).
* English (`en`).

The response should normally use the same language as the user's question.

A Vietnamese question may retrieve relevant English documentation and vice versa.

### 3.3 Supported Document Formats

Initial ingestion must support:

* Markdown (`.md`).
* Plain text (`.txt`).

PDF ingestion is deferred until after the Markdown/TXT ingestion pipeline is stable.

### 3.4 User Interfaces

V1 must provide:

* A FastAPI HTTP API.
* A streaming API using Server-Sent Events (SSE).
* An OpenAI-compatible API for integration with Open WebUI.
* Open WebUI as the primary end-user interface.

---

## 4. Out of Scope

The following are explicitly outside V1 scope:

* Kubernetes deployment.
* Model fine-tuning.
* Multi-agent systems.
* LangGraph workflow orchestration.
* High-availability deployment.
* Complex enterprise authorization.
* Direct Internet search while answering user questions.

External sources may be used by the ingestion pipeline when explicitly configured, but the runtime question-answering flow must answer only from documents that have already been indexed.

---

## 5. Functional Requirements

### FR-001 — Question Input

The system must accept a user question as non-empty text.

A chat request must be able to identify:

* The user query.
* The target dataset.
* The conversation session when applicable.

Invalid input must be rejected before retrieval or generation.

### FR-002 — Dataset Scope

V1 must support the technical documentation dataset containing FastAPI and Docker documentation.

The application must reject unknown or unsupported datasets.

### FR-003 — Bilingual Questions

The system must accept questions in Vietnamese and English.

Retrieval must not require the language of the question to be identical to the language of the indexed document.

### FR-004 — Indexed-Document-Only Answering

The system must answer factual questions only using evidence retrieved from the active indexed corpus.

The LLM's general knowledge must not be treated as a valid source.

### FR-005 — Retrieval

For an answerable request, the retrieval pipeline must:

1. Prepare the query.
2. Create a query embedding.
3. Search the active vector collection.
4. Apply applicable metadata filters.
5. Remove duplicate results when necessary.
6. Apply a relevance threshold.
7. Select the context passed to generation.

Each retrieved chunk must retain sufficient metadata for citation validation.

### FR-006 — Insufficient Context

The system must return `insufficient_context` when the indexed corpus does not provide enough reliable evidence to answer the question.

Examples include:

* No chunks are retrieved.
* All retrieved chunks are below the configured relevance threshold.
* Retrieved content is unrelated to the question.
* Retrieved evidence is insufficient to support a reliable answer.

When `status` is `insufficient_context`:

* The assistant must not invent an answer.
* The assistant must not use unsupported model knowledge to fill the gap.
* `citations` must be an empty list.
* The response must clearly indicate that sufficient information was not found in the indexed documentation.

### FR-007 — Generation

Generation must receive only the context selected by the RAG pipeline together with the necessary conversation context.

The generation prompt must instruct the model to:

* Use only provided document context for factual claims.
* Avoid inventing missing information.
* Use only source identifiers supplied by DocPilot.
* Abstain when the context is insufficient.
* Answer in the appropriate user language.

### FR-008 — Successful Answer Status

A successfully grounded response must use:

```text
status = "completed"
```

A `completed` response must:

* Contain a non-empty answer.
* Contain at least one valid citation.
* Pass output validation.
* Pass citation validation.

A response must not use `completed` when its claims cannot be supported by retrieved evidence.

### FR-009 — Citations

Every `completed` answer must contain at least one validated citation.

A citation is valid only when:

1. Its `chunk_id` belongs to a chunk retrieved for the current request.
2. The chunk exists in the indexed corpus.
3. Citation metadata is obtained by the backend from indexed document metadata.
4. The LLM does not create or modify citation URLs.
5. The citation can be traced back to its source document.

Citation validation must be deterministic application logic and must not rely solely on the LLM.

### FR-010 — Citation Data

The citation representation must support the following information:

```text
chunk_id
document_id
title
source_url
section
page
retrieval_score
```

Fields that do not apply to a source, such as `page` for Markdown/TXT documents, may be `null`.

The backend must map internal source identifiers produced during generation to citation metadata.

### FR-011 — Conversation History

DocPilot must support multi-turn conversations.

Conversation history must:

* Be associated with a session.
* Persist user and assistant messages.
* Keep structured citation information for assistant messages.
* Avoid mixing messages from different sessions.
* Use a bounded amount of history when preparing an LLM request.

PostgreSQL is the source of truth for persistent chat history.

### FR-012 — Exact Cache

The system must support exact-match caching.

Cache entries must be isolated by information that can affect the generated result, including corpus and prompt/policy versions where applicable.

A valid exact-cache hit must avoid unnecessary LLM generation.

### FR-013 — Semantic Cache

The system must support semantic caching using Redis Stack.

Semantic cache entries must not be reused across incompatible:

* Corpus versions.
* Prompt versions.
* Guardrail versions.
* Model configurations.
* Conversation contexts where history materially affects the answer.

### FR-014 — Guardrails

The system must apply input and output guardrails.

Input guardrails must be able to handle cases including:

* Invalid input.
* Prompt injection attempts.
* System-prompt extraction attempts.
* Out-of-scope requests.

Output guardrails must be able to handle cases including:

* Invalid citations.
* Unsupported claims.
* Prompt leakage.
* Empty or invalid output.

Deterministic validation must be used for rules that can be reliably checked in application code.

### FR-015 — Streaming

DocPilot must provide streaming responses using Server-Sent Events.

The streaming flow must preserve the same grounding and citation requirements as the non-streaming flow.

A streaming response must not bypass citation or output validation requirements.

### FR-016 — Observability

The system must provide traceability for the RAG request lifecycle.

A request must be traceable across relevant stages such as:

* API request handling.
* Input validation.
* Guardrails.
* History loading.
* Cache lookup.
* Retrieval.
* Generation.
* Output validation.
* Citation validation.
* Persistence.

Secrets and API keys must never be included in traces.

### FR-017 — Document Ingestion

The document ingestion pipeline must support the logical flow:

```text
load
→ normalize
→ chunk
→ embed
→ store
→ validate
→ publish
```

The initial local ingestion implementation must work independently of Airflow.

Airflow integration is added only after the local ingestion pipeline is stable.

### FR-018 — Deterministic Document Identity

Documents and chunks must have deterministic identifiers so that re-running ingestion does not silently create duplicate content.

### FR-019 — Corpus Versioning

Indexed corpora must be versioned.

Publishing a new corpus version must not silently overwrite an existing version.

Runtime retrieval must operate against an explicitly active corpus version.

### FR-020 — Infrastructure Isolation

Business logic must not depend directly on infrastructure-specific clients such as:

* ChromaDB.
* Redis.
* LiteLLM.
* PostgreSQL.
* MinIO.
* Langfuse.

Infrastructure integrations must be accessed through interfaces or adapters.

---

## 6. Response States

DocPilot must distinguish at least the following response states.

### `completed`

The request was successfully answered using sufficient indexed evidence.

Requirements:

* Non-empty answer.
* At least one validated citation.

### `insufficient_context`

The indexed documentation does not provide sufficient reliable evidence.

Requirements:

* No fabricated answer.
* Empty citation list.

### `blocked`

The request was rejected by an input or policy guardrail.

The response should include a machine-readable reason code.

### Error Response

Operational or application failures must use a structured error representation rather than being presented as a grounded answer.

Errors must not be disguised as `completed`.

---

## 7. High-Level Chat Input Contract

The business chat API must support at least:

```json
{
  "query": "FastAPI Depends hoạt động như thế nào?",
  "session_id": "session-123",
  "dataset": "technical-docs"
}
```

Rules:

* `query` is required.
* `query` must not be empty after normalization.
* `session_id` may be omitted when starting a new conversation.
* `dataset` must reference a supported dataset.

The detailed API schema will be defined in `docs/api-contract.md`.

---

## 8. High-Level Chat Output Contract

A successful grounded response must support at least:

```json
{
  "status": "completed",
  "answer": "Example grounded answer.",
  "session_id": "session-123",
  "citations": [
    {
      "chunk_id": "chunk-001",
      "document_id": "doc-001",
      "title": "FastAPI Dependencies",
      "source_url": "https://example.invalid/source",
      "section": "Classes as dependencies",
      "page": null,
      "retrieval_score": 0.88
    }
  ],
  "request_id": "req-123"
}
```

An insufficient-context response must support:

```json
{
  "status": "insufficient_context",
  "answer": "Tôi chưa tìm thấy thông tin đủ tin cậy trong tài liệu đã được lập chỉ mục.",
  "session_id": "session-123",
  "citations": [],
  "request_id": "req-123"
}
```

The exact API schemas will be defined in `docs/api-contract.md`.

---

## 9. Technology Constraints

The following technology choices are fixed for DocPilot V1:

| Area                               | Technology                                        |
| ---------------------------------- | ------------------------------------------------- |
| Runtime                            | Python 3.12                                       |
| API                                | FastAPI                                           |
| Validation/settings                | Pydantic v2                                       |
| ASGI server                        | Uvicorn                                           |
| HTTP client                        | HTTPX                                             |
| Retry                              | Tenacity                                          |
| Streaming                          | SSE / sse-starlette                               |
| Dependency management              | uv + pyproject.toml                               |
| RAG primitives                     | langchain-core                                    |
| Text splitting                     | langchain-text-splitters                          |
| Embeddings                         | sentence-transformers                             |
| Default embedding model            | BAAI/bge-m3                                       |
| Vector database                    | ChromaDB                                          |
| Persistent chat storage            | PostgreSQL                                        |
| Cache                              | Redis Stack                                       |
| LLM gateway                        | LiteLLM Proxy                                     |
| Guardrails                         | Deterministic Python validators + NeMo Guardrails |
| Observability                      | Langfuse                                          |
| Production ingestion orchestration | Apache Airflow                                    |
| Ingestion object storage           | MinIO                                             |
| User interface                     | Open WebUI                                        |
| Local deployment                   | Docker Compose                                    |
| CI/CD                              | GitHub Actions                                    |

DocPilot V1 must not introduce Kubernetes, LangGraph, fine-tuning, or multi-agent orchestration unless the architecture is explicitly revised.

---

## 10. Architecture Constraints

DocPilot uses a modular-monolith architecture for the RAG application.

The main application contains logical modules for:

* API.
* RAG orchestration.
* Retrieval.
* Generation.
* Citation validation.
* Cache.
* History.
* Guardrails.
* Observability.

External infrastructure services remain separate processes or containers.

The system must preserve dependency boundaries so business services can be tested using fake or in-memory implementations.

---

## 11. Quality Requirements

### QR-001 — Testability

Core business logic must be testable without requiring real external infrastructure whenever practical.

### QR-002 — Type Safety

New application code must use Python type hints.

### QR-003 — Code Quality

The project must use automated linting and testing.

The target toolchain includes:

```text
Ruff
MyPy
Pytest
```

### QR-004 — Security

Secrets and provider API keys must not be committed to the repository.

Secrets must not be included in:

* Application logs.
* Traces.
* API responses.
* Generated citations.

### QR-005 — Reproducibility

Dependencies and runtime configuration must be reproducible for development and deployment.

### QR-006 — Graceful Dependency Failure

Infrastructure failures must be translated into controlled application errors.

A dependency failure must not cause DocPilot to fabricate an answer.

### QR-007 — Citation Integrity

Citation validity for accepted `completed` responses must be deterministic.

A citation URL or source location must never be trusted solely because it was generated by an LLM.

---

## 12. V1 Acceptance Criteria

DocPilot V1 is considered functionally complete only when all of the following are demonstrated:

1. Markdown and TXT documentation can be ingested.
2. Indexed FastAPI and Docker documents can be retrieved.
3. Vietnamese and English questions are supported.
4. Retrieval quality is evaluated using a defined evaluation dataset.
5. An answerable question produces a grounded answer.
6. Every `completed` answer contains valid citations.
7. An unanswerable question returns `insufficient_context`.
8. Conversation history works across multiple turns.
9. Exact cache works.
10. Semantic cache works.
11. Input/output guardrails are enforced.
12. Blocking and streaming chat APIs work.
13. Open WebUI can communicate with DocPilot.
14. RAG requests can be traced through Langfuse.
15. Production ingestion can be orchestrated through Airflow and MinIO.
16. Automated evaluation is available.
17. CI/CD validates and builds the application.
18. The complete application can run through Docker Compose.

---

## 13. Development Order

Implementation must follow this order:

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

A later stage must not be implemented before the Definition of Done for the current stage is satisfied.

---

## 14. Known Baseline Inconsistencies

The initial starter repository contains two known inconsistencies with the finalized project requirements:

1. The starter README identifies the current milestone as Step 1 even though the finalized development plan begins with Step 0 for requirements and architecture decisions.
2. The starter repository permits Python 3.10+, while the finalized runtime requirement is Python 3.12.

These inconsistencies must be corrected during the appropriate Foundation/configuration work after Step 0 documentation is completed.
