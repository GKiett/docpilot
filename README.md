# DocPilot

Production-oriented bilingual RAG assistant for technical documentation.

## Current milestone

Step 5 completed: local Markdown/TXT ingestion pipeline with normalization,
structure-aware chunking, deterministic IDs, processed artifacts, and CLI execution.

## Requirements

- Python 3.12
- uv
- Docker Desktop

## Local setup

Install and sync Python dependencies:

```powershell
uv sync --extra dev --locked
```

Create the local environment file:

```powershell
Copy-Item .env.example .env
```

Configure the required local values in `.env`.

## Core infrastructure

Start PostgreSQL, Redis Stack, and ChromaDB:

```powershell
docker compose --env-file .env `
  -f infrastructure/compose/compose.core.yml `
  --profile core `
  up -d --build
```

Check their status:

```powershell
docker compose --env-file .env `
  -f infrastructure/compose/compose.core.yml `
  --profile core `
  ps
```

## Run the API

```powershell
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

System endpoints:

- `/health` reports whether the API process is alive.
- `/ready` reports whether the API and required core dependencies are ready.

## Local ingestion

DocPilot currently supports local Markdown and TXT ingestion.

Example:

```powershell
python -m scripts.ingest `
  --source data/raw/fastapi `
  --output data/processed `
  --dataset technical-docs `
  --product fastapi `
  --product-version v1 `
  --language en
```

The pipeline performs:

```text
load
→ normalize
→ structure-aware chunk
→ write processed artifacts
```

Generated artifacts:

```text
data/processed/
├── documents.jsonl
├── chunks.jsonl
└── manifest.json
```

Files under `data/raw/` and generated files under `data/processed/` are ignored by Git,
except for their `.gitkeep` placeholders.

## Quality checks

```powershell
ruff check .
mypy src
pytest -q
```

## Next milestone

Step 6: embedding integration and ChromaDB vector storage.