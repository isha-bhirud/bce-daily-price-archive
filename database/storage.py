import json
import sqlite3
from pathlib import Path


def store_snapshot(db_path: Path, snapshot: dict) -> bool:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as connection:
        connection.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        cursor = connection.execute(
            "INSERT OR IGNORE INTO snapshots VALUES (?, ?, ?, ?, ?, ?, ?)",
            (snapshot["snapshot_id"], snapshot["source_date"], snapshot["fetched_at_utc"],
             snapshot["source_url"], snapshot["http_status"], snapshot["raw_html_filename"], snapshot["sha256"]),
        )
        if cursor.rowcount == 0:
            return False
        connection.executemany(
            "INSERT INTO commodities VALUES (?, ?, ?, ?, ?)",
            [(snapshot["snapshot_id"], row["commodity"], row["category"], row["unit"], row["price"])
             for row in snapshot["commodities"]],
        )
    return True


def write_snapshot_json(directory: Path, snapshot: dict) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{snapshot['snapshot_id']}.json"
    path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def load_archive_json(directory: Path) -> list[dict]:
    snapshots = []
    for path in sorted(directory.glob("snapshot_*.json")):
        snapshots.append(json.loads(path.read_text(encoding="utf-8")))
    return snapshots
