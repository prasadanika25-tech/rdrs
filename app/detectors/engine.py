"""Sliding-window analysis and weighted rule scoring."""
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.core.models import FileEvent


@dataclass
class Assessment:
    """Result of scoring the current window."""

    score: int
    level: str
    signals: list[str]
    metrics: dict[str, float]


class DetectionEngine:
    """Keeps recent events and scores them against the thresholds."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        self.cfg = cfg
        self.window: deque[FileEvent] = deque()

    def add(self, event: FileEvent) -> None:
        """Add an event and drop those older than the window."""
        self.window.append(event)
        cutoff = event.timestamp - self.cfg["window_seconds"]
        while self.window and self.window[0].timestamp < cutoff:
            self.window.popleft()

    def metrics(self) -> dict[str, float]:
        """Compute the window counters."""
        moves = [e for e in self.window if e.kind == "moved" and e.dest]
        skip = set(self.cfg["compressed_extensions"])
        entropies = {e.current_path: e.entropy for e in self.window
                     if e.entropy is not None and e.extension not in skip}
        high = [v for v in entropies.values() if v >= self.cfg["thresholds"]["entropy"]]
        scale = 60 / self.cfg["window_seconds"]
        changed = {e.path for e in self.window if e.kind != "deleted"}
        return {
            "modified_files": len(changed) * scale,
            "renames": len(moves),
            "extension_changes": sum(
                Path(e.path).suffix.lower() != e.extension for e in moves),
            "high_entropy_files": len(high),
            "average_entropy": sum(entropies.values()) / len(entropies) if entropies else 0.0,
        }

    def assess(self, process: dict[str, Any] | None = None) -> Assessment:
        """Score the window; process is the suspected writer, if known."""
        m, t = self.metrics(), self.cfg["thresholds"]
        fired = {
            "rapid_encryption": m["modified_files"] >= t["modified_files"],
            "mass_rename": (m["renames"] >= t["renames"]
                            or m["extension_changes"] >= t["extension_changes"]),
            "high_entropy": m["high_entropy_files"] >= t["high_entropy_files"],
        }
        if process and any(fired.values()):
            fired["cpu_spike"] = process.get("cpu_percent", 0) >= t["cpu_percent"]
            fired["unknown_program"] = (
                process.get("name", "").lower() not in self.cfg["trusted_programs"])
        signals = [name for name, on in fired.items() if on]
        score = min(100, sum(self.cfg["weights"][s] for s in signals))
        levels = self.cfg["levels"]
        level = ("Critical" if score >= levels["critical"]
                 else "Warning" if score >= levels["warning"] else "Normal")
        return Assessment(score, level, signals, m)
