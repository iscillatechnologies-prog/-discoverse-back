"""Smoke tests — make sure the app boots and routes are wired."""
from fastapi.testclient import TestClient
from app.main import app


def test_health():
    with TestClient(app) as c:
        r = c.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


def test_agents_list():
    with TestClient(app) as c:
        r = c.get("/api/chat/agents")
        # Unauthenticated, but endpoint exists
        assert r.status_code in (200, 401)


def test_openapi():
    with TestClient(app) as c:
        r = c.get("/openapi.json")
        assert r.status_code == 200
        paths = r.json()["paths"]
        assert "/api/auth/signup" in paths
        assert "/api/chat/stream" in paths
        assert "/api/conversations" in paths
