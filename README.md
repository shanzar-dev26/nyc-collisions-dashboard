# NYC Motor Vehicle Collisions — Interactive Data Visualization Dashboard

An individual Exploratory Data Analysis (EDA) project built with **Pandas, NumPy, Matplotlib, Seaborn and Streamlit**. The app loads a real-world open-source crash dataset, cleans and enriches it, and presents interactive KPIs and charts that all respond to a shared set of sidebar filters.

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
```

Streamlit opens at `http://localhost:8501`. Use the sidebar controls to filter; click **↺ Reset / Clear Filters** to restore defaults.

To explore the cleaning and analysis step by step:

```bash
pip install jupyter
jupyter notebook notebooks/analysis.ipynb
```

---

## 3. Project Structure

```
Default Project/
├── data/
│   └── Motor_Vehicle_Collisions_-_Crashes.csv   # original filename, unmodified download
├── notebooks/
│   └── analysis.ipynb                           # full EDA: cleaning, profiling, all charts
├── app.py                                       # Streamlit layout, KPIs, sidebar, insights
├── charts.py                                    # all Matplotlib / Seaborn chart functions
├── filters.py                                   # loading, cleaning, schema inference, filters
├── requirements.txt                             # pinned compatible package ranges
└── README.md                                    # this document
```

---

## 4. Data Cleaning & Preprocessing (Pandas)

Implemented in `filters.load_and_clean_data()` and reported live in the app sidebar. On the downloaded extract: **25,000 rows retained**, **554 invalid coordinates cleared**, **0 duplicates and 0 invalid dates** (checks still run on any dataset that has them).

1. **Column normalisation** — snake_case names for consistency.
2. **Text standardisation** — trim whitespace, collapse repeated spaces, uppercase categorical values, convert placeholder tokens (`UNKNOWN`, `N/A`, `NULL`, `-`, blanks) to `NaN`; treat `DOES NOT APPLY` in contributing-factor columns as a missing factor; validate 5-digit ZIP codes.
3. **Type coercion** — numeric columns parsed with `pd.to_numeric(errors="coerce")`; negative counts rejected; `crash_date` parsed with `pd.to_datetime` and `crash_time` converted to a timedelta to build `crash_datetime`.
4. **Deduplication** — exact duplicate rows and repeated `collision_id` records removed (first occurrence kept).
5. **Invalid dates** — rows without a parseable crash date removed.
6. **Missing injury counts** — blanks in `number_of_*` columns filled with `0` (documented assumption: a blank count in the source report means zero persons in that category).
7. **Coordinate validation** — latitude/longitude outside NYC bounds set to `NaN` instead of imputing fake locations.
8. **Feature engineering** — `total_injured`, `total_killed`, `total_casualties`, `severity` (Fatal / Injury / Property Damage Only), `primary_contributing_factor`, `primary_vehicle_type`, plus `hour`, `day_of_week`, `month`, `year`, `is_weekend`, `date`.

Schema inference in `filters.infer_schema()` detects date, numeric, categorical, ID and searchable columns automatically, so a different dataset with extra columns can be dropped into `data/` and used without rewriting the chart or filter code.

---

## 5. Charts Implemented

Every chart has a clear title, labelled axes, a legend where useful, and one consistent color palette (`#144552`, `#1f7a8c`, `#e76f51`, `#f4a261`, `#2a9d8f`, `#6d597a`).

| # | Chart | What it shows |
| --- | --- | --- |
| 1 | **Pie Chart** | Distribution of crashes by borough |
| 2 | **Histogram** | Frequency distribution of persons injured per crash, with mean/median |
| 3 | **Line Chart** | Monthly crash trend, 3-period moving average and total injuries |
| 4 | **Scatter Plot** | Relationship between hour of day and persons injured, with LOWESS trend |
| 5 | **Box Plot** | Spread, median and outliers of injuries by borough |
| 6 | **Heatmap** | Pearson correlation matrix of numeric features |
| 7 | **Area Chart** | Cumulative crashes over time stacked by severity |
| 8 | **Count Plot** | Top 10 contributing factors |
| 9 | **Violin Plot** | Hour-of-day probability density by crash severity |
| 10 | **Bubble Chart** *(bonus)* | Geographic crash locations sized by total casualties, coloured by severity |
| 11 | **Pair Plot** *(bonus, optional)* | Pairwise relationships for selected numeric features |

---

## 6. Linked Dashboard Filters

All five filters combine into a single filtered DataFrame that drives **every KPI, insight and chart simultaneously**:

1. **Date / Time Filter** — date range picker on crash dates
2. **Category Filter** — dropdown/multi-select for one or more boroughs
3. **Numerical Slider** — inclusive range slider on total persons injured
4. **Multi-Select Filter** — pick several contributing factors
5. **Search / Text Filter** — keyword across street names, ZIP, factors and vehicle types
6. **Reset / Clear Filters** — one button restores all defaults

Design: single clean theme, title + short description at the top, sidebar filters, top KPI cards (total records, persons injured, persons killed, fatal crashes, top borough), grouped chart sections, readable typography, and responsive `use_container_width` figures.

---

## 7. Main Insights

Computed dynamically in the dashboard for the active filter selection. Full-dataset highlights from the 25,000-row extract:

- **Brooklyn** leads with **7,862 crashes (31.4%)**, ahead of Queens (6,861), Manhattan (4,650), the Bronx (3,922) and Staten Island (897).
- **29,742 people were injured and 121 killed** across **60 fatal crashes**.
- Severity split: **52.8% property damage only, 47.0% injury, 0.2% fatal**.
- **17:00 (5 PM)** is the peak hour for total persons injured — the evening commute.
- **Driver Inattention/Distraction** is the top reported contributing factor (**6,013 crashes**), followed by **Failure to Yield Right-of-Way** (1,727). A large share of reports leave the factor blank or "Does Not Apply" — a documented data-quality limitation.
- **26.3%** of crashes occur on weekends.

All of these figures update live when filters change.

---

## 8. 5–10 Minute Demo Outline

1. **Problem & data** (1 min): source, license, size, why NYC crash data is interesting and messy.
2. **Cleaning** (1.5 min): show the sidebar cleaning summary and `notebooks/analysis.ipynb` before/after counts.
3. **KPIs & design** (1 min): top cards, theme, grouped sections, responsive layout.
4. **Charts** (2.5 min): walk through all required chart types and what each answers.
5. **Linked filters** (2 min): narrow dates → pick a borough → set injury slider → multi-select factor → keyword search → show every chart and KPI changing together → reset.
6. **Insights & limitations** (1 min): dynamic insights, missing contributing factors, public-domain source, and how to swap in another dataset.

---

## 9. Notes & Limitations

- Blank `contributing_factor_*` and `vehicle_type_code*` fields are common in NYC police reports; they remain missing (never fabricated) and appear as excluded rows in factor breakdowns.
- The 25,000-row extract is the most recent slice of a much larger live dataset; counts therefore represent this extract, not all NYC history.
- All analysis and code are original work for this course project.
