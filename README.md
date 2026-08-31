# erpmind

An **AI-native ERP**. Three business modules - inventory, orders and finance -
exposed as a REST API, plus an **AI agent** that answers natural-language
questions by calling those modules as tools (function calling) and grounding
policy answers in a **RAG** layer.

Built to run **with or without an LLM**: set an `OPENAI_API_KEY` for full
LangGraph reasoning, or run it offline in deterministic mode - the API, the demo
and the test suite work either way.

A companion React, TypeScript and Vite frontend lives at
[erpmind-web](https://github.com/ElitonScos/erpmind-web).

---

## Why

Most "AI in the ERP" demos bolt a chatbot onto a database. erpmind does the
opposite: the ERP business rules are the source of truth, and the agent is a
thin, **auditable** layer that calls the same services the REST API does. Every
answer reports exactly which tools it invoked.

---

## How it works

```
                        POST /ai/ask  "Which products need reordering?"
                                     │
                                     ▼
                        ┌───────────────────────────┐
                        │        AI agent           │
                        │  LangGraph ReAct  ──or──  │
                        │  deterministic router     │
                        └──────────┬─────────┬──────┘
                       tool calling│         │ retrieval
                                   ▼         ▼
                     ┌──────────────────┐  ┌──────────────────┐
                     │ ERP services     │  │ RAG retriever    │
                     │ orders/inventory │  │ pgvector /       │
                     │ /finance         │  │ lexical fallback │
                     └────────┬─────────┘  └────────┬─────────┘
                              └───────────┬──────────┘
                                          ▼
                             PostgreSQL + pgvector
```

See [`docs/architecture.md`](docs/architecture.md) for C4 and sequence diagrams,
and [`docs/adr/`](docs/adr) for the architecture decisions.

---

## Features

| Area | What it does |
|------|--------------|
| **ERP core** | Inventory, orders and finance with real cross-module rules: creating an order validates stock, decrements inventory and auto-raises an invoice |
| **Domain integrity** | Typed domain errors, explicit order status state machine (`queued → confirmed → shipped`), business rules covered by tests |
| **AI agent** | Natural-language questions → ERP actions via **function/tool calling** (LangGraph ReAct) |
| **RAG** | Policy questions grounded in a knowledge base over **pgvector** (cosine + IVFFlat), with a lexical fallback offline |
| **Auditability** | Every response lists the tools the agent called, with arguments and results |
| **Observability** | Optional **Langfuse** tracing of prompts, cost and latency |
| **Evaluation** | Retrieval precision check in CI + optional **ragas** (faithfulness / relevancy) |
| **Ops** | Dockerized, `docker compose up`, GitHub Actions CI, health check |

---

## Tech stack

- **Python 3.12** · **FastAPI** · **SQLAlchemy 2**
- **PostgreSQL + pgvector**
- **LangChain / LangGraph** (ReAct agent, tool calling)
- **Langfuse** (LLM observability) · **ragas** (RAG evaluation)
- **Docker Compose** · **GitHub Actions** · **pytest**

---

## Quickstart

### With Docker (full stack + Postgres/pgvector)

```bash
git clone https://github.com/ElitonScos/erpmind.git
cd erpmind
cp .env.example .env          # optionally add OPENAI_API_KEY
docker compose up --build     # seeds demo data and starts the API
```

API docs at http://localhost:8000/docs

### Local (no Docker, offline mode)

```bash
python -m venv .venv && source .venv/Scripts/activate   # or bin/activate on *nix
pip install -r requirements.txt
export DATABASE_URL="sqlite:///erpmind.db"              # or a Postgres URL
export ALLOWED_ORIGINS="http://localhost:5173"          # frontend origin, defaults to *
uvicorn app.main:app --reload
```

---

## Example

```bash
# Create a product and an order (order raises an invoice automatically)
curl -X POST localhost:8000/inventory/products \
  -H 'content-type: application/json' \
  -d '{"sku":"MON-27","name":"27\" Monitor","unit_price":1500,"stock":5}'

curl -X POST localhost:8000/orders \
  -H 'content-type: application/json' \
  -d '{"customer":"Acme","lines":[{"product_id":1,"quantity":2}]}'

# Ask the ERP in natural language
curl -X POST localhost:8000/ai/ask \
  -H 'content-type: application/json' \
  -d '{"question":"Which products are low on stock and need reordering?"}'
```

```jsonc
{
  "answer": "1 product(s) need reordering: MON-27 (3).",
  "actions": [
    { "tool": "low_stock", "args": {}, "result": { "products": [{ "sku": "MON-27", "stock": 3 }] } }
  ],
  "mode": "deterministic"   // becomes "llm" when OPENAI_API_KEY is set
}
```

---

## Tests & evaluation

```bash
pip install -r requirements-dev.txt
pytest -q                       # business rules + agent + API (offline)
python -m scripts.evaluate_rag  # RAG retrieval precision (+ optional ragas)
```

---

## Project structure

```
app/
  api/         REST routers (inventory, orders, finance, ai)
  services/    business rules (the ERP core)
  models/      SQLAlchemy models
  schemas/     Pydantic contracts
  domain/      domain errors
  ai/          agent, tools, RAG, observability
docs/          architecture (C4) + ADRs
migrations/    pgvector schema
scripts/       seed + RAG evaluation
tests/         pytest suite (SQLite, no external services)
```

---

## License

MIT
