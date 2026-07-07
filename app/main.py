"""erpmind — an AI-native ERP.

FastAPI application wiring the ERP modules (inventory, orders, finance) and the
AI agent endpoint, with domain errors mapped to HTTP responses.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import ai, finance, inventory, orders
from app.database import init_db
from app.domain.exceptions import (
    DomainError,
    InsufficientStockError,
    InvalidTransitionError,
    NotFoundError,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="erpmind",
    version="0.1.0",
    description="AI-native ERP: inventory, orders and finance with an LLM agent.",
    lifespan=lifespan,
)

app.include_router(inventory.router)
app.include_router(orders.router)
app.include_router(finance.router)
app.include_router(ai.router)


_STATUS = {
    NotFoundError: 404,
    InsufficientStockError: 409,
    InvalidTransitionError: 409,
}


@app.exception_handler(DomainError)
def _domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
    status = next((code for typ, code in _STATUS.items() if isinstance(exc, typ)), 400)
    return JSONResponse(status_code=status, content={"detail": str(exc)})


@app.get("/health", tags=["ops"])
def health() -> dict[str, str]:
    return {"status": "ok"}
