# BCE Commodity Archive

A small, read-only archive of daily spot prices published on the [Bombay Commodity Association website](https://www.bce.net.in/). It stores source dates and all 47 rows from Oilseeds, Oils, and Deoiled Cakes. A dash in the source is stored as JSON `null` / SQL `NULL`.

## How it works

`main.py` fetches the homepage with bounded retries and timeouts. It writes the raw HTTP response before parsing, then identifies the category sections by their headings, reads the displayed source date, validates expected names and counts, and writes a unique JSON observation. Filenames include the UTC fetch timestamp, so repeated collections on a source date remain separate. `database/archive.sqlite3` is a local structured backup and is ignored by Git; committed JSON and raw HTML files are the shared archive used by GitHub Actions and the dashboard.

The live page text was inspected on 2026-12-03 and displayed the date 03-12-2026 and all three expected category sections. This environment could not directly fetch the raw HTTP response, so no live snapshot is claimed or included. `tests/fixtures/bce_homepage_rendered.html` is a clearly labeled reconstruction of the visible rendered text and section/row structure for offline tests; it is not presented as the site's original raw HTML. Confirm the live markup on an actual scraper run before relying on the first automated archive.

## Local setup (Windows PowerShell)

```powershell
cd "C:\Users\Bhirud Isha\OneDrive\Desktop\Practice\bce-commodity-archive"
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

Collect one real snapshot:

```powershell
python main.py
```

Launch the dashboard:

```powershell
streamlit run app.py
```

Run offline tests:

```powershell
python -m pytest
```

## Archive files

- `archive/raw/snapshot_<unique UTC timestamp>.html` contains the complete response body from each successful HTTP request, including responses whose extraction subsequently fails.
- `archive/processed/snapshot_<unique UTC timestamp>.json` contains metadata, checksum, source date, and all 47 validated records. These files are the permanent shared archive and the dashboard's data source.
- `database/archive.sqlite3` is a local SQLite copy for structured querying; it can be rebuilt/imported from JSON and is not required by Streamlit Community Cloud.

The importer keys SQLite rows by snapshot ID and commodity, so an identical import is ignored. New observation IDs remain distinct even when source dates and page content match. Historical archive files are never replaced by the collector.

## Daily GitHub Actions

`.github/workflows/daily_archive.yml` runs at 04:30 UTC (10:00 India Standard Time) and also supports **Run workflow**. It installs requirements, runs the same validated collector, and commits only new raw and processed archive files with the repository's `GITHUB_TOKEN`. The workflow grants `contents: write` for that job and serializes runs. A fetch or validation error exits nonzero before JSON is written, so the run fails without committing an invalid processed snapshot. Enable Actions and allow the workflow's repository write permission in repository settings if GitHub requires it.

## Public Streamlit deployment

Push this project to a GitHub repository, then create a Streamlit Community Cloud app selecting `app.py` as its entry point. The dashboard only reads the committed JSON archive, has no editing controls or credentials, and does not require the local SQLite file. Anyone with the app URL can view records; repository write access remains controlled by GitHub. Deployment is intentionally left as a manual setup step.

## Dependencies

Python, Requests, BeautifulSoup, SQLite (Python standard library), Streamlit, and Pandas. No separate server or cloud database is used.
