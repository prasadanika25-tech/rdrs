"""REST API and dashboard. No authentication: keep it bound to localhost."""
import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import OVERRIDES, apply_overrides, load_config
from app.core.entropy import file_entropy
from app.database.db import Database
from app.reports.generator import generate

cfg = load_config()
db = Database(cfg["database"])
app = FastAPI(title="RDRS")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


class Scan(BaseModel):
    """A folder inside a watched folder."""

    path: str


class Settings(BaseModel):
    """Thresholds that may change at runtime."""

    model_config = ConfigDict(extra="forbid")
    modified_files: int | None = Field(None, ge=1)
    renames: int | None = Field(None, ge=1)
    extension_changes: int | None = Field(None, ge=1)
    high_entropy_files: int | None = Field(None, ge=1)
    entropy: float | None = Field(None, ge=0, le=8)
    cpu_percent: float | None = Field(None, ge=1)


@app.get("/")
def dashboard() -> FileResponse:
    """Serve the dashboard."""
    return FileResponse(Path(__file__).parent.parent / "dashboard" / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}


@app.get("/status")
def status() -> dict[str, Any]:
    """Current level, chart history and most changed files."""
    scores = db.recent("scores", 60)
    live = bool(scores) and time.time() - scores[0]["timestamp"] <= cfg["window_seconds"]
    top = Counter(e.get("dest") or e["path"] for e in db.recent("events", 500))
    snaps = db.recent("processes", 60)
    return {"level": scores[0]["level"] if live else "Normal",
            "score": scores[0]["score"] if live else 0,
            "simulation_mode": True,
            "entropy_history": [s["metrics"]["average_entropy"] for s in reversed(scores)],
            "cpu_history": [s["top"][0]["cpu_percent"] if s["top"] else 0 for s in reversed(snaps)],
            "top_files": top.most_common(8)}


@app.get("/alerts")
def alerts() -> list[dict[str, Any]]:
    """Recent alerts."""
    return db.recent("alerts", 20)


@app.get("/events")
def events() -> list[dict[str, Any]]:
    """Recent file events."""
    return db.recent("events", 50)


@app.get("/reports")
def reports() -> list[dict[str, str]]:
    """Generate and list reports for recent incidents."""
    history = db.recent("events", 5000)
    paths = [generate(i, history, cfg["report_dir"]) for i in db.recent("incidents", 10)]
    return [{"json": str(j), "csv": str(c)} for j, c in paths]


@app.post("/scan")
def scan(body: Scan) -> dict[str, Any]:
    """List high-entropy files under a watched folder."""
    target = Path(body.path).resolve()
    if not any(target.is_relative_to(Path(f).resolve()) for f in cfg["watch_folders"]):
        raise HTTPException(403, "path is outside the watched folders")
    apply_overrides(cfg)
    files = [p for p in target.rglob("*") if p.is_file() and not p.is_symlink()][:5000]
    high = [str(p) for p in files
            if (file_entropy(p) or 0) >= cfg["thresholds"]["entropy"]]
    return {"scanned": len(files), "high_entropy": high}


@app.post("/settings")
def settings(body: Settings) -> dict[str, Any]:
    """Save threshold changes; the monitor picks them up."""
    apply_overrides(cfg)
    cfg["thresholds"].update(body.model_dump(exclude_none=True))
    OVERRIDES.parent.mkdir(exist_ok=True)
    OVERRIDES.write_text(json.dumps(cfg["thresholds"]), encoding="utf-8")
    return cfg["thresholds"]
