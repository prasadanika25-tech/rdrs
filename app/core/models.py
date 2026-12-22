"""Shared data objects."""
from dataclasses import dataclass, field
from pathlib import Path
from time import time


@dataclass
class FileEvent:
    """One file-system change. kind: created, modified, moved or deleted."""

    kind: str
    path: str
    dest: str | None = None
    entropy: float | None = None
    timestamp: float = field(default_factory=time)

    @property
    def current_path(self) -> str:
        """Where the file is after this event."""
        return self.dest or self.path

    @property
    def extension(self) -> str:
        """Lower-case extension of the current path."""
        return Path(self.current_path).suffix.lower()
