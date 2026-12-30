"""Interactive NYC Motor Vehicle Collisions dashboard (Streamlit).

Run with:  streamlit run app.py
All five filter controls feed one filtered DataFrame which drives every KPI and
every chart on the page, so filters stay fully linked across the dashboard.
"""

from __future__ import annotations

import streamlit as st
import pandas as pd

import charts
import filters

st.set_page_config(
    page_title="NYC Traffic Collisions Dashboard",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container { padding-top: 1.6rem; padding-bottom: 3rem; }
    .main h1 { color: #144552; }
    div[data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #dce5ec;
        border-radius: 10px;
        padding: 12px 14px;
        box-shadow: 0 1px 3px rgba(20, 69, 82, 0.06);
    }
    div[data-testid="stMetricLabel"] { color: #52606d; font-size: 0.85rem; }
    div[data-testid="stMetricValue"] { color: #144552; font-size: 1.5rem; }
    .section-note { color: #52606d; font-size: 0.9rem; margin-top: -8px; }
    .footer-note { color: #6b7a88; font-size: 0.82rem; }
</style>
""", unsafe_allow_html=True)


def _label(column: str | None) -> str:
    return str(column).replace("_", " ").title() if column else ""


@st.cache_data(show_spinner="Loading and cleaning the dataset...")
def load_data(path: str):
    return filters.load_and_clean_data(path)


df_full, raw_schema, report = load_data(str(filters.DATA_FILE))
schema = dict(raw_schema)
defaults = filters.get_filter_defaults(df_full, schema)
schema["_numeric_full_range"] = defaults["numeric_range"]
full_count = len(df_full)

RESET_VALUES = {
    "f_date_range": defaults["date_range"],
    "f_category_values": [],
    "f_numeric_range": defaults["numeric_range"],
    "f_multi_select_values": [],
    "f_search_text": "",
}

# ---------------------------------------------------------------------------
# Sidebar: filters + reset + dataset profile
# ---------------------------------------------------------------------------
for key, value in RESET_VALUES.items():
    st.session_state.setdefault(key, value)

with st.sidebar:
    st.title("Filters")
    st.caption("Controls apply to every KPI and chart at once.")
    if st.button("↺ Reset / Clear Filters", width="stretch"):
        for key, value in RESET_VALUES.items():
            st.session_state[key] = value
        st.rerun()

    st.markdown("**1. Date / Time Filter**")
    picked_dates = st.date_input(
        "Crash date range",
        min_value=defaults["date_range"][0],
        max_value=defaults["date_range"][1],
        key="f_date_range",
    )
    if not isinstance(picked_dates, (tuple, list)) or len(picked_dates) != 2:
        picked_dates = (picked_dates, picked_dates)

    cat_col = schema.get("primary_category_col")
    cat_options = sorted(df_full[cat_col].dropna().unique().tolist()) if cat_col else []
    st.markdown(f"**2. Category Filter — {_label(cat_col)}**")
    category_values = st.multiselect(
        f"Select one or more {_label(cat_col).lower()} values",
        options=cat_options,
        key="f_category_values",
        help="Leave empty to include every category.",
    )

    num_col = schema.get("numeric_filter_col")
    num_min, num_max = defaults["numeric_range"] if defaults["numeric_range"] else (0, 1)
    st.markdown(f"**3. Numerical Slider — {_label(num_col)}**")
    if num_col and float(num_max) > float(num_min):
        span = float(num_max) - float(num_min)
        step = 1.0 if span >= 10 and float(span).is_integer() else round(span / 100, 4) or 0.01
        numeric_range = tuple(float(v) for v in st.slider(
            f"Range of {_label(num_col).lower()}",
            min_value=float(num_min),
            max_value=float(num_max),
            step=step,
            key="f_numeric_range",
        ))
    else:
        numeric_range = (float(num_min), float(num_max))

    multi_col = schema.get("multi_select_col")
    multi_options = (
        sorted(df_full[multi_col].dropna().astype(str).value_counts().head(40).index.tolist())
        if multi_col else []
    )
    st.markdown(f"**4. Multi-Select Filter — {_label(multi_col)}**")
    multi_select_values = st.multiselect(
        f"Pick several {_label(multi_col).lower()} values",
        options=multi_options,
        key="f_multi_select_values",
        help="Leave empty to include every value.",
    )

    st.markdown("**5. Search / Text Filter**")
    search_text = st.text_input(
        "Keyword in street, ZIP, factor or vehicle",
        key="f_search_text",
        placeholder="e.g. BROADWAY, QUEENS, SPEEDING",
    )

    st.divider()
    with st.expander("Data cleaning summary"):
        st.markdown(f"**File:** `{report['source_file']}`")
        st.markdown(f"**Raw rows:** {report['raw_rows']:,} → **Cleaned rows:** {report['cleaned_rows']:,}")
        st.markdown(f"**Columns:** {report['raw_columns']} → {report['cleaned_columns']}")
        st.markdown(f"**Duplicates removed:** {report['duplicates_removed']:,}")
        st.markdown(f"**Invalid dates removed:** {report['invalid_dates_removed']:,}")
        st.markdown(f"**Invalid coordinates cleared:** {report.get('invalid_coordinates_cleared', 0):,}")
        st.markdown(f"**Blank/placeholder cells (raw):** {report['missing_cells_before']:,}")
        st.markdown(f"**Date span:** {report['date_min']} → {report['date_max']}")
        st.caption(
            "Cleaning: whitespace/case normalisation, placeholder-to-NaN conversion, "
            "numeric coercion, duplicate removal, date/time parsing, zero-fill for blank "
            "injury counts, coordinate validation and derived severity/time features."
        )

active_filters = {
    "date_range": picked_dates,
    "category_values": category_values,
    "numeric_range": numeric_range,
    "multi_select_values": multi_select_values,
    "search_text": search_text,
}
filtered = filters.apply_filters(df_full, active_filters, schema)
filtered_count = len(filtered)
pct_shown = (filtered_count / full_count * 100) if full_count else 0

# ---------------------------------------------------------------------------
# Page header and KPI cards
# ---------------------------------------------------------------------------
st.title("🚦 NYC Motor Vehicle Collisions — Interactive Dashboard")
st.markdown(
    "Explore traffic crash patterns across New York City. Use the sidebar to filter by date, "
    "borough, injury count, contributing factor or keyword — **every chart and KPI updates together**."
)
st.caption(
    "Dataset: NYC Open Data, *Motor Vehicle Collisions - Crashes* (Public Domain) "
    f"| {report['date_min']} to {report['date_max']} | Source file: `data/{report['source_file']}`"
)
st.caption(filters.describe_filters(active_filters, schema) + f" — **{filtered_count:,} of {full_count:,} records ({pct_shown:.1f}%)**")

if filtered.empty:
    st.warning("No records match the current filter combination. Use **Reset / Clear Filters** in the sidebar to start over.")
    st.stop()

col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.metric("Total Records", f"{filtered_count:,}", delta=f"{pct_shown:.1f}% of full data")
with col2:
    injured = int(filtered["total_injured"].sum()) if "total_injured" in filtered else int(
        pd.to_numeric(filtered[schema["numeric_filter_col"]], errors="coerce").sum()
    )
    st.metric("Persons Injured", f"{injured:,}")
with col3:
    killed = int(filtered["total_killed"].sum()) if "total_killed" in filtered else 0
    st.metric("Persons Killed", f"{killed:,}")
with col4:
    fatal = int((filtered["total_killed"] > 0).sum()) if "total_killed" in filtered else 0
    fatal_pct = (fatal / filtered_count * 100) if filtered_count else 0
    st.metric("Fatal Crashes", f"{fatal:,}", delta=f"{fatal_pct:.2f}% of shown")
with col5:
    if cat_col and not filtered[cat_col].dropna().empty:
        top_cat = filtered[cat_col].value_counts().idxmax()
        top_cat_n = int(filtered[cat_col].value_counts().max())
        st.metric(f"Top {_label(cat_col)}", str(top_cat), delta=f"{top_cat_n:,} crashes")
    else:
        st.metric("Peak Hour", str(int(filtered["hour"].mode().iloc[0])) + ":00" if "hour" in filtered else "—")

# ---------------------------------------------------------------------------
# Section 1: Overview & distributions
# ---------------------------------------------------------------------------
st.divider()
st.subheader("1. Overview & Distributions")
st.markdown('<p class="section-note">Where crashes happen, how severe injuries are, and the most frequent contributing factors.</p>', unsafe_allow_html=True)
a, b = st.columns(2)
with a:
    st.pyplot(charts.pie_chart(filtered), width="stretch")
    st.caption("Pie chart — share of records by borough (or primary category).")
with b:
    st.pyplot(charts.histogram_chart(filtered), width="stretch")
    st.caption("Histogram — frequency distribution of persons injured per crash.")
st.pyplot(charts.count_chart(filtered), width="stretch")
st.caption("Count plot — top contributing factors reported for the first vehicle.")

# ---------------------------------------------------------------------------
# Section 2: Trends over time
# ---------------------------------------------------------------------------
st.divider()
st.subheader("2. Trends Over Time")
st.markdown('<p class="section-note">Monthly movement and cumulative growth of crashes and injuries across the selected date range.</p>', unsafe_allow_html=True)
a, b = st.columns(2)
with a:
    st.pyplot(charts.line_chart(filtered), width="stretch")
    st.caption("Line chart — monthly crash count, moving average and total injuries.")
with b:
    st.pyplot(charts.area_chart(filtered), width="stretch")
    st.caption("Area chart — cumulative crashes stacked by severity.")

# ---------------------------------------------------------------------------
# Section 3: Relationships & spread
# ---------------------------------------------------------------------------
st.divider()
st.subheader("3. Relationships, Spread & Density")
st.markdown('<p class="section-note">How numerical measures relate, how they vary by category, and which features move together.</p>', unsafe_allow_html=True)
a, b = st.columns(2)
with a:
    st.pyplot(charts.scatter_chart(filtered), width="stretch")
    st.caption("Scatter plot — hour of day vs persons injured, with LOWESS trend.")
with b:
    st.pyplot(charts.box_chart(filtered), width="stretch")
    st.caption("Box plot — median, quartiles and outliers for injuries by borough.")
a, b = st.columns(2)
with a:
    st.pyplot(charts.violin_chart(filtered), width="stretch")
    st.caption("Violin plot — hour-of-day probability density by crash severity.")
with b:
    st.pyplot(charts.heatmap_chart(filtered), width="stretch")
    st.caption("Heatmap — Pearson correlation matrix of numeric features.")

# ---------------------------------------------------------------------------
# Section 4: Bonus views
# ---------------------------------------------------------------------------
st.divider()
st.subheader("4. Bonus Views")
if "latitude" in filtered.columns and "longitude" in filtered.columns:
    st.pyplot(charts.bubble_chart(filtered), width="stretch")
    st.caption("Bubble chart — crash locations sized by total casualties and coloured by severity.")
if st.checkbox("Show optional Pair Plot (sample of 180 records)"):
    st.pyplot(charts.pair_plot(filtered), width="stretch")

# ---------------------------------------------------------------------------
# Section 5: Data-driven insights
# ---------------------------------------------------------------------------
st.divider()
st.subheader("5. Key Insights (update with filters)")
insights = []
if cat_col and filtered[cat_col].notna().any():
    counts = filtered[cat_col].value_counts()
    insights.append(f"**{counts.index[0]}** leads with **{counts.iloc[0]:,}** crashes ({counts.iloc[0] / filtered_count * 100:.1f}% of the current selection).")
if "total_injured" in filtered:
    top_hour = int(filtered.groupby("hour")["total_injured"].sum().idxmax())
    insights.append(f"**{top_hour:02d}:00–{top_hour:02d}:59** is the peak hour for total persons injured ({int(filtered.loc[filtered['hour'] == top_hour, 'total_injured'].sum()):,} injuries).")
if "primary_contributing_factor" in filtered and filtered["primary_contributing_factor"].notna().any():
    top_factor = filtered["primary_contributing_factor"].value_counts().idxmax()
    insights.append(f"**{top_factor}** is the most frequently reported contributing factor.")
if "severity" in filtered:
    shares = filtered["severity"].value_counts(normalize=True) * 100
    insights.append(f"Severity mix: **{shares.get('Injury', 0):.1f}%** injury, **{shares.get('Fatal', 0):.1f}%** fatal, **{shares.get('Property Damage Only', 0):.1f}%** property damage only.")
if "is_weekend" in filtered:
    weekend_share = filtered["is_weekend"].mean() * 100
    insights.append(f"**{weekend_share:.1f}%** of crashes occur on weekends (Saturday/Sunday).")
for item in insights:
    st.markdown(f"- {item}")

st.divider()
st.markdown(
    '<p class="footer-note">Source: <a href="https://data.cityofnewyork.us/Transportation/Motor-Vehicle-Collisions-Crashes/h9gi-nx95">'
    'NYC Open Data — Motor Vehicle Collisions (Crashes)</a> · License: Public Domain (NYC Open Data Terms of Use). '
    'Built with Pandas, NumPy, Matplotlib, Seaborn and Streamlit.</p>',
    unsafe_allow_html=True,
)
