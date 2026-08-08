# ADR-007: Use Deterministic Citation Validation

## Status

Accepted

## Context

DocPilot must answer only from indexed documents.

Every `completed` answer must contain valid citations.

An LLM can generate text that resembles:

```text
URLs
document names
citation identifiers
page numbers
```

but generated citation metadata cannot be trusted merely because it appears
plausible.

Citation correctness is therefore part of application correctness rather
than only a prompting problem.

## Decision

DocPilot V1 will use:

> **Deterministic application-level citation validation.**

The LLM is allowed to select only temporary source identifiers supplied by
DocPilot.

Example:

```text
SOURCE_1
SOURCE_2
```

The LLM does not own the final citation metadata.

## Generation Context

Retrieved chunks are presented conceptually as:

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

Generation may return:

```json
{
  "answer": "...",
  "citations": ["SOURCE_1", "SOURCE_2"]
}
```

## Backend Mapping

The backend maps:

```text
SOURCE_1
    ↓
retrieved chunk
    ↓
chunk_id
document_id
title
source_url
section
page
retrieval_score
```

Final citation data comes from retrieved/indexed backend metadata.

The LLM must not supply trusted final URLs.

## Validation Rules

A citation is valid only if:

1. the source identifier was supplied for the current request;
2. it maps to a chunk retrieved for the current request;
3. the chunk contains the required backend metadata;
4. the public citation is constructed from trusted indexed metadata.

The validator must reject or prevent acceptance of conditions including:

```text
unknown SOURCE_ID
SOURCE_ID not in current retrieval result
citation with invented URL
invalid citation format
completed answer without citation
citation metadata that cannot be resolved
```

## Completed Response Invariant

A response may use:

```text
status = completed
```

only when:

```text
answer is non-empty
AND
at least one valid citation exists
AND
citation validation succeeds
```

Therefore:

```json
{
  "status": "completed",
  "citations": []
}
```

is invalid.

## Insufficient Context

When evidence is insufficient:

```text
status = insufficient_context
citations = []
```

The system must not generate fake citations simply to satisfy the citation
requirement.

## Guardrail Relationship

Citation validation and output guardrails are related but distinct.

NeMo Guardrails may help enforce output policy.

However:

> Citation validity must not be delegated entirely to an LLM or NeMo
> Guardrails.

Rules that can be checked deterministically must be checked using application
code.

## Streaming

Streaming does not relax citation requirements.

Citation events exposed to the client must use backend-validated metadata.

The final stream state must not mark an answer `completed` when citation
validation failed.

## Persistence and Cache

Only validated citation representations may be:

```text
persisted with assistant messages
written into the normal answer cache
returned as trusted public citations
```

Invalid generated citation text must not become trusted persistence data.

## Evaluation Requirement

Citation validity for accepted responses has the target:

```text
100%
```

Deterministic tests must include cases such as:

- valid source ID;
- nonexistent source ID;
- source ID not retrieved;
- invented URL;
- missing citation;
- malformed citation output.

## Consequences

### Positive

- prevents hallucinated source URLs from becoming trusted;
- citations remain traceable to retrieved evidence;
- correctness can be unit tested;
- cache and persisted messages receive validated citation data.

### Negative

- generation output needs a structured citation convention;
- backend mapping logic must be maintained;
- invalid LLM outputs may require rejection or controlled abstention.

## Alternatives Considered

### Trust LLM-Generated URLs

Rejected because language models may hallucinate plausible-looking sources.

### Prompt-Only Citation Enforcement

Rejected because prompts cannot deterministically guarantee citation
integrity.

### NeMo Guardrails Only

Rejected because citation membership and metadata mapping can be checked more
reliably in application code.

## Relationship to the Reference Project

The reference project is useful for the broader RAG pipeline but does not
replace DocPilot's explicit deterministic citation-integrity requirement.

This is a DocPilot-specific correctness boundary.

## Constraints

1. Final citation metadata comes from backend-controlled indexed metadata.
2. LLM citation selection is limited to supplied source identifiers.
3. Unknown source identifiers are invalid.
4. A `completed` response must have at least one valid citation.
5. `insufficient_context` uses an empty citation list.
6. Citation validation must be deterministic.
7. Only validated citations may be persisted or cached.
8. Citation validity tests must target 100%.

## Decision Review

Relaxing deterministic citation validation requires a new architecture
decision because it changes a core DocPilot grounding invariant.