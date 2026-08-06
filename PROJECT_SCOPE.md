# DocPilot — Project Scope

## Problem
Developers spend time searching across technical documentation. DocPilot answers questions using only indexed documents and returns source citations.

## Initial domain
- FastAPI documentation
- Docker documentation

## Supported input formats
- Markdown
- TXT
- PDF (implemented in a later step)

## Languages
- Vietnamese
- English

## Final architecture blocks
- Open WebUI
- FastAPI API layer
- Standard cache and semantic cache
- NeMo Guardrails for input/output
- Generator and retrieval tool
- Chat history
- ChromaDB vector store
- Airflow + MinIO ingestion pipeline
- LiteLLM gateway
- Langfuse observability
- Docker Compose and GitHub Actions

## Out of scope for the first version
- Kubernetes
- Multi-agent orchestration
- Model fine-tuning
- High-availability deployment
