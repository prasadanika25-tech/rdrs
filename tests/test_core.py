import os

from app.core.entropy import file_entropy, shannon_entropy
from app.core.models import FileEvent
from app.detectors.engine import DetectionEngine
from app.detectors.responder import quarantine


def test_entropy_bounds(tmp_path):
    assert shannon_entropy(b"") == 0
    assert shannon_entropy(b"aaaa") == 0
    assert shannon_entropy(bytes(range(256))) == 8
    path = tmp_path / "random"
    path.write_bytes(os.urandom(65536))
    assert file_entropy(path) > 7.9
    assert file_entropy(tmp_path / "missing") is None


def test_normal_activity(cfg):
    engine = DetectionEngine(cfg)
    engine.add(FileEvent("modified", "a.txt", entropy=4.0, timestamp=1))
    assert engine.assess().level == "Normal"


def test_compressed_backup_is_not_high_entropy(cfg):
    engine = DetectionEngine(cfg)
    for i in range(10):
        engine.add(FileEvent("created", f"{i}.zip", entropy=7.99, timestamp=1))
    assert engine.assess().score == 0


def test_window_expires(cfg):
    engine = DetectionEngine(cfg)
    engine.add(FileEvent("modified", "old", timestamp=0))
    engine.add(FileEvent("modified", "new", timestamp=100))
    assert [e.path for e in engine.window] == ["new"]


def test_score_caps_at_100(cfg):
    engine = DetectionEngine(cfg)
    for i in range(30):
        engine.add(FileEvent("moved", f"{i}.txt", f"{i}.locked", 7.9, 1))
    result = engine.assess({"name": "odd", "cpu_percent": 99})
    assert (result.score, result.level) == (100, "Critical")


def test_quarantine_copies_without_changing(tmp_path):
    original = tmp_path / "a.txt"
    original.write_text("keep")
    copies = quarantine([str(original), str(tmp_path / "gone")], tmp_path / "q", 1)
    assert len(copies) == 1 and original.read_text() == "keep"
