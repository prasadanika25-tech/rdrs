"""Entry point: python -m app.main [--watch DIR] [--api]"""
import argparse
import threading
from pathlib import Path
from queue import Empty, Queue

from watchdog.observers import Observer

from app.core.config import apply_overrides, load_config
from app.core.logs import log, setup_logging
from app.database.db import Database
from app.detectors.monitor import QueueHandler
from app.pipeline import Pipeline


def main() -> None:
    """Start monitoring, optionally with the API."""
    parser = argparse.ArgumentParser(description="RDRS")
    parser.add_argument("--watch", action="append", help="folder to watch")
    parser.add_argument("--api", action="store_true", help="also serve the dashboard")
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    cfg = load_config()
    setup_logging(cfg["log_dir"])
    pipeline = Pipeline(cfg, Database(cfg["database"]))
    ignored = [Path(cfg[k]).resolve() for k in ("quarantine_dir", "report_dir", "log_dir")]
    own = str(Path(cfg["database"]).resolve())
    queue: Queue = Queue()
    observer = Observer()
    for folder in args.watch or cfg["watch_folders"]:
        Path(folder).mkdir(parents=True, exist_ok=True)
        observer.schedule(QueueHandler(queue), str(Path(folder).resolve()), recursive=True)
        log("system").info("Watching {}", folder)
    observer.start()
    if args.api:
        import uvicorn
        threading.Thread(target=uvicorn.run, args=("app.api.main:app",),
                         kwargs={"host": args.host, "port": 8000}, daemon=True).start()
    try:
        while True:
            try:
                event = queue.get(timeout=1)
            except Empty:
                continue
            path = Path(event.current_path).resolve()
            if str(path).startswith(own) or any(path.is_relative_to(d) for d in ignored):
                continue
            apply_overrides(cfg)
            result = pipeline.handle(event)
            print(f"\revents={pipeline.count} score={result.score} {result.level}   ",
                  end="", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    main()
