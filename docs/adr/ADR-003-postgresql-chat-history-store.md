# ADR-003: Use PostgreSQL as the Persistent Chat History Store

## Status

Accepted

## Context

DocPilot V1 supports multi-turn conversations.

A conversation must preserve enough state for later questions to use relevant
previous user and assistant messages without mixing data between sessions.

The system therefore needs persistent storage for:

- chat sessions;
- user messages;
- assistant messages;
- structured citations associated with assistant messages.

The approved DocPilot architecture assigns PostgreSQL to persistent chat
history and application metadata.

Redis Stack is assigned to exact and semantic caching.

Langfuse is assigned to observability and tracing.

ChromaDB is assigned to indexed document vectors.

The `rag-ops` reference project demonstrates conversation-history handling,
but its current implementation reconstructs history from Langfuse traces.

DocPilot intentionally does not use Langfuse traces as the persistent source
of truth for conversation history.

---

## Decision

DocPilot V1 will use:

> **PostgreSQL as the persistent source of truth for chat sessions,
> messages, and structured message citations.**

Persistence access must occur through an application repository abstraction.

Conceptually:

```text
RAGOrchestrator
       ↓
 HistoryService
       ↓
ChatHistoryRepository
       ↑
PostgresChatHistoryRepository
       ↓
   PostgreSQL
```

The RAG Orchestrator and History Service must not depend directly on
PostgreSQL drivers or SQLAlchemy-specific persistence operations.

---

## Persistence Technology

The persistence layer will use:

```text
PostgreSQL
SQLAlchemy 2
Alembic
```

SQLAlchemy provides the application persistence mapping and database access
layer.

Alembic manages schema migrations.

The exact PostgreSQL async driver is an implementation-level decision and
will be finalized when the database adapter is implemented and tested.

Selecting the driver must not change the `ChatHistoryRepository` application
contract.

---

## Core Tables

The initial chat-history persistence model contains at least:

```text
chat_sessions
chat_messages
message_citations
```

Additional tables such as ingestion and corpus metadata may also use
PostgreSQL, but they are outside the chat-history responsibility of this ADR.

---

## `chat_sessions`

Represents a logical conversation.

Conceptual fields may include:

```text
id
created_at
updated_at
deleted_at
```

Additional metadata may be introduced only when required by an implementation
step.

The session identifier used by API requests must resolve to exactly one
conversation.

Messages from different sessions must never be mixed.

---

## `chat_messages`

Stores individual conversation messages.

User and assistant messages must be stored as separate records.

Conceptual fields include:

```text
id
session_id
role
content
created_at
```

Valid application roles initially include:

```text
user
assistant
```

System prompts must not be stored as normal user-visible chat-history
messages.

Messages must preserve ordering within a session.

---

## `message_citations`

Stores structured citations associated with assistant messages.

Citation persistence must not rely only on citation text embedded inside the
assistant answer.

Conceptually, citation data may include:

```text
message_id
chunk_id
document_id
title
source_url
section
page
retrieval_score
```

The exact relational structure will be finalized when persistence models and
migrations are implemented.

The important architectural requirement is that citations remain structured
and traceable.

---

## History Loading

The complete unbounded conversation must not automatically be sent to the
LLM.

The History Service loads only the conversation context needed for the
current request.

Conceptually:

```text
session_id
    ↓
HistoryService
    ↓
bounded recent messages
    ↓
RAG request
```

Initial behaviour must support loading a bounded number of recent messages.

When conversation length later exceeds the configured context budget,
history summarization may be introduced according to the approved
implementation plan.

The history-loading policy belongs to application logic rather than the
PostgreSQL repository.

---

## History Persistence Flow

A normal successful conversation flow is conceptually:

```text
request
→ resolve session
→ load relevant history
→ RAG processing
→ validate output
→ validate citations
→ persist messages and citations
```

The system should not persist an assistant response as a successful grounded
answer before required output and citation validation succeeds.

User and assistant persistence behaviour must be implemented transactionally
where consistency requires it.

---

## Session Creation

If a valid `session_id` is supplied, DocPilot uses the corresponding active
session.

If no session identifier is supplied for a new conversation, DocPilot may
create a new session and return its identifier to the client.

Session creation belongs to the application/history service.

The public API must not expose PostgreSQL-specific identifiers or ORM
objects.

---

## Session Retrieval

The business API eventually exposes:

```text
GET /api/v1/sessions/{session_id}
```

This operation obtains session information through the History Service.

Returned assistant citations must come from structured persisted citation
data rather than being reconstructed by parsing answer text.

---

## Session Deletion

The business API eventually exposes:

```text
DELETE /api/v1/sessions/{session_id}
```

The implementation may use:

```text
hard delete
```

or:

```text
soft delete
```

according to the persistence requirements finalized during the Chat History
implementation step.

Regardless of the mechanism, a deleted session must no longer behave as an
active conversation.

---

## Transaction Boundary

Operations that must remain consistent should use database transactions.

For example, storing:

```text
assistant message
+
message citations
```

must not result in a persisted assistant message whose required citations
were lost because of a partial database failure.

If a transaction fails, the repository must roll back the affected
operation.

This supports the Chat History Definition of Done requiring transaction
rollback when persistence fails.

---

## Repository Boundary

Application business logic depends on:

```text
ChatHistoryRepository
```

rather than directly on SQLAlchemy or PostgreSQL.

Conceptually:

```python
class ChatHistoryRepository(Protocol):
    ...
```

The exact methods are defined during the domain-interface implementation
step.

The PostgreSQL implementation belongs under the infrastructure persistence
layer.

Target placement is conceptually:

```text
src/infrastructure/persistence/
```

Application-level history behaviour belongs under:

```text
src/services/history/
```

---

## Failure Handling

PostgreSQL-specific exceptions must not leak directly through the business
API.

The infrastructure adapter must translate persistence failures into
application/domain-level errors.

Conceptually:

```text
PostgreSQL exception
        ↓
persistence adapter
        ↓
application/domain error
        ↓
API error mapping
```

For example, an unavailable persistent database may eventually map to a
stable application error code rather than exposing a raw database traceback.

Persistence failure must not be represented as:

```text
insufficient_context
```

because `insufficient_context` describes insufficient indexed evidence, not
a database outage.

---

## Redis Is Not the History Source of Truth

Redis Stack is reserved for:

```text
exact cache
semantic cache
```

Redis may contain temporary information related to request caching, but it
must not become the authoritative persistent conversation database.

A Redis cache flush or cache expiration must not define whether the
persistent conversation exists.

---

## Langfuse Is Not the History Source of Truth

Langfuse is reserved for:

```text
traces
spans
latency
token usage
retrieval information
generation information
guardrail decisions
```

Observability data may contain a representation of request activity, but it
must not be treated as the canonical database for reconstructing user
conversation history.

This is an intentional difference from the `rag-ops` reference
implementation.

DocPilot may trace a history load or save operation in Langfuse without
making Langfuse responsible for persistent history storage.

---

## ChromaDB Is Not the History Source of Truth

ChromaDB stores:

```text
document chunks
embeddings
retrieval metadata
```

Conversation messages must not be inserted into the primary document vector
collections as a replacement for persistent chat history.

---

## Separation of Responsibilities

The V1 storage responsibilities are:

```text
PostgreSQL
    → chat sessions
    → chat messages
    → message citations
    → persistent application metadata

Redis Stack
    → exact cache
    → semantic cache

ChromaDB
    → indexed document vectors
    → retrieval metadata

Langfuse
    → observability
    → traces and spans

MinIO
    → ingestion artifacts
```

This separation is part of the approved DocPilot architecture.

---

## Multi-Turn Conversation Requirements

The persistence design must support:

1. creation of a new session;
2. loading previous messages for the same session;
3. storing a new user message;
4. storing a validated assistant response;
5. storing structured citations;
6. preventing cross-session history leakage;
7. deleting or logically deleting a session;
8. transaction rollback on persistence failure.

The generation layer should receive only the bounded conversation context
selected by the History Service.

---

## Privacy and Logging Boundary

Persistent chat content must not automatically be duplicated into
application logs.

Database credentials must never be included in:

```text
logs
API responses
Langfuse traces
error details
```

The existence of PostgreSQL persistence does not imply that every complete
conversation should be copied into observability systems.

---

## Consequences

### Positive

Using PostgreSQL provides:

- durable conversation persistence;
- explicit relational session/message relationships;
- transactional consistency;
- structured citation persistence;
- predictable session querying;
- migration support through Alembic;
- separation from cache and observability systems;
- a clear repository boundary for testing.

### Negative

The decision introduces:

- an additional infrastructure service;
- database migrations;
- connection-pool management;
- persistence failure handling;
- schema evolution responsibilities;
- cleanup or retention requirements.

These costs are acceptable for DocPilot V1.

---

## Alternatives Considered

### Redis as the Primary History Store

Redis could provide fast access to conversation messages.

Rejected as the authoritative store because Redis Stack already has the
architecture responsibility for exact and semantic caches.

Chat-history persistence must not depend on cache lifetime or cache
eviction behaviour.

---

### Langfuse Traces as Chat History

The `rag-ops` reference project reconstructs session history from Langfuse
traces.

DocPilot does not adopt this approach.

Langfuse is treated as an observability platform, not as the canonical
transactional store for application conversation state.

Separating these responsibilities allows tracing retention and application
history retention to evolve independently.

---

### In-Memory History

The application process could keep:

```text
session_id → messages
```

in memory.

Rejected because conversation data would be lost when:

- the application restarts;
- the process crashes;
- another application instance handles the next request.

It is suitable only for temporary tests or fake implementations.

---

### ChromaDB as Conversation Storage

Conversation messages could theoretically be embedded and stored as
vectors.

Rejected because vector retrieval storage does not replace the relational
persistence requirements of sessions, ordered messages, structured
citations, and transactions.

---

## Relationship to the Approved Architecture

The approved architecture contains:

```text
RAG Orchestrator
        ↓
Chat History Service
        ↓
PostgreSQL
```

This ADR formalizes that relationship.

It does not introduce a new architecture component.

---

## Relationship to the `rag-ops` Reference

The reference repository provides useful examples for:

- session identifiers;
- bounded conversation history;
- feeding previous messages into generation;
- tracing RAG sessions.

DocPilot can reuse those behavioural ideas.

However, the reference implementation currently obtains session history from
Langfuse traces.

DocPilot replaces that persistence strategy with:

```text
HistoryService
       ↓
ChatHistoryRepository
       ↑
PostgreSQL adapter
```

This is an intentional project-specific difference.

---

## Constraints

This ADR establishes the following V1 constraints:

1. PostgreSQL is the persistent source of truth for chat history.
2. User and assistant messages are persisted separately.
3. Assistant citations are persisted structurally.
4. Redis is not the canonical conversation database.
5. Langfuse is not the canonical conversation database.
6. ChromaDB is not the canonical conversation database.
7. Business logic accesses history through `ChatHistoryRepository`.
8. Database-specific errors must be translated by the persistence adapter.
9. Conversation context passed to generation must be bounded.
10. Sessions must not leak messages across session identifiers.
11. Persistence operations requiring consistency must use transactions.
12. Schema changes must be managed through migrations.

---

## Decision Review

This decision may be reconsidered only if future product requirements
demonstrate that PostgreSQL no longer satisfies persistent conversation
storage requirements.

Changing the persistence technology requires a new architecture decision.

The `ChatHistoryRepository` abstraction should minimize the impact of such a
change.