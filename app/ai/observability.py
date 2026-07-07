"""LLM observability via Langfuse (tracing, cost, latency).

A no-op context manager is returned when tracing is not configured, so calling
code never needs to branch on whether observability is enabled.
"""
from contextlib import contextmanager

from app.config import get_settings

_settings = get_settings()


@contextmanager
def trace(name: str, **metadata):
    if not _settings.tracing_enabled:
        yield None
        return

    from langfuse import Langfuse  # lazy import

    client = Langfuse(
        public_key=_settings.langfuse_public_key,
        secret_key=_settings.langfuse_secret_key,
        host=_settings.langfuse_host,
    )
    span = client.trace(name=name, metadata=metadata)
    try:
        yield span
    finally:
        client.flush()
