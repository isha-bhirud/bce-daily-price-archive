"""Read-only Streamlit viewer for committed processed JSON snapshots."""
from pathlib import Path

import streamlit as st

from database.storage import load_archive_json
from dashboard_data import export_csv, filter_rows, rows_for_date

st.set_page_config(page_title="BCE Commodity Archive", page_icon="📚", layout="wide")
st.markdown("""
<style>
.stApp { background: #07111f; color: #e8eef7; }
[data-testid="stHeader"] { background: rgba(7,17,31,.9); }
[data-testid="stDataFrame"] { border: 1px solid #1e3552; border-radius: 8px; }
div[data-baseweb="select"] > div { background-color: #101f33; }
</style>
""", unsafe_allow_html=True)
st.title("BCE Commodity Archive")
st.caption("Daily Commodity Price Records")

snapshots = load_archive_json(Path(__file__).parent / "archive/processed")
if not snapshots:
    st.info("No archived snapshots are available yet. The daily workflow will add the first snapshot after a valid collection.")
    st.stop()

dates = sorted({item["source_date"] for item in snapshots}, reverse=True)
st.caption(f"Latest available archive date: **{dates[0]}** · **{len(dates)}** archived dates")
selected_date = st.selectbox("Archive date", dates)
categories = ["All", "Oilseeds", "Oils", "Deoiled Cakes"]
category = st.selectbox("Category", categories)
search = st.text_input("Search commodity")
rows = rows_for_date(snapshots, selected_date)
frame = filter_rows(rows, category, search)
display = frame.rename(columns={"commodity": "Commodity", "category": "Category", "unit": "Unit", "price": "Price"})
display["Price"] = display["Price"].where(display["Price"].notna(), "N/A")
st.dataframe(display, use_container_width=True, hide_index=True)
st.download_button("Download CSV", export_csv(frame),
                   file_name=f"bce_{selected_date}.csv", mime="text/csv")
