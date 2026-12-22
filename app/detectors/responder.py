"""Copy evidence into quarantine. Originals are never changed."""
import hashlib
import shutil
from pathlib import Path

MAX_BYTES = 20 * 1024 * 1024


def quarantine(files: list[str], root: str | Path, incident_id: int) -> list[str]:
    """Copy existing regular files and return the paths of the copies."""
    target = Path(root) / f"incident_{incident_id}"
    target.mkdir(parents=True, exist_ok=True)
    copies = []
    for name in files:
        source = Path(name)
        try:
            if source.is_symlink() or not source.is_file() or source.stat().st_size > MAX_BYTES:
                continue
            tag = hashlib.sha256(str(source).encode()).hexdigest()[:8]
            copy = target / f"{tag}_{source.name}.evidence"
            shutil.copy2(source, copy)
            copies.append(str(copy))
        except OSError:
            continue
    return copies
