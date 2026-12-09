"""Tests without a database: client is created without lifespan, pool is None."""
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)


def test_root_returns_variant_and_version():
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "smarthome-rules"
    assert body["student"] == "230240"
    assert body["variant"] == "35"
    assert "message" in body


def test_liveness_does_not_depend_on_db():
    r = client.get("/health/live")
    assert r.status_code == 200
    assert r.json()["status"] == "alive"


def test_readiness_fails_without_db():
    assert client.get("/health/ready").status_code == 503


def test_rules_unavailable_without_db():
    assert client.get("/homes/1/rules").status_code == 503
    payload = {"name": "n", "condition": {"t": 1}, "action": {"a": 1}}
    assert client.post("/homes/1/rules", json=payload).status_code == 503


def test_rule_validation():
    r = client.post("/homes/1/rules", json={"name": "", "condition": {}, "action": {}})
    assert r.status_code == 422