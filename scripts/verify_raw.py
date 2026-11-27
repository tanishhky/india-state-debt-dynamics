"""Check every vendored RBI file against the SHA-256 recorded when it was downloaded."""
import hashlib
import json
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
bad = 0
for entry in json.loads((RAW / "manifest.json").read_text()):
    path = RAW / entry["file"]
    if not path.exists():
        continue  # chapter PDFs are not vendored
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    ok = digest == entry["sha256"]
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {entry['file']}")
sys.exit(1 if bad else 0)
