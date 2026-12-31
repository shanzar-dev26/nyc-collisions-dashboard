from pathlib import Path
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Pakistan Crash Command Center",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

MONTH_ORDER = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');
      html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
      }
      .stApp {
        background-color: #0E1117;
        color: #E6EDF3;
      }
      .kpi-card {
        background: #161B22;
        border: 1px solid #30363D;
        border-radius: 12px;
        padding: 16px 18px;
      }
      .kpi-label {
        font-size: 12px;
        color: #8B949E;
        text-transform: uppercase;
        letter-spacing: 0.06em;
      }
      .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 26px;
        font-weight: 700;
        color: #F0F6FC;
        margin-top: 6px;
      }
      .badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
        margin-left: 6px;
        border: 1px solid #30363D;
      }
      .badge-exact { background: #0D2818; color: #3FB950; border-color: #238636; }
      .badge-pace { background: #2A210B; color: #D29922; border-color: #9E6A03; }
      .badge-est { background: #2B1215; color: #F85149; border-color: #DA3633; }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


@st.cache_data
def load_monthly_data() -> pd.DataFrame:
    path = DATA_DIR / "pakistan_monthly_crashes_v4.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")
    df["Month_Num"] = df["Month"].map({m: i + 1 for i, m in enumerate(MONTH_ORDER)})
    df["Period"] = pd.to_datetime(
        df["Year"].astype(str) + "-" + df["Month_Num"].astype(str).str.zfill(2) + "-01",
        errors="coerce",
    )
    for col in ["Total_Crashes", "Fatal_Crashes", "Non_Fatal_Crashes", "Killed", "Injured", "Serious_Injured"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.sort_values(["Period", "Agency"]).reset_index(drop=True)


@st.cache_data
def load_regional_data() -> pd.DataFrame:
    path = DATA_DIR / "pakistan_city_provincial_crash_dataset.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")
    for col in ["Total_Crashes", "Fatal_Crashes", "Non_Fatal_Crashes", "Persons_Killed", "Persons_Injured"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


@st.cache_data
def load_geojson():
    path = DATA_DIR / "pakistan_provinces.geojson"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def find_logo() -> Path | None:
    for candidate in [BASE_DIR / "assets" / "logo.png", BASE_DIR / "assets" / "image_a2e59d48.png"]:
        if candidate.exists():
            return candidate
    return None


def fmt_num(val) -> str:
    if pd.isna(val):
        return "—"
    return f"{int(round(val)):,}"


monthly_df = load_monthly_data()
regional_df = load_regional_data()
geojson_data = load_geojson()
logo_path = find_logo()

col_logo, col_title = st.columns([1, 8], vertical_alignment="center")
with col_logo:
    if logo_path:
        st.image(str(logo_path), width=68)
with col_title:
    st.markdown("## Pakistan Traffic Crash Command Center")
    st.markdown(
        '<span class="badge badge-exact">Exact</span>'
        '<span class="badge badge-pace">Pace</span>'
        '<span class="badge badge-est">Estimated</span>'
        " &nbsp; Multi-agency telemetry (2020–2026)",
        unsafe_allow_html=True,
    )

if monthly_df.empty:
    st.error("`data/pakistan_monthly_crashes_v4.csv` nahi mili.")
    st.stop()

st.sidebar.header("Command Filters")
years = sorted(monthly_df["Year"].dropna().unique().tolist())
selected_years = st.sidebar.multiselect("Years", years, default=years)

agencies = sorted(monthly_df["Agency"].dropna().unique().tolist())
selected_agencies = st.sidebar.multiselect("Agencies", agencies, default=agencies)

dtypes = sorted(monthly_df["Data_Type"].dropna().unique().tolist())
selected_dtypes = st.sidebar.multiselect("Data Quality", dtypes, default=dtypes)

filtered = monthly_df[
    monthly_df["Year"].isin(selected_years)
    & monthly_df["Agency"].isin(selected_agencies)
    & monthly_df["Data_Type"].isin(selected_dtypes)
].copy()

tabs = st.tabs([
    "Overview",
    "Monthly Trends",
    "Agency Comparison",
    "Provincial Map",
    "Data Ledger",
])

with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    metrics = [
        ("Total Crashes", filtered["Total_Crashes"].sum()),
        ("Fatalities (Killed)", filtered["Killed"].sum()),
        ("Injured", filtered["Injured"].sum()),
        ("Serious Injured (2026)", filtered["Serious_Injured"].sum()),
    ]
    for col, (label, val) in zip([c1, c2, c3, c4], metrics):
        col.markdown(
            f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{fmt_num(val)}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Monthly Fatalities Timeline")
    fig_line = px.line(
        filtered.dropna(subset=["Killed"]),
        x="Period",
        y="Killed",
        color="Agency",
        line_dash="Data_Type",
        markers=True,
        template="plotly_dark",
    )
    fig_line.update_layout(paper_bgcolor="#0E1117", plot_bgcolor="#161B22", hovermode="x unified")
    st.plotly_chart(fig_line, use_container_width=True)

with tabs[1]:
    metric_choice = st.selectbox(
        "Select Metric",
        ["Total_Crashes", "Killed", "Injured", "Serious_Injured", "Fatal_Crashes", "Non_Fatal_Crashes"],
    )
    pivot_df = (
        filtered.pivot_table(index="Month", columns="Year", values=metric_choice, aggfunc="sum")
        .reindex(MONTH_ORDER)
    )
    fig_heat = go.Figure(
        data=go.Heatmap(
            z=pivot_df.values,
            x=[str(c) for c in pivot_df.columns],
            y=pivot_df.index,
            colorscale="YlOrRd",
        )
    )
    fig_heat.update_layout(template="plotly_dark", paper_bgcolor="#0E1117", plot_bgcolor="#161B22", height=520)
    st.plotly_chart(fig_heat, use_container_width=True)

with tabs[2]:
    agg_agency = filtered.groupby(["Agency", "Data_Type"], as_index=False)[
        ["Total_Crashes", "Killed", "Injured"]
    ].sum()
    fig_bar = px.bar(
        agg_agency,
        x="Agency",
        y="Killed",
        color="Data_Type",
        barmode="group",
        template="plotly_dark",
    )
    fig_bar.update_layout(paper_bgcolor="#0E1117", plot_bgcolor="#161B22")
    st.plotly_chart(fig_bar, use_container_width=True)

with tabs[3]:
    if regional_df.empty or geojson_data is None:
        st.info("Provincial CSV ya GeoJSON missing hai.")
    else:
        map_metric = st.selectbox("Map Metric", ["Total_Crashes", "Persons_Killed", "Persons_Injured"])
        reg_agg = regional_df[regional_df["Province_Territory"] != "National"].groupby(
            "Province_Territory", as_index=False
        )[["Total_Crashes", "Persons_Killed", "Persons_Injured"]].sum()

        fig_map = px.choropleth(
            reg_agg,
            geojson=geojson_data,
            locations="Province_Territory",
            featureidkey="properties.NAME_1",
            color=map_metric,
            color_continuous_scale="OrRd",
            template="plotly_dark",
        )
        fig_map.update_geos(fitbounds="locations", visible=False)
        fig_map.update_layout(paper_bgcolor="#0E1117", height=520)
        st.plotly_chart(fig_map, use_container_width=True)
        st.dataframe(regional_df, use_container_width=True)

with tabs[4]:
    st.dataframe(filtered, use_container_width=True, height=480)
    st.download_button(
        "Download Filtered CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="pakistan_crashes_filtered.csv",
        mime="text/csv",
    )
