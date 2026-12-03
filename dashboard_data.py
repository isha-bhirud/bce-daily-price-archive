"""Small, testable helpers used by the read-only Streamlit dashboard."""
import pandas as pd


def rows_for_date(snapshots: list[dict], source_date: str) -> list[dict]:
    matching = [item for item in snapshots if item["source_date"] == source_date]
    if not matching:
        return []
    # A date may have multiple observations. The date-only dashboard shows the
    # latest collection for that source date; each observation remains archived.
    latest = max(matching, key=lambda item: item["fetched_at_utc"])
    return latest["commodities"]


def filter_rows(rows: list[dict], category: str = "All", search: str = "") -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=["commodity", "category", "unit", "price"])
    if category != "All":
        frame = frame[frame.category == category]
    if search:
        frame = frame[frame.commodity.str.contains(search, case=False, na=False)]
    return frame


def export_csv(frame: pd.DataFrame) -> bytes:
    return frame.rename(columns={"commodity": "Commodity", "category": "Category",
                                 "unit": "Unit", "price": "Price"}).to_csv(index=False).encode("utf-8")
