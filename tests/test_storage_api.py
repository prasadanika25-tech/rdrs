import json

import pytest

pytest.importorskip("sqlalchemy")

from app.database.db import Database
from app.reports.generator import generate


def test_database_and_reports(tmp_path):
    db = Database(str(tmp_path / "t.db"))
    row = db.add("incidents", {"timestamp": 1, "score": 95, "signals": [],
                               "files": ["=x"], "evidence": [], "process": None})
    db.add("events", {"timestamp": 1, "kind": "created", "path": "=x",
                      "dest": None, "entropy": 8})
    json_path, csv_path = generate(db.get("incidents", row), db.recent("events"), tmp_path)
    assert json.loads(json_path.read_text())["threat_score"] == 95
    assert "'=x" in csv_path.read_text()


def test_api(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from app.api import main

    monkeypatch.setattr(main, "db", Database(str(tmp_path / "t.db")))
    monkeypatch.setattr(main, "OVERRIDES", tmp_path / "o.json")
    monkeypatch.setitem(main.cfg, "report_dir", str(tmp_path))
    client = TestClient(main.app)
    for url in ("/", "/health", "/status", "/alerts", "/events", "/reports"):
        assert client.get(url).status_code == 200
    assert client.post("/scan", json={"path": "/"}).status_code == 403
    assert client.post("/scan", json={"path": "data/sandbox"}).status_code == 200
    assert client.post("/settings", json={"renames": 5}).json()["renames"] == 5
    assert client.post("/settings", json={"simulation_mode": False}).status_code == 422
