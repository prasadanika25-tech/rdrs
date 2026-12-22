# RDRS Write-up

## Design choices
The system uses simple weighted rules instead of machine learning, so every point in the score can be explained and no training data is needed. A file monitor sends events to a detection engine that looks at the last 60 seconds. The signals are rapid file changes (40), mass renaming (30), high entropy (25), high CPU (15) and unknown program (10), capped at 100. Below 40 is Normal, 40-69 is Warning, and 70 or more is Critical. Events are stored in SQLite and shown through a FastAPI dashboard. The system runs in simulation mode: it copies evidence but never deletes files or stops programs.

## How I tested
I ran the automated unit and integration tests on Windows with Python 3.14, with at least 90% code coverage. I also ran the safe simulation script, which creates 50 files, fills them with random bytes and renames them to .locked. The system reached Critical, created incidents and produced JSON and CSV reports. Docker deployment was not tested.

## A false-positive case
Backup or compression tools can change many files quickly and produce data with high entropy, which looks like encryption. To reduce this, common compressed file types are ignored by the entropy rule. The drawback is that an attack which keeps those extensions would get past that rule.

## Limitations and next steps
The suspect process is only a best guess, because the file monitor cannot tell which program changed a file. Next I would add real process tracking, decoy files that raise an alert when touched, and PDF reports.
