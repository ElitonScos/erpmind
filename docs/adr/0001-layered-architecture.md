# ADR 0001 — Layered / Clean Architecture

## Status
Accepted

## Context
The system mixes classic ERP business rules with an evolving AI stack
(LLM providers, agent frameworks, vector stores). These change at very
different rates and for different reasons.

## Decision
Separate the code into layers with a one-way dependency rule:

- `api` — HTTP concerns only (routing, serialization, status codes).
- `services` — business rules; the source of truth for the domain.
- `models` — persistence (SQLAlchemy).
- `ai` — the agent, its tools and RAG. It depends on `services`, never the
  other way around.

Domain errors are raised as typed exceptions and translated to HTTP codes only
at the API boundary.

## Consequences
- Business rules are testable without a web server or an LLM (see the SQLite
  service tests).
- The AI layer can be swapped or upgraded without touching business logic.
- Slightly more boilerplate than putting logic in route handlers — accepted as
  the cost of keeping the ERP core stable.
