"""SQLite storage through SQLAlchemy. Each table holds JSON records."""
from pathlib import Path
from typing import Any

from sqlalchemy import JSON, Column, Integer, MetaData, Table, create_engine, select

TABLES = ("events", "processes", "scores", "alerts", "incidents")


class Database:
    """Minimal insert, update and query layer."""

    def __init__(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{path}", connect_args={"timeout": 15})
        meta = MetaData()
        self.tables = {name: Table(name, meta, Column("id", Integer, primary_key=True),
                                   Column("data", JSON, nullable=False)) for name in TABLES}
        meta.create_all(self.engine)

    def add(self, table: str, data: dict[str, Any]) -> int:
        """Insert a record and return its id."""
        with self.engine.begin() as conn:
            result = conn.execute(self.tables[table].insert().values(data=data))
            return int(result.inserted_primary_key[0])

    def update(self, table: str, row_id: int, data: dict[str, Any]) -> None:
        """Replace a record."""
        t = self.tables[table]
        with self.engine.begin() as conn:
            conn.execute(t.update().where(t.c.id == row_id).values(data=data))

    def recent(self, table: str, limit: int = 100) -> list[dict[str, Any]]:
        """Newest records first."""
        t = self.tables[table]
        with self.engine.connect() as conn:
            rows = conn.execute(select(t).order_by(t.c.id.desc()).limit(limit))
            return [{**r.data, "id": r.id} for r in rows]

    def get(self, table: str, row_id: int) -> dict[str, Any] | None:
        """One record by id."""
        t = self.tables[table]
        with self.engine.connect() as conn:
            row = conn.execute(select(t).where(t.c.id == row_id)).first()
            return {**row.data, "id": row.id} if row else None
