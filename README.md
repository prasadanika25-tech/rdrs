# Ransomware Detection and Response System (RDRS)
Defensive, rule-based, educational. Simulation mode only: nothing is killed or deleted.

## Run
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python -m app.main --api         # dashboard: http://127.0.0.1:8000  docs: /docs
    python scripts/simulate.py       # second terminal

Or `docker compose up`, then in another terminal `docker compose exec rdrs python scripts/simulate.py`
(inside the container, process information covers only the container).

Reports: open `/reports`; files appear in `data/reports/`. Tests: `pytest --cov=app`.
`python scripts/check_all.py` runs the tests and a live end-to-end check.
After testing, run `pip freeze > requirements.txt` to pin versions.

## Design
    watchdog -> queue -> Pipeline -> DetectionEngine (60 s window, weighted rules)
                            |-> SQLite -> FastAPI -> dashboard, reports
                            |-> quarantine (copies), logs
    psutil snapshots --------^

Score: rapid activity 40, mass rename 30, high entropy 25, CPU 15, unknown program 10, capped at 100.
Normal is below 40, Warning 40-69, Critical 70+ (the guide's bands overlap at 40 and 70).

## Limitations
- watchdog does not say which process changed a file. The "suspect" is the top recent disk
  writer: a guess that may be wrong or empty, especially for very short bursts.
- Backups, builds or archive extraction can look like an attack. Compressed types are excluded
  from the entropy rule, so an attack keeping those extensions would evade that rule.
- Creating many normal files alone reaches Warning.
- Files removed before they can be read or copied have no entropy or evidence.
- The API has no authentication; keep it on localhost.

## Next steps
Canary files, real process attribution (ETW / auditd), per-folder baselines, HTML/PDF reports.
