# ADR-004: Use Redis Stack for Exact and Semantic Cache

## Status

Accepted

## Context

DocPilot performs retrieval and LLM generation, both of which may introduce
latency and cost.

The approved architecture therefore includes two cache layers:

- exact cache;
- semantic cache.

The reference `rag-ops` project also demonstrates both standard Redis caching
and Redis-based semantic caching.

DocPilot requires stronger cache isolation because answers depend on the
indexed corpus, conversation context, model configuration, prompts, and
guardrail policies.

## Decision

DocPilot V1 will use:

> **Redis Stack for both exact cache and semantic cache.**

Redis is a cache infrastructure component.

It is not the persistent source of truth for chat history.

Application logic must access cache behaviour through application-level
interfaces or services rather than directly coupling the RAG Orchestrator to
the Redis client.

Conceptually:

```text
RAG Orchestrator
      ↓
 Cache Service
      ↓
CacheRepository
      ↑
 Redis Adapter
      ↓
 Redis Stack
```

## Exact Cache

The exact cache performs lookup using a deterministic request identity.

The cache key must include information that may affect answer correctness,
including where applicable:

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

Conceptually:

```text
docpilot:{environment}:{dataset}:{corpus_version}:...
```

A cache entry from another corpus version must never be reused as if it
belonged to the active corpus.

## Semantic Cache

Semantic cache uses vector similarity between the current query and previously
cached queries.

A semantic cache hit is valid only when the similarity threshold is satisfied
and compatibility metadata matches.

Compatibility includes where applicable:

```text
corpus_version
prompt_version
model_alias
language
guardrail_version
conversation context
```

Semantic cache must not reuse a context-free answer for a question whose
meaning materially depends on conversation history unless the cache identity
accounts for that history.

## Cache Write Rules

Normal generated answers may be cached only after required output and citation
validation has succeeded.

The normal answer cache must not store results such as:

```text
guardrail-blocked requests
provider failures
responses with invalid citations
invalid output
```

`insufficient_context` may use separate short-lived cache behaviour if later
evaluation demonstrates that this is useful.

It must not automatically use the same caching policy as a validated completed
answer.

## Graceful Failure

Redis is an optimization layer.

Redis failure must not automatically make the complete DocPilot RAG API
unavailable.

Conceptually:

```text
cache unavailable
→ record cache failure
→ continue normal RAG processing
```

when the remaining required dependencies are healthy.

A cache infrastructure failure must not cause the system to fabricate or reuse
an unvalidated result.

## Responsibilities

Redis Stack is responsible for:

```text
exact cache
semantic cache
cache TTL
cache namespaces
semantic cache vector index
```

Redis Stack is not responsible for:

```text
persistent chat history
document vector storage
raw ingestion artifacts
observability traces
```

Those responsibilities belong respectively to PostgreSQL, ChromaDB, MinIO,
and Langfuse.

## Consequences

### Positive

- lower repeated-request latency;
- reduced unnecessary LLM calls;
- exact and semantic cache use one infrastructure technology;
- Redis vector indexing supports semantic cache;
- cache can fail gracefully without becoming the source of truth.

### Negative

- cache invalidation requires careful versioning;
- semantic similarity thresholds require evaluation;
- history-sensitive queries make semantic reuse more complex;
- Redis adds another runtime infrastructure dependency.

## Alternatives Considered

### In-Memory Cache

Rejected as the primary V1 cache because entries would be process-local and
lost on restart.

### Separate Technology for Semantic Cache

Rejected for V1 because Redis Stack already supports both key-value and vector
index use cases.

### ChromaDB as Semantic Answer Cache

Rejected because ChromaDB is assigned to indexed document retrieval while
Redis Stack is assigned to response caching.

## Relationship to the Reference Project

The `rag-ops` reference demonstrates:

- a standard Redis cache;
- semantic caching using Redis;
- graceful fallback when the normal cache is unavailable.

DocPilot preserves these useful patterns but introduces explicit corpus,
history, prompt, model, and guardrail compatibility rules.

## Constraints

1. Redis Stack provides exact and semantic cache.
2. Redis is not the persistent chat-history store.
3. Cache identity must include corpus version.
4. History-sensitive reuse must account for conversation context.
5. Only validated normal answers may enter the normal generated-answer cache.
6. Redis failure must degrade cache functionality rather than fabricate data.
7. Business orchestration must not depend directly on Redis client APIs.

## Decision Review

This ADR may be reconsidered if cache evaluation or operational requirements
show that Redis Stack no longer meets V1 caching requirements.