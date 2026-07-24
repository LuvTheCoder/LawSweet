# NyayaFlow — Legal Knowledge Layer

RAG-powered retrieval infrastructure for Indian legal statutes and precedents. Built for the **Google Build with Gemma** hackathon.

## Architecture

```
Raw Case Documents
      ↓
  Structured Extraction → Case Graph
      ↓
  Legal Knowledge Layer (this repo)
      ↓  statutes + precedents, ranked & grounded
  Gemma (via Ollama)
      ↓
  Structured JSON → downstream triage modules
```

## Quick Start

```bash
# 1. Clone and set up environment
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

# 2. Configure
cp .env.example .env            # edit as needed

# 3. Pull Gemma via Ollama
ollama pull gemma3:4b

# 4. Ingest demo corpus (after Module 7 is built)
python scripts/run_ingestion.py --all

# 5. Start the API server (after Module 15 is built)
uvicorn backend.main:app --reload
```

## Project Structure

```
backend/        Python source — all modules
data/
  raw/
    statutes/   Raw statute files (PDF/TXT/MD)
    precedents/ Raw precedent files (PDF/TXT/MD)
  processed/    Cached chunked JSON
  vectorstore/  Qdrant local storage
scripts/        CLI utilities
tests/          Unit + integration tests
```

## Tech Stack

| Component | Choice | Reason |
|-----------|--------|--------|
| Vector DB | Qdrant (local) | Best metadata filtering, no Docker |
| Embeddings | BAAI/bge-small-en-v1.5 | Best quality/size for laptop + Gemma |
| Search | Dense + BM25 hybrid | Legal text needs exact-term matching |
| LLM | Gemma 3 4B via Ollama | Local, no paid API |
| API | FastAPI | Async, typed, auto-docs |

## Module Build Order

See `nyayaflow-legal-knowledge-layer-prompt.md` for the complete specification.
