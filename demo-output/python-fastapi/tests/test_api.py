"""Veterinary Clinic — generated smoke tests.

These exercise routing, the OpenAPI schema, and auth/validation guards
*without* a live database: the FastAPI lifespan (which connects to the
database) is never triggered because the TestClient is not used as a
context manager.

Run with:  pytest -q
"""

import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-ci")
os.environ.setdefault("MONGODB_URI", "mongodb://localhost:27017")
os.environ.setdefault("MONGODB_DB", "vet_clinic_test")

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402

client = TestClient(app)


def test_root_returns_metadata():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["slug"] == "vet-clinic"


def test_openapi_schema_registers_endpoints():
    res = client.get("/openapi.json")
    assert res.status_code == 200
    paths = res.json()["paths"]
    assert paths
    assert "/api/owners" in paths
    assert "/api/patients" in paths
    assert "/api/appointments" in paths


def test_malformed_id_returns_400():
    res = client.get("/api/owners/not-a-valid-id")
    assert res.status_code == 400


def test_register_rejects_weak_password():
    res = client.post(
        "/api/auth/register",
        json={"username": "abc", "password": "short"},
    )
    assert res.status_code in (400, 422)


def test_register_rejects_short_username():
    res = client.post(
        "/api/auth/register",
        json={"username": "ab", "password": "longenough123"},
    )
    assert res.status_code in (400, 422)
