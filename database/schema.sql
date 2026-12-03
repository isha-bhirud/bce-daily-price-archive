PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS snapshots (
    snapshot_id TEXT PRIMARY KEY, source_date TEXT NOT NULL, fetched_at_utc TEXT NOT NULL,
    source_url TEXT NOT NULL, http_status INTEGER NOT NULL, raw_html_filename TEXT NOT NULL,
    sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS commodities (
    snapshot_id TEXT NOT NULL REFERENCES snapshots(snapshot_id), commodity TEXT NOT NULL,
    category TEXT NOT NULL, unit TEXT NOT NULL, price REAL,
    PRIMARY KEY (snapshot_id, commodity)
);
