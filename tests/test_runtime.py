import sys
from queue import Queue

import pytest

pytest.importorskip("loguru")
pytest.importorskip("sqlalchemy")

from watchdog.events import DirCreatedEvent, FileCreatedEvent, FileMovedEvent

from app import main
from app.core.logs import log, setup_logging
from app.core.models import FileEvent
from app.detectors.monitor import QueueHandler
from app.detectors.process import ProcessSampler, suspect


def test_handler(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("hi")
    queue = Queue()
    handler = QueueHandler(queue)
    handler.on_any_event(DirCreatedEvent(str(tmp_path)))
    handler.on_any_event(FileCreatedEvent(str(path)))
    handler.on_any_event(FileMovedEvent("old", str(path)))
    first, second = queue.get_nowait(), queue.get_nowait()
    assert (first.kind, second.dest) == ("created", str(path))
    assert first.entropy == 1.0 and queue.empty()


def test_processes_and_logs(tmp_path):
    sampler = ProcessSampler()
    sampler.snapshot()
    assert sampler.snapshot()
    assert suspect([]) is None
    assert suspect([{"disk_write": 5}]) == {"disk_write": 5}
    setup_logging(str(tmp_path))
    log("audit").warning("hello")
    assert "hello" in (tmp_path / "audit.log").read_text()


def test_main_loop(cfg, tmp_path, monkeypatch):
    cfg.update(watch_folders=[str(tmp_path / "w")], database=str(tmp_path / "db"),
               log_dir=str(tmp_path / "logs"), report_dir=str(tmp_path / "r"))

    class OneEvent:
        items = [FileEvent("created", str(tmp_path / "w" / "f"))]

        def put(self, item):
            pass

        def get(self, timeout):
            if self.items:
                return self.items.pop()
            raise KeyboardInterrupt

    monkeypatch.setattr(main, "load_config", lambda: cfg)
    monkeypatch.setattr(main, "Queue", OneEvent)
    monkeypatch.setattr(sys, "argv", ["rdrs"])
    main.main()
    assert not OneEvent.items
