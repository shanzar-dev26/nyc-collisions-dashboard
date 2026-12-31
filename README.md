# NYC Motor Vehicle Collisions — Interactive Data Visualization Dashboard

An individual Exploratory Data Analysis (EDA) project built with **Pandas, NumPy, Matplotlib, Seaborn and Streamlit**. The app loads a real-world open-source crash dataset, cleans and enriches it, and presents interactive KPIs and charts that all respond to a shared set of sidebar filters.

- **Live App:** https://nyc-collisions-dashboard-2hccbjshwesahyyeiuz4gb.streamlit.app/

---

## 1. Dataset & License

| Item | Detail |
| --- | --- |
| Name | Motor Vehicle Collisions - Crashes |
| Source | [NYC Open Data](https://data.cityofnewyork.us/Transportation/Motor-Vehicle-Collisions-Crashes/h9gi-nx95) (NYC Department of Transportation) |
| License | **Public Domain** — NYC Open Data [Terms of Use](https://opendata.cityofnewyork.us/overview/); free to use and redistribute |
| Local file | `data/Motor_Vehicle_Collisions_-_Crashes.csv` (original dataset filename kept as downloaded) |
| Download URL | `https://data.cityofnewyork.us/resource/h9gi-nx95.csv?$limit=25000&$order=crash_date%20DESC` |
| Extract | 25,000 most recent crash records from the live Socrata API, 29 original columns → 42 cleaned columns, covering **13 Sep 2026 – 27 Dec 2026** |
| Why this dataset | Real open data with a date + time column, many numerical and categorical columns, and natural messiness (202,718 blank/placeholder cells, inconsistent uppercase formatting, 554 out-of-range coordinates) — no synthetic cleaning needed |

> The full NYC dataset contains over 1.8 million rows. A 25,000-row extract keeps the dashboard fast on a laptop while preserving the full column structure, date coverage and real-world data-quality issues. Change `DATA_FILE` in `filters.py` to point at any other CSV (including the full download) without rewriting the app.

---

## 2. Installation & Running

Requires **Python 3.10+** (tested on Python 3.12).

```bash
# 1. Create and activate a virtual environment (optional but recommended)
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch the dashboard
streamlit run app.py
