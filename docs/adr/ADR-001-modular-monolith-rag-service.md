# ADR-001: Use a Modular Monolith for the DocPilot RAG Service

## Status

Accepted

## Context

DocPilot V1 is a bilingual Vietnamese-English RAG assistant for indexed
FastAPI and Docker technical documentation.

The RAG application must coordinate several logical capabilities:

- API request handling;
- input and output guardrails;
- exact and semantic cache access;
- chat history;
- retrieval;
- generation;
- citation validation;
- observability.

The approved architecture diagram separates these responsibilities
conceptually, but V1 does not require each responsibility to become an
independently deployed application service.

Splitting Retrieval, Generation, Cache, Guardrails, Citation Validation,
and History into separate microservices would introduce additional
operational concerns such as:

- service-to-service networking;
- distributed failure handling;
- additional deployment units;
- distributed tracing complexity;
- API contracts between internal modules;
- independent service configuration;
- more complex local development.

DocPilot V1 instead needs clear internal boundaries, testability, and
replaceable infrastructure integrations without introducing unnecessary
distributed-system complexity.

The `rag-ops` project is used as an implementation reference where useful,
but its architecture is not copied directly into DocPilot.

## Decision

DocPilot V1 will use a:

> **Modular monolith for the DocPilot RAG Service, combined with independent
> infrastructure services.**

The main application is deployed as one primary FastAPI application:

```text
docpilot-api