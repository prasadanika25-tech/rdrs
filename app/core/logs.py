"""Five rotating log files: system, events, alerts, errors, audit."""
from pathlib import Path

from loguru import logger


def setup_logging(log_dir: str) -> None:
    """Attach one sink per log channel."""
    for name in ("system", "events", "alerts", "audit"):
        logger.add(Path(log_dir) / f"{name}.log", rotation="5 MB", retention=5,
                   filter=lambda r, n=name: r["extra"].get("channel", "system") == n)
    logger.add(Path(log_dir) / "errors.log", rotation="5 MB", retention=5, level="ERROR")


def log(channel: str):
    """Return a logger bound to a channel."""
    return logger.bind(channel=channel)
