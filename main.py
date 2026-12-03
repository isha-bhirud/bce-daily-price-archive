"""Fetch, validate, archive, and store one BCE homepage snapshot."""
import hashlib
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from database.storage import store_snapshot, write_snapshot_json
from scraper.extract import SOURCE_URL, extract_snapshot
from scraper.fetch import fetch_homepage

ROOT = Path(__file__).resolve().parent
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def collect():
    response = fetch_homepage()
    fetched = datetime.now(timezone.utc)
    stamp = fetched.strftime("%Y%m%d_%H%M%S_%f")
    raw_dir, processed_dir = ROOT / "archive/raw", ROOT / "archive/processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    raw_name = f"snapshot_{stamp}.html"
    raw_path = raw_dir / raw_name
    raw_path.write_bytes(response.content)  # Preserve evidence even if parsing fails.
    checksum = hashlib.sha256(response.content).hexdigest()
    response.raise_for_status()
    source_date, commodities = extract_snapshot(response.text)
    snapshot = {
        "snapshot_id": f"snapshot_{stamp}", "source_date": source_date.isoformat(),
        "fetched_at_utc": fetched.isoformat(), "source_url": SOURCE_URL,
        "http_status": response.status_code, "raw_html_filename": raw_name,
        "sha256": checksum, "commodities": commodities,
    }
    write_snapshot_json(processed_dir, snapshot)
    store_snapshot(ROOT / "database/archive.sqlite3", snapshot)
    logging.info("Archived %s (%d commodities)", source_date, len(commodities))
    return snapshot


if __name__ == "__main__":
    try:
        collect()
    except Exception:
        logging.exception("BCE collection failed; no processed snapshot was recorded")
        raise
