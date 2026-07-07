"""Test fixtures: an isolated in-memory SQLite database and API client.

The service layer is session-injected, so business logic is tested directly
against SQLite without any external infrastructure.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_session
from app.main import app
from app.models.base import Base


@pytest.fixture()
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture()
def session(engine):
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(session):
    # No context manager: skip the app lifespan so the Postgres startup hook
    # doesn't run. Tables come from the injected SQLite session instead.
    app.dependency_overrides[get_session] = lambda: session
    c = TestClient(app)
    yield c
    app.dependency_overrides.clear()
