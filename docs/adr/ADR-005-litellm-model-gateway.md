# ADR-005: Use LiteLLM Proxy as the LLM Gateway

## Status

Accepted

## Context

DocPilot may use different LLM providers depending on deployment
configuration, availability, latency, and quality requirements.

Generation business logic must not become coupled to a specific provider SDK
such as OpenAI, Groq, Gemini, or another provider.

The approved architecture therefore places an LLM gateway between DocPilot
Generation and model providers.

The `rag-ops` reference project also demonstrates LiteLLM routing, retry,
timeouts, rate-related configuration, and provider abstraction.

## Decision

DocPilot V1 will use:

> **LiteLLM Proxy as the LLM gateway.**

The Generation Service communicates through the application-level:

```text
LLMGateway
```

interface.

Conceptually:

```text
GenerationService
       ↓
   LLMGateway
       ↑
LiteLLMGateway
       ↓
 LiteLLM Proxy
       ↓
Configured Provider
```

Generation business logic must not call provider SDKs directly.

## Model Aliases

DocPilot uses deployment-level model aliases.

Initial logical aliases are:

```text
docpilot-chat-fast
docpilot-chat-quality
docpilot-chat-fallback
```

Provider-specific model names belong to LiteLLM deployment configuration.

The application must not require business logic to know whether an alias
currently resolves to Groq, Gemini, OpenAI, or another configured provider.

## LiteLLM Responsibilities

LiteLLM may provide:

- model routing;
- timeout handling;
- retry;
- provider fallback;
- rate limiting;
- provider normalization;
- usage and token information;
- OpenAI-compatible provider communication.

The exact routing policy remains deployment configuration.

## Application Responsibilities

LiteLLM does not own DocPilot RAG behaviour.

DocPilot remains responsible for:

```text
retrieval
history
cache
guardrails
prompt construction
grounding policy
insufficient_context
citation validation
response persistence
```

A provider response is not considered a valid DocPilot answer merely because
LiteLLM successfully returned it.

## Secrets

Provider API keys must be supplied through deployment configuration or
environment variables.

Provider credentials must not be:

```text
hard-coded in source code
returned by the public API
stored in citations
included in ordinary logs or traces
```

The application may use a gateway credential for communication with LiteLLM,
but raw provider credentials remain outside Generation business logic.

## Failure Handling

Gateway-specific failures must be translated into application/domain errors.

Examples include:

```text
gateway unavailable
provider timeout
provider unavailable
rate limit exhaustion
```

Retry and fallback may occur through the gateway according to deployment
configuration.

If all configured generation paths fail, DocPilot must return a controlled
error.

It must not fabricate a completed answer.

## Open WebUI Boundary

Open WebUI must connect to DocPilot's OpenAI-compatible API.

It must not connect directly to LiteLLM.

Required flow:

```text
Open WebUI
→ DocPilot
→ RAG pipeline
→ LLMGateway
→ LiteLLM
→ provider
```

This prevents clients from bypassing retrieval, guardrails, history, cache,
and citation validation.

## Consequences

### Positive

- provider independence;
- centralized routing and fallback;
- centralized provider credentials;
- Generation Service remains easy to test;
- deployment can change model mappings without rewriting business logic.

### Negative

- an additional network dependency;
- gateway configuration must be maintained;
- failures can occur at both gateway and provider levels;
- model aliases and routing configuration must be versioned carefully.

## Alternatives Considered

### Direct Provider SDK Calls

Rejected because business logic would become tied to individual providers and
would duplicate retry/routing behaviour.

### Hard-Code One Provider

Rejected because the approved architecture explicitly includes an LLM gateway
and configurable providers.

### Open WebUI Directly to LiteLLM

Rejected because this would bypass the DocPilot RAG pipeline.

## Relationship to the Reference Project

The `rag-ops` reference demonstrates LiteLLM model configuration, routing and
retry policies.

DocPilot adopts the gateway pattern but uses DocPilot-specific aliases and
keeps RAG correctness logic outside the gateway.

## Constraints

1. LiteLLM Proxy is the model gateway.
2. Generation business logic accesses it through `LLMGateway`.
3. Provider models are deployment configuration.
4. Provider credentials are not hard-coded.
5. Open WebUI must not bypass DocPilot.
6. LiteLLM success does not bypass grounding or citation validation.
7. Gateway/provider failure must become a controlled application error.

## Decision Review

Changing the model gateway requires a new architecture decision.

The `LLMGateway` abstraction should limit the application impact of such a
change.