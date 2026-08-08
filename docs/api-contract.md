# DocPilot — API Contract

## 1. Purpose

This document defines the public HTTP API contract for DocPilot V1.

It defines:

- system endpoints;
- DocPilot business endpoints;
- request and response representations;
- citation representation;
- application result states;
- retrieval debug responses;
- chat-session endpoints;
- streaming event types;
- OpenAI-compatible API boundaries;
- structured error responses.

This document defines contracts only.

Implementation is introduced incrementally according to the approved
development order.

---

## 2. API Groups

DocPilot exposes three logical API groups.

### 2.1 System API

```text
GET /health
GET /ready
```

These endpoints are not part of the versioned business API.

### 2.2 DocPilot Business API

```text
POST   /api/v1/chat
POST   /api/v1/chat/stream
POST   /api/v1/retrieve
GET    /api/v1/sessions/{session_id}
DELETE /api/v1/sessions/{session_id}
```

### 2.3 OpenAI-Compatible API

```text
GET  /v1/models
POST /v1/chat/completions
```

The OpenAI-compatible API is an adapter over the DocPilot RAG pipeline.

It must not bypass DocPilot and call LiteLLM or an LLM provider directly.

---

## 3. General Conventions

### 3.1 Content Type

Non-streaming JSON endpoints use:

```text
Content-Type: application/json
```

Streaming endpoints use:

```text
Content-Type: text/event-stream
```

### 3.2 UTF-8

All text payloads use UTF-8.

DocPilot supports Vietnamese and English text.

### 3.3 Request ID

Every application request must eventually have a request identifier.

The identifier is exposed using:

```text
X-Request-ID
```

and, where defined by the response schema:

```json
{
  "request_id": "req-123"
}
```

If the client supplies a valid request identifier, the application may
propagate it.

Otherwise, DocPilot generates one.

### 3.4 Dataset

The initial V1 dataset identifier is:

```text
technical-docs
```

The dataset contains the indexed FastAPI and Docker documentation supported
by DocPilot V1.

Unknown datasets must be rejected.

### 3.5 Language

The user does not need to explicitly specify a language for normal chat.

DocPilot detects or infers the language from the request and should normally
answer in the same language as the user's question.

A Vietnamese query may retrieve English documentation and vice versa.

---

## 4. Application Result States

A normal chat request has three application-level outcomes:

```text
completed
insufficient_context
blocked
```

Infrastructure or application failures are represented using the structured
error response instead of one of these successful HTTP result states.

---

## 5. `completed`

A response may use:

```text
status = "completed"
```

only when:

1. the answer is non-empty;
2. the answer is grounded in indexed evidence;
3. at least one valid citation exists;
4. citation validation succeeds;
5. output validation succeeds.

A `completed` response with an empty citation list is invalid.

---

## 6. `insufficient_context`

A request returns:

```text
status = "insufficient_context"
```

when indexed evidence is insufficient to reliably answer the question.

Examples include:

- no chunks were retrieved;
- retrieved chunks were below the relevance threshold;
- retrieved chunks were unrelated;
- retrieved evidence did not support the requested answer.

An insufficient-context response must satisfy:

```text
citations = []
```

DocPilot must not fill missing evidence using unsupported model knowledge.

This is a normal application result rather than an infrastructure error.

---

## 7. `blocked`

A request returns:

```text
status = "blocked"
```

when an input or policy guardrail rejects the request.

Examples may include:

- prompt injection;
- system-prompt extraction;
- out-of-scope requests;
- prohibited request patterns.

A blocked response must include a machine-readable:

```text
reason_code
```

and must not pretend that a normal grounded answer was generated.

---

## 8. Citation Schema

Citation metadata is controlled by the DocPilot backend.

The LLM must not be trusted to create source URLs or document metadata.

A citation has the following logical schema:

```json
{
  "chunk_id": "chunk-001",
  "document_id": "doc-001",
  "title": "FastAPI Dependencies",
  "source_url": "https://docs.example/source",
  "section": "Classes as dependencies",
  "page": null,
  "retrieval_score": 0.88
}
```

### Fields

#### `chunk_id`

Type:

```text
string
```

Required.

Identifies the exact indexed chunk supporting the answer.

#### `document_id`

Type:

```text
string
```

Required.

Identifies the indexed source document.

#### `title`

Type:

```text
string
```

Required.

Human-readable document or section title.

#### `source_url`

Type:

```text
string | null
```

May be `null` for documents that do not have a public URL.

The value must come from indexed metadata.

It must never be accepted merely because it appeared in LLM output.

#### `section`

Type:

```text
string | null
```

Section information associated with the chunk.

#### `page`

Type:

```text
integer | null
```

Page number when applicable.

For Markdown and TXT sources, this will normally be `null`.

#### `retrieval_score`

Type:

```text
number
```

The retrieval relevance score associated with the chunk for the current
request.

### Citation Validation Rule

A citation is valid only if its `chunk_id` belongs to the retrieval result
for the current request.

The backend maps temporary generation identifiers such as:

```text
SOURCE_1
SOURCE_2
```

to trusted indexed citation metadata.

---

# Business Chat API

## 9. POST `/api/v1/chat`

Returns a non-streaming DocPilot chat result.

### Request

```json
{
  "query": "FastAPI Depends hoạt động như thế nào?",
  "session_id": "session-123",
  "dataset": "technical-docs"
}
```

### Request Fields

#### `query`

Type:

```text
string
```

Required.

Rules:

- must not be empty after normalization;
- must satisfy the configured maximum input length.

#### `session_id`

Type:

```text
string | null
```

Optional.

If omitted, DocPilot creates a new conversation session.

If supplied, the session must be valid.

#### `dataset`

Type:

```text
string
```

Required by the API contract.

V1 supported value:

```text
technical-docs
```

### Completed Response

HTTP:

```text
200 OK
```

Example:

```json
{
  "status": "completed",
  "answer": "FastAPI uses Depends to declare a dependency that is resolved by the dependency injection system.",
  "session_id": "session-123",
  "citations": [
    {
      "chunk_id": "chunk-001",
      "document_id": "doc-001",
      "title": "FastAPI Dependencies",
      "source_url": "https://docs.example/source",
      "section": "Declare the dependency",
      "page": null,
      "retrieval_score": 0.89
    }
  ],
  "cache": {
    "hit": false,
    "type": null
  },
  "model": "docpilot-chat-fast",
  "request_id": "req-123"
}
```

### Completed Response Rules

```text
status = completed
answer != ""
len(citations) >= 1
```

`model` identifies the configured DocPilot model alias rather than requiring
the API client to know the underlying provider.

### Insufficient Context Response

HTTP:

```text
200 OK
```

Example:

```json
{
  "status": "insufficient_context",
  "answer": "Tôi chưa tìm thấy thông tin đủ tin cậy trong tài liệu đã được lập chỉ mục.",
  "session_id": "session-123",
  "citations": [],
  "cache": {
    "hit": false,
    "type": null
  },
  "model": null,
  "request_id": "req-123"
}
```

Rules:

```text
status = insufficient_context
citations = []
```

The response must not contain a fabricated factual answer.

### Blocked Response

HTTP:

```text
200 OK
```

Example:

```json
{
  "status": "blocked",
  "answer": "DocPilot hiện chỉ hỗ trợ các yêu cầu nằm trong phạm vi tài liệu được cấu hình.",
  "session_id": "session-123",
  "citations": [],
  "reason_code": "OUT_OF_SCOPE",
  "cache": {
    "hit": false,
    "type": null
  },
  "model": null,
  "request_id": "req-123"
}
```

A blocked request must not be cached as a normal generated answer.

---

## 10. Cache Metadata

Normal chat responses expose minimal cache metadata.

Schema:

```json
{
  "hit": false,
  "type": null
}
```

Possible `type` values are:

```text
exact
semantic
null
```

Examples:

```json
{
  "hit": true,
  "type": "exact"
}
```

```json
{
  "hit": true,
  "type": "semantic"
}
```

```json
{
  "hit": false,
  "type": null
}
```

The API does not expose Redis-specific implementation details.

---

# Retrieval Debug API

## 11. POST `/api/v1/retrieve`

This endpoint exposes retrieval results for development, debugging, and
retrieval evaluation.

It does not generate an LLM answer.

### Request

```json
{
  "query": "FastAPI dependency injection",
  "dataset": "technical-docs",
  "top_k": 5,
  "filters": {
    "product": "fastapi"
  }
}
```

### Request Fields

#### `query`

Required non-empty string.

#### `dataset`

Required dataset identifier.

#### `top_k`

Type:

```text
integer
```

Must be greater than zero.

The implementation will define an upper limit to prevent abusive requests.

#### `filters`

Optional retrieval filters.

Initial supported filter fields may include:

```text
product
language
product_version
```

Example:

```json
{
  "product": "fastapi",
  "language": "en"
}
```

### Response

HTTP:

```text
200 OK
```

Example:

```json
{
  "query": "FastAPI dependency injection",
  "dataset": "technical-docs",
  "corpus_version": "v1",
  "results": [
    {
      "chunk_id": "chunk-001",
      "document_id": "doc-001",
      "content": "Retrieved chunk content...",
      "score": 0.89,
      "metadata": {
        "title": "FastAPI Dependencies",
        "source_url": "https://docs.example/source",
        "section": "Declare the dependency",
        "page": null,
        "language": "en",
        "product": "fastapi",
        "product_version": "indexed-version"
      }
    }
  ],
  "request_id": "req-123"
}
```

An empty but valid retrieval result returns:

```json
{
  "query": "unknown subject",
  "dataset": "technical-docs",
  "corpus_version": "v1",
  "results": [],
  "request_id": "req-123"
}
```

An empty retrieval result is not an infrastructure error.

---

# Streaming Chat API

## 12. POST `/api/v1/chat/stream`

This endpoint performs the DocPilot chat flow using Server-Sent Events
(SSE).

The request representation follows the business chat request:

```json
{
  "query": "What is FastAPI dependency injection?",
  "session_id": "session-123",
  "dataset": "technical-docs"
}
```

Response content type:

```text
text/event-stream
```

### Event Types

DocPilot V1 defines:

```text
start
retrieval
token
citation
complete
error
```

### `start`

Signals that processing has started.

Example:

```text
event: start
data: {"request_id":"req-123","session_id":"session-123"}
```

### `retrieval`

May communicate retrieval progress or summary information.

Example:

```text
event: retrieval
data: {"result_count":3}
```

This event must not expose internal embeddings or sensitive implementation
data.

### `token`

Carries generated text chunks.

Example:

```text
event: token
data: {"text":"FastAPI"}
```

### `citation`

Carries a backend-validated citation.

Example:

```text
event: citation
data: {"chunk_id":"chunk-001","document_id":"doc-001","title":"FastAPI Dependencies","source_url":"https://docs.example/source","section":"Declare the dependency","page":null,"retrieval_score":0.89}
```

Citation events must use trusted backend citation metadata.

### `complete`

Signals successful termination of the stream.

Example:

```text
event: complete
data: {"status":"completed","request_id":"req-123"}
```

For insufficient evidence:

```text
event: complete
data: {"status":"insufficient_context","request_id":"req-123"}
```

For a blocked request:

```text
event: complete
data: {"status":"blocked","reason_code":"OUT_OF_SCOPE","request_id":"req-123"}
```

### `error`

Represents an operational or application failure during streaming.

Example:

```text
event: error
data: {"code":"LLM_GATEWAY_UNAVAILABLE","message":"LLM gateway is unavailable","request_id":"req-123"}
```

After a terminal `complete` or `error` event, the stream ends.

Client disconnection must eventually cancel unnecessary server-side
streaming work.

---

# Session API

## 13. GET `/api/v1/sessions/{session_id}`

Returns a stored conversation session.

### Response

HTTP:

```text
200 OK
```

Example:

```json
{
  "session_id": "session-123",
  "messages": [
    {
      "role": "user",
      "content": "FastAPI Depends là gì?",
      "citations": []
    },
    {
      "role": "assistant",
      "content": "Depends is used to declare dependencies...",
      "citations": [
        {
          "chunk_id": "chunk-001",
          "document_id": "doc-001",
          "title": "FastAPI Dependencies",
          "source_url": "https://docs.example/source",
          "section": "Declare the dependency",
          "page": null,
          "retrieval_score": 0.89
        }
      ]
    }
  ],
  "request_id": "req-123"
}
```

Assistant citations are stored structurally rather than reconstructed from
plain text.

A nonexistent session returns the standard error representation.

---

## 14. DELETE `/api/v1/sessions/{session_id}`

Deletes or logically deletes the specified session according to the
persistence implementation.

Successful response:

```text
204 No Content
```

After successful deletion, the session must no longer be returned as an
active conversation.

---

# System API

## 15. GET `/health`

Purpose:

Determine whether the DocPilot process is alive.

Current baseline response shape:

```json
{
  "service": "docpilot-api",
  "status": "healthy",
  "environment": "development"
}
```

Expected HTTP status:

```text
200 OK
```

The health endpoint must remain lightweight.

---

## 16. GET `/ready`

Purpose:

Determine whether DocPilot is ready to serve requests.

Ready example:

```json
{
  "service": "docpilot-api",
  "status": "ready",
  "environment": "development"
}
```

HTTP:

```text
200 OK
```

Not-ready example:

```json
{
  "service": "docpilot-api",
  "status": "not_ready",
  "environment": "development"
}
```

HTTP:

```text
503 Service Unavailable
```

The exact dependency checks are introduced during the Foundation and
infrastructure implementation steps.

---

# Error Contract

## 17. Standard Error Response

Operational and validation failures must use a consistent error envelope.

Schema:

```json
{
  "error": {
    "code": "VECTOR_STORE_UNAVAILABLE",
    "message": "Vector store is unavailable",
    "request_id": "req-123",
    "details": null
  }
}
```

### Fields

#### `code`

Machine-readable stable error code.

#### `message`

Human-readable safe description.

#### `request_id`

Identifier used to correlate logs and traces.

#### `details`

Optional structured details.

Sensitive internal information, stack traces, secrets, and provider
credentials must not be exposed through this field.

---

## 18. HTTP Status Guidance

The following status mapping is the V1 contract baseline.

| HTTP Status | Usage |
|---|---|
| `200` | Normal application result, including `completed`, `insufficient_context`, or `blocked` |
| `204` | Successful session deletion |
| `404` | Requested session or resource does not exist |
| `422` | Request validation failed |
| `503` | Required infrastructure dependency is unavailable |
| `500` | Unexpected server failure |

Application outcomes such as `insufficient_context` are not represented as
HTTP 5xx errors.

Guardrail rejection is an application outcome rather than an infrastructure
failure.

---

# OpenAI-Compatible API

## 19. Purpose

Open WebUI communicates with DocPilot through an OpenAI-compatible API.

The adapter must preserve the DocPilot execution path:

```text
Open WebUI
→ DocPilot OpenAI-compatible endpoint
→ DocPilot RAG pipeline
→ LiteLLM
→ configured provider
```

It must never create the bypass:

```text
Open WebUI
→ LiteLLM
```

---

## 20. GET `/v1/models`

Returns the DocPilot model entries available to OpenAI-compatible clients.

The concrete public model identifier will be finalized when the Open WebUI
adapter is implemented.

The endpoint must represent DocPilot as the model-facing application rather
than exposing a requirement for clients to select raw provider models.

---

## 21. POST `/v1/chat/completions`

Supports the OpenAI-compatible chat-completions subset required by Open WebUI.

At minimum, the adapter must support:

```text
model
messages
stream
```

The adapter translates the OpenAI-compatible request into the normal
DocPilot chat request and invokes the same RAG pipeline.

It must preserve:

- retrieval;
- conversation handling;
- guardrails;
- grounding;
- citation validation;
- tracing.

The exact compatibility subset and citation presentation are finalized
during the Streaming and Open WebUI implementation step.

The OpenAI-compatible endpoint is not an alternative RAG implementation.

---

# Contract Invariants

## 22. Mandatory API Invariants

The following rules are mandatory.

### INV-001

```text
completed
```

requires at least one validated citation.

### INV-002

```text
insufficient_context
```

requires:

```text
citations = []
```

and must not contain fabricated evidence.

### INV-003

Citation metadata comes from backend-controlled indexed metadata.

### INV-004

An LLM-generated URL is not automatically a valid citation.

### INV-005

Retrieval empty results are normal responses rather than vector-store
failures.

### INV-006

Infrastructure failures use the structured error envelope.

### INV-007

OpenAI-compatible endpoints invoke the same DocPilot RAG pipeline.

### INV-008

Streaming must not bypass grounding or citation requirements.

### INV-009

Session data must not leak across session identifiers.

### INV-010

The business API must not expose infrastructure-specific objects such as
Redis keys, ChromaDB client objects, provider API keys, or Langfuse secrets.

---

# Source and Implementation Notes

## 23. Relationship to `docpilot-starter`

The initial starter already provides:

```text
GET /health
GET /ready
```

The current starter does not yet implement the business API defined in this
document.

Business endpoints are introduced only at their approved implementation
steps.

---

## 24. Relationship to `rag-ops`

The `rag-ops` project is used as a reference for patterns such as:

- separate blocking and streaming HTTP paths;
- request/session handling;
- SSE responses;
- RAG service delegation.

DocPilot intentionally does not copy its request schema directly.

DocPilot uses its own contract based on:

```text
query
session_id
dataset
```

rather than binding the business API to the reference project's
implementation-specific fields.

DocPilot also defines stronger explicit citation and insufficient-context
contracts.

---

## 25. Deferred Implementation Details

This contract intentionally does not yet fix values that require empirical
implementation decisions, such as:

- maximum query length;
- maximum retrieval `top_k`;
- retrieval relevance threshold;
- semantic-cache similarity threshold;
- exact OpenAI-compatible model identifier;
- token limits.

These values must be configured and tested during their corresponding
implementation steps rather than invented during Step 0.

Changing these values later does not change the core API semantics defined
in this document.