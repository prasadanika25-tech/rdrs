"""Watchdog adapter that turns raw events into FileEvent objects."""
from queue import Queue

from watchdog.events import FileSystemEvent, FileSystemEventHandler

from app.core.entropy import file_entropy
from app.core.models import FileEvent


class QueueHandler(FileSystemEventHandler):
    """Push create, modify, move and delete events onto a queue."""

    def __init__(self, queue: "Queue[FileEvent]") -> None:
        self.queue = queue

    def on_any_event(self, event: FileSystemEvent) -> None:
        """Convert one watchdog event."""
        if event.is_directory or event.event_type not in (
                "created", "modified", "moved", "deleted"):
            return
        item = FileEvent(event.event_type, str(event.src_path),
                         str(event.dest_path) if event.event_type == "moved" else None)
        if item.kind != "deleted":
            item.entropy = file_entropy(item.current_path)
        self.queue.put(item)
