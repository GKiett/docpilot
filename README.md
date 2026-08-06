# DocPilot

Production-oriented RAG assistant for technical documentation.

## Current milestone
Step 1: FastAPI project skeleton with configuration, logging, health and readiness endpoints.

## Requirements
- Python 3.10+
- Conda or venv

## Local setup
```bash
conda create -n docpilot python=3.10 -y
conda activate docpilot
pip install -e ".[dev]"
```

Windows PowerShell:
```powershell
Copy-Item .env.example .env
uvicorn src.main:app --reload
```

Open:
- Swagger: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health
- Readiness: http://127.0.0.1:8000/ready
