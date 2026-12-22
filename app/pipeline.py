"""Event -> store -> score -> respond."""
from dataclasses import asdict
from typing import Any

from app.core.logs import log
from app.core.models import FileEvent
from app.detectors.engine import Assessment, DetectionEngine
from app.detectors.process import ProcessSampler, suspect
from app.detectors.responder import quarantine


class Pipeline:
    """Coordinates detection and incident response."""

    def __init__(self, cfg: dict[str, Any], db: Any, sampler: Any = None) -> None:
        self.cfg, self.db = cfg, db
        self.engine = DetectionEngine(cfg)
        self.sampler = sampler or ProcessSampler()
        self.count = 0
        self.incident: dict[str, Any] | None = None
        self._sampled = 0.0
        self._suspect: dict[str, Any] | None = None
        self._last_level = "Normal"
        self._last_score = 0
        self._last_critical = 0.0

    def handle(self, event: FileEvent) -> Assessment:
        """Process one event."""
        self.count += 1
        self.db.add("events", asdict(event))
        log("events").info("{} {} {}", event.kind, event.path, event.dest or "")
        if event.timestamp - self._sampled >= 2:
            rows = self.sampler.snapshot()
            self._suspect = suspect(rows) or self._suspect
            self._sampled = event.timestamp
            self.db.add("processes", {"timestamp": event.timestamp, "top": rows[:10]})
        self.engine.add(event)
        result = self.engine.assess(self._suspect)
        if result.score != self._last_score or event.timestamp == self._sampled:
            self.db.add("scores", {"timestamp": event.timestamp, **asdict(result)})
        if result.level != "Normal" and result.level != self._last_level:
            message = f"{result.level}: score {result.score} ({', '.join(result.signals)})"
            self.db.add("alerts", {"timestamp": event.timestamp, "message": message,
                                   "level": result.level, "score": result.score})
            log("alerts").warning(message)
        self._last_level, self._last_score = result.level, result.score
        if result.level == "Critical":
            self._respond(event, result)
        return result

    def _respond(self, event: FileEvent, result: Assessment) -> None:
        """Open an incident, or extend the one for the current burst."""
        quiet = event.timestamp - self._last_critical > self.cfg["window_seconds"]
        self._last_critical = event.timestamp
        new = self.incident is None or quiet
        if new:
            self.incident = {"timestamp": event.timestamp, "score": 0, "signals": [],
                             "files": [], "evidence": [], "process": self._suspect}
            self.incident["id"] = self.db.add("incidents", self.incident)
        inc = self.incident
        paths = [e.current_path for e in self.engine.window] if new else [event.current_path]
        fresh = [p for p in dict.fromkeys(paths) if event.kind != "deleted" or new]
        gone = {e.path for e in self.engine.window if e.kind == "moved"}  # old names
        inc["files"] = [p for p in dict.fromkeys(inc["files"] + fresh) if p not in gone]
        copies = quarantine(fresh, self.cfg["quarantine_dir"], inc["id"])
        inc["evidence"] = list(dict.fromkeys(inc["evidence"] + copies))
        inc["score"] = max(inc["score"], result.score)
        inc["signals"] = sorted(set(inc["signals"]) | set(result.signals))
        self.db.update("incidents", inc["id"], inc)
        if new:
            log("audit").warning("Incident {} opened; evidence copied", inc["id"])
            if self.cfg.get("terminate_process") and self._suspect:
                log("audit").warning("SIMULATION: would terminate PID {}", self._suspect["pid"])
