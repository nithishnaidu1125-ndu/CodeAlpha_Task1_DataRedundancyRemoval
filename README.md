# Task 1 — Data Redundancy Removal System

CodeAlpha Cloud Computing Internship

## What it does
- Classifies every incoming record as **UNIQUE**, **DUPLICATE**, or **FALSE_POSITIVE**.
- Uses a SHA-256 hash for instant exact-duplicate detection.
- Uses fuzzy string matching (`difflib`) to catch *near*-duplicates, while a
  configurable `key_field` (e.g. email, national ID) prevents genuinely
  different records from being wrongly rejected — that's the
  false-positive handling required by the task.
- Only records classified as `UNIQUE` are appended to the SQLite "cloud"
  database, keeping it accurate and free of redundant data.

## Files
- `redundancy_system.py` — core `Database` and `RedundancyChecker` classes.
- `demo.py` — runnable example that feeds sample records through the system.
- `requirements.txt` — dependencies (none beyond the standard library).

## How to run
```bash
pip install -r requirements.txt   # nothing to install, but kept for convention
python demo.py
```

## Extending for a real cloud deployment
- Swap `sqlite3` for a managed cloud database (AWS RDS, DynamoDB, Cloud SQL, etc.).
- Move the similarity threshold and key field to environment variables/config.
- Wrap `RedundancyChecker.add_record` in a REST endpoint (e.g. Flask/FastAPI)
  so other services can submit data for validation before insertion.
