"""Load settings from config.yaml, plus runtime threshold overrides."""
import json
from pathlib import Path
from typing import Any

import yaml

OVERRIDES = Path("data/settings_override.json")


def load_config(path: str | Path = "config.yaml") -> dict[str, Any]:
    """Return the validated configuration."""
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    missing = {"watch_folders", "thresholds", "weights", "levels"} - set(cfg or {})
    if missing:
        raise ValueError(f"config is missing: {sorted(missing)}")
    return cfg


def apply_overrides(cfg: dict[str, Any], path: Path = OVERRIDES) -> None:
    """Merge thresholds saved through the API into cfg."""
    if path.exists():
        cfg["thresholds"].update(json.loads(path.read_text(encoding="utf-8")))
