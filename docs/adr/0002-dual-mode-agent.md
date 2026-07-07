# ADR 0002 — Dual-mode agent with a shared tool registry

## Status
Accepted

## Context
The AI agent should use an LLM with function/tool calling in production, but the
project must also be runnable, testable and demonstrable without external API
keys or network access.

## Decision
Define ERP capabilities once as a `Tool` registry (name, description, callable,
parameter schema). Two execution paths consume it:

- **LLM mode** — a LangGraph ReAct agent binds the tools to the model and lets
  it reason and call them (plus a `retrieve_policy` tool for RAG).
- **Deterministic mode** — a rule-based router maps the user's intent to a tool
  and composes the answer, falling back to retrieval for policy questions.

Both paths return the same `AskResponse`, including an audited `actions[]` list.

## Consequences
- CI and the test suite run offline and deterministically.
- No drift between what the LLM can do and what the offline path can do — the
  tools are the single source of truth.
- The deterministic router is intentionally simple; it is a fallback, not a
  replacement for the LLM's reasoning.
