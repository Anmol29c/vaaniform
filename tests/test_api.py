import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import main


client = TestClient(main.app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "vaaniform-api"


def test_extract_rejects_blank_transcript(monkeypatch):
    monkeypatch.setattr(main, "GEMINI_API_KEY", "test-key")
    response = client.post("/api/extract", json={"text": "   "})
    assert response.status_code == 400


def test_submission_review_requires_admin_key(monkeypatch, tmp_path):
    store = tmp_path / "submissions.json"
    monkeypatch.setattr(main, "SUBMISSIONS_FILE", str(store))
    monkeypatch.setenv("ADMIN_KEY", "test-admin-key")
    monkeypatch.setenv("ENABLE_SUBMISSIONS", "true")

    submitted = client.post("/api/submit", json={
        "name": "Test User",
        "age": "20",
        "address": "Test address",
        "email": "test@example.com",
        "phone": "9999999999",
    })
    assert submitted.status_code == 200
    assert submitted.json()["total_submissions"] == 1

    denied = client.get("/api/submissions")
    assert denied.status_code == 401

    allowed = client.get(
        "/api/submissions",
        headers={"X-Admin-Key": "test-admin-key"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["submissions"][0]["name"] == "Test User"
    assert json.loads(store.read_text("utf-8"))[0]["email"] == "test@example.com"



def test_public_submissions_disabled_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_SUBMISSIONS", raising=False)
    response = client.post("/api/submit", json={"name": "Demo User"})
    assert response.status_code == 503


def test_submission_field_limits():
    response = client.post("/api/submit", json={"name": "x" * 121})
    assert response.status_code == 422
