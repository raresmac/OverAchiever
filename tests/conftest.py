import os
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

# Populate required Settings env vars before importing app.main
os.environ.setdefault("POSTGRES_USER", "test")
os.environ.setdefault("POSTGRES_PASSWORD", "test")
os.environ.setdefault("POSTGRES_DB", "test_db")
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test_db")

from app.database import get_session
from app.main import app


@pytest.fixture
def client():
    """FastAPI TestClient with database startup initialization mocked out."""

    async def override_get_session():
        yield AsyncMock()

    app.dependency_overrides[get_session] = override_get_session
    with (
        patch("app.main.init_db", new_callable=AsyncMock),
        TestClient(app) as test_client,
    ):
        yield test_client
    app.dependency_overrides.clear()
