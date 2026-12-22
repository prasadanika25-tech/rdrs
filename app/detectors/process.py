"""Process snapshots with psutil."""
import os
from typing import Any

import psutil


class ProcessSampler:
    """Snapshots processes and tracks bytes written between snapshots."""

    def __init__(self) -> None:
        self._procs: dict[int, psutil.Process] = {}
        self._written: dict[int, int] = {}

    def snapshot(self) -> list[dict[str, Any]]:
        """Return processes, biggest recent writers first."""
        rows = []
        for proc in psutil.process_iter():
            if proc.pid == os.getpid():
                continue
            proc = self._procs.setdefault(proc.pid, proc)  # keeps CPU history
            try:
                info = proc.as_dict(["pid", "name", "exe", "ppid", "cpu_percent",
                                     "memory_info"], ad_value=None)
                try:
                    total = proc.io_counters().write_bytes
                except (psutil.AccessDenied, AttributeError):
                    total = 0
            except psutil.NoSuchProcess:
                continue
            memory = info.pop("memory_info")
            info.update(name=info["name"] or "", cpu_percent=info["cpu_percent"] or 0.0,
                        memory=memory.rss if memory else 0,
                        disk_write=total - self._written.get(proc.pid, total))
            self._written[proc.pid] = total
            rows.append(info)
        return sorted(rows, key=lambda r: r["disk_write"], reverse=True)


def suspect(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Best guess only: the top recent disk writer, if anything wrote."""
    return rows[0] if rows and rows[0]["disk_write"] > 0 else None
