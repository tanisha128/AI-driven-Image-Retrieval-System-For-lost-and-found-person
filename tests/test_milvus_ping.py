from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from src.app import app

RUN_MILVUS_TESTS = os.getenv("RUN_MILVUS_TESTS") == "1"

pytestmark = pytest.mark.skipif(
    not RUN_MILVUS_TESTS,
    reason="Set RUN_MILVUS_TESTS=1 to run Milvus integration tests.",
)


def test_milvus_ping() -> None:
    client = TestClient(app)
    response = client.get("/milvus/ping")
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["message"] == "Milvus connection is healthy"
    assert "host" in payload
    assert "port" in payload
