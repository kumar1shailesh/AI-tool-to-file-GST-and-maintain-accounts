from __future__ import annotations

from fastapi.testclient import TestClient

from gst_ai.api.server import api

client = TestClient(api)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["submit_to_gstn_enabled"] is False        # safe by default
    assert "csv" in data["plugins"]["extractor"]


def test_ingest():
    r = client.post("/ingest", json={"path": "./data/sample_invoices.csv"})
    assert r.status_code == 200
    assert r.json()["count"] >= 8


def test_reconcile():
    r = client.post("/reconcile", json={
        "ledger_path": "./data/sample_invoices.csv",
        "gstr2b_path": "./data/sample_gstr2b.csv",
        "period": "052026",
    })
    assert r.status_code == 200
    data = r.json()
    assert "rows" in data
    assert any(row["status"] == "MISSING_IN_LEDGER" for row in data["rows"])


def test_tax_compute_and_compare():
    r1 = client.post("/tax/compute", json={"gross_income": 1500000, "regime": "new"})
    assert r1.status_code == 200
    assert r1.json()["total_tax"] > 0

    r2 = client.post("/tax/compare", json={"gross_income": 1500000})
    assert r2.status_code == 200
    body = r2.json()
    assert "recommended" in body
    assert body["recommended"] in {"new", "old"}


def test_qa_endpoint_returns_citations():
    r = client.post("/qa", json={"question": "Conditions for input tax credit"})
    assert r.status_code == 200
    data = r.json()
    assert "citations" in data
    if not data["refused"]:
        assert len(data["citations"]) >= 1
