import itertools
from pathlib import Path

import pytest

from app.core.config import load_config


@pytest.fixture
def cfg(tmp_path):
    config = load_config(Path(__file__).parent.parent / "config.yaml")
    config["quarantine_dir"] = str(tmp_path / "quarantine")
    return config


class FakeDB:
    def __init__(self):
        self.rows, self.ids = {}, itertools.count(1)

    def add(self, table, data):
        row_id = next(self.ids)
        self.rows.setdefault(table, {})[row_id] = dict(data)
        return row_id

    def update(self, table, row_id, data):
        self.rows[table][row_id] = dict(data)


@pytest.fixture
def db():
    return FakeDB()


class FakeSampler:
    def snapshot(self):
        return []
