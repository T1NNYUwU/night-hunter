"""Send finished experiments (out/<name>/summary.csv and logs.jsonl) to the server without running them again.

    NIGHTHUNTER_ADMIN_KEY=... python backend/post_sim.py URL OUT_DIR...

Rows the server already has are skipped there, so it is safe to run twice.
"""
import csv
import json
import os
import sys
import urllib.request
from pathlib import Path

ROWS, BYTES = 2000, 1_500_000  # per request (the server's limits are 5000 rows and 2 MB)


def batches(folder: Path):
    with open(folder / "summary.csv", encoding="utf-8", newline="") as f:
        rows = [{k: v for k, v in r.items() if v != ""} for r in csv.DictReader(f)]
    logs = [json.loads(line) for line in open(folder / "logs.jsonl", encoding="utf-8") if line.strip()]
    for i in range(0, len(rows), ROWS):
        yield {"rows": rows[i:i + ROWS], "logs": []}
    part, size = [], 0
    for log in logs:
        n = len(json.dumps(log))
        if part and size + n > BYTES:
            yield {"rows": [], "logs": part}
            part, size = [], 0
        part.append(log)
        size += n
    if part:
        yield {"rows": [], "logs": part}


if __name__ == "__main__":
    url, folders = sys.argv[1].rstrip("/") + "/v1/sim", sys.argv[2:]
    for folder in map(Path, folders):
        for body in batches(folder):
            req = urllib.request.Request(url, json.dumps(body, separators=(",", ":")).encode(), {
                "Content-Type": "application/json", "X-Api-Key": os.environ["NIGHTHUNTER_ADMIN_KEY"]})
            with urllib.request.urlopen(req, timeout=180) as res:
                print(folder.name, len(body["rows"]), "rows", len(body["logs"]), "logs ->", res.read().decode()[:200], flush=True)
