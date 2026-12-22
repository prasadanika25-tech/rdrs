"""Shannon entropy of bytes and files."""
import math
from collections import Counter
from pathlib import Path

SAMPLE_SIZE = 64 * 1024


def shannon_entropy(data: bytes) -> float:
    """Return entropy in bits per byte, from 0.0 to 8.0."""
    total = len(data)
    return -sum(n / total * math.log2(n / total) for n in Counter(data).values()) if total else 0.0


def file_entropy(path: str | Path) -> float | None:
    """Entropy of the first 64 KB, or None if the file cannot be read."""
    try:
        with open(path, "rb") as handle:
            return shannon_entropy(handle.read(SAMPLE_SIZE))
    except OSError:
        return None
