import os

import pytest

pytest.importorskip("loguru")

from app.core.models import FileEvent
from app.pipeline import Pipeline
from tests.conftest import FakeSampler


def test_burst_creates_one_critical_incident(cfg, db, tmp_path):
    pipeline = Pipeline(cfg, db, FakeSampler())
    files = []
    for i in range(30):
        path = tmp_path / f"{i}.locked"
        path.write_bytes(os.urandom(2000))
        files.append(path)
        result = pipeline.handle(FileEvent("moved", str(tmp_path / f"{i}.txt"),
                                           str(path), 7.9, 100 + i / 10))
    assert result.level == "Critical"
    assert len(db.rows["incidents"]) == 1
    incident = next(iter(db.rows["incidents"].values()))
    assert len(incident["files"]) == 30 and len(incident["evidence"]) == 30
    assert all(f.exists() for f in files)
