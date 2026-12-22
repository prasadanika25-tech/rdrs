"""One-command check: tests with coverage, then a live end-to-end run.

Run from the project root with port 8000 free: python scripts/check_all.py
"""
import json
import subprocess
import sys
import time
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8000"


def call(path: str, body: dict | None = None):
    """Request one endpoint and decode the reply."""
    request = Request(BASE + path, data=json.dumps(body).encode() if body else None,
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=60) as reply:
        text = reply.read().decode()
    return json.loads(text) if path != "/" else text


def main() -> None:
    """Run every check; a failure stops with an error."""
    subprocess.run([sys.executable, "-m", "pytest", "--cov=app",
                    "--cov-report=term-missing", "--cov-fail-under=90"], check=True)
    app = subprocess.Popen([sys.executable, "-m", "app.main", "--api"])
    try:
        for _ in range(30):
            try:
                call("/health")
                break
            except OSError:
                time.sleep(1)
        before = {a["id"] for a in call("/alerts")}
        subprocess.run([sys.executable, "scripts/simulate.py"], check=True)
        time.sleep(8)
        assert app.poll() is None, "application stopped (is port 8000 in use?)"
        new = [a for a in call("/alerts") if a["id"] not in before]
        assert any(a["level"] == "Critical" for a in new), "no Critical alert"
        assert call("/events"), "no events"
        assert call("/status")["level"] == "Critical", "status is not Critical"
        assert call("/reports"), "no report"
        assert call("/scan", {"path": "data/sandbox"})["high_entropy"], "scan found nothing"
        assert "RDRS" in call("/"), "dashboard missing"
        print("\nALL CHECKS PASSED. Open data/reports and logs for sample output.")
    finally:
        app.terminate()


if __name__ == "__main__":
    main()
