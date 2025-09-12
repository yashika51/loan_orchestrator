from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    r = client.get("/health")
    assert r.status_code == 200 # noqa: PLR2004
    assert r.json()["status"] == "ok"  # noqa: PLR2004
