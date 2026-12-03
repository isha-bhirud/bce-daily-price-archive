import json
from pathlib import Path

import pytest

from database.storage import load_archive_json, store_snapshot, write_snapshot_json
from dashboard_data import export_csv, filter_rows, rows_for_date
from scraper.extract import CATEGORIES, extract_snapshot

ROOT = Path(__file__).parent
FIXTURE = ROOT / "fixtures/bce_homepage_rendered.html"


@pytest.fixture
def snapshot():
    source_date, commodities = extract_snapshot(FIXTURE.read_text(encoding="utf-8"))
    return source_date, commodities


def test_extracts_47_records_category_counts_and_date(snapshot):
    source_date, records = snapshot
    assert source_date.isoformat() == "2026-12-03"
    assert len(records) == 47
    assert {name: sum(r["category"] == name for r in records) for name in CATEGORIES} == {
        "Oilseeds": 16, "Oils": 21, "Deoiled Cakes": 10
    }


def test_missing_prices_are_null(snapshot):
    _, records = snapshot
    missing = {r["commodity"] for r in records if r["price"] is None}
    assert "Gr. Bolds 60/70" in missing
    assert "Castorseed Disa" in missing


def test_fails_when_expected_row_is_missing():
    html = FIXTURE.read_text(encoding="utf-8").replace("<td>Neem</td><td>-</td>", "")
    with pytest.raises(ValueError, match="Neem"):
        extract_snapshot(html)


def test_json_database_idempotency_and_history(tmp_path, snapshot):
    source_date, commodities = snapshot
    base = {"source_date": source_date.isoformat(), "fetched_at_utc": "2026-12-03T05:00:00+00:00",
            "source_url": "https://www.bce.net.in/", "http_status": 200,
            "raw_html_filename": "snapshot_a.html", "sha256": "abc", "commodities": commodities}
    db = tmp_path / "archive.sqlite3"
    first = {**base, "snapshot_id": "snapshot_a"}
    second = {**base, "snapshot_id": "snapshot_b", "fetched_at_utc": "2026-12-04T05:00:00+00:00"}
    assert store_snapshot(db, first)
    assert not store_snapshot(db, first)
    assert store_snapshot(db, second)

    processed = tmp_path / "processed"
    for item in (first, second):
        path = write_snapshot_json(processed, item)
        assert json.loads(path.read_text(encoding="utf-8")) == item
    loaded = load_archive_json(processed)
    assert len(loaded) == 2
    assert {r["category"] for r in loaded[0]["commodities"]} == set(CATEGORIES)


def test_date_category_filter_and_csv_export(snapshot):
    source_date, records = snapshot
    snaps = [{"snapshot_id": "earlier", "source_date": source_date.isoformat(),
              "fetched_at_utc": "2026-12-03T05:00:00+00:00", "commodities": []},
             {"snapshot_id": "latest", "source_date": source_date.isoformat(),
              "fetched_at_utc": "2026-12-03T06:00:00+00:00", "commodities": records},
             {"snapshot_id": "other", "source_date": "2026-12-02",
              "fetched_at_utc": "2026-12-02T06:00:00+00:00", "commodities": []}]
    assert len(rows_for_date(snaps, "2026-12-03")) == 47
    assert rows_for_date(snaps, "2026-12-04") == []
    selected = filter_rows(rows_for_date(snaps, source_date.isoformat()), "Oils")
    assert len(selected) == 21
    assert selected["price"].isna().any()
    csv = export_csv(selected).decode("utf-8")
    assert "Commodity,Category,Unit,Price" in csv
    assert "G.Nut Raw" in csv
