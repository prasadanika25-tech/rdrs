"""JSON and CSV incident reports."""
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ADVICE = [
    "Disconnect the affected machine from the network.",
    "Identify and verify the suspect process before stopping it.",
    "Preserve the quarantine folder and logs.",
    "Restore files from a known-good offline backup.",
]


def _iso(stamp: float) -> str:
    return datetime.fromtimestamp(stamp, timezone.utc).isoformat()


def _safe(value: str) -> str:
    """Stop spreadsheets treating a file name as a formula."""
    return "'" + value if value.startswith(("=", "+", "-", "@")) else value


def generate(incident: dict[str, Any], events: list[dict[str, Any]],
             out_dir: str | Path) -> tuple[Path, Path]:
    """Write both reports and return their paths."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = set(incident["files"])
    timeline = sorted(
        ({"time": _iso(e["timestamp"]), "event": e["kind"], "path": e["path"],
          "new_path": e.get("dest") or "", "entropy": e.get("entropy")}
         for e in events if (e.get("dest") or e["path"]) in files or e["path"] in files),
        key=lambda row: row["time"])
    report = {"incident_id": incident["id"], "opened": _iso(incident["timestamp"]),
              "threat_score": incident["score"], "signals": incident["signals"],
              "suspect_process_best_guess": incident["process"],
              "affected_files": incident["files"], "evidence": incident["evidence"],
              "recommendations": ADVICE, "timeline": timeline}
    json_path = out / f"incident_{incident['id']}.json"
    csv_path = json_path.with_suffix(".csv")
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["incident_id", "score", "time", "event", "path", "new_path", "entropy"])
        for row in timeline:
            writer.writerow([incident["id"], incident["score"], row["time"], row["event"],
                             _safe(row["path"]), _safe(row["new_path"]), row["entropy"]])
    return json_path, csv_path
