from pathlib import Path
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Pakistan Crash Command Center",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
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
        color: #FFFFFF;
      }
      .stApp {
        background-color: #0E1117;
        color: #FFFFFF;
      }

      /* Force bright white labels & headings */
      label, .stMarkdown, .stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 {
        color: #FFFFFF !important;
      }

      .hero-banner {
        background: linear-gradient(135deg, #161B22 0%, #101622 65%, #192231 100%);
        border: 1px solid #30363D;
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 14px;
      }
      .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 12px;
        margin: 10px 0 18px 0;
      }
      .agency-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
        gap: 12px;
        margin: 8px 0 18px 0;
      }
      .kpi-card, .panel-card, .agency-card {
        background: #161B22;
        border: 1px solid #30363D;
        border-radius: 12px;
        padding: 15px 18px;
        color: #FFFFFF;
      }
      .kpi-label {
        font-size: 11px;
        color: #FFFFFF;
        text-transform: uppercase;
        letter-spacing: 0.06em;
      }
      .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: clamp(20px, 2vw, 28px);
        font-weight: 700;
        color: #FFFFFF;
        margin-top: 6px;
      }
      .kpi-sub { font-size: 12px; color: #E6EDF3; margin-top: 4px; }

      .badge {
        display: inline-flex; align-items: center; padding: 2px 9px;
        border-radius: 999px; font-size: 11px; font-weight: 600; border: 1px solid #30363D;
      }
      .badge-exact { background: #0D2818; color: #56D364; border-color: #238636; }
      .badge-pace { background: #2A210B; color: #E3B341; border-color: #9E6A03; }
      .badge-est { background: #2B1215; color: #FF7B72; border-color: #DA3633; }

      /* Tabs white text fix (all Streamlit versions) */
      div[data-baseweb="tab-list"] {
        gap: 8px;
        flex-wrap: wrap;
        background: #161B22 !important;
        padding: 6px;
        border-radius: 10px;
        border: 1px solid #30363D;
      }
      button[data-baseweb="tab"],
      div[data-baseweb="tab"] {
        color: #FFFFFF !important;
        background: #1F2630 !important;
        border-radius: 8px;
        padding: 8px 14px;
        font-weight: 600;
        opacity: 1 !important;
      }
      button[data-baseweb="tab"] p,
      button[data-baseweb="tab"] span,
      button[data-baseweb="tab"] div,
      div[data-baseweb="tab"] p,
      div[data-baseweb="tab"] span {
        color: #FFFFFF !important;
        opacity: 1 !important;
      }
      button[data-baseweb="tab"][aria-selected="true"],
      div[data-baseweb="tab"][aria-selected="true"] {
        color: #FFFFFF !important;
        background: #238636 !important;
        border-bottom: 2px solid #79C0FF !important;
      }

      /* Selectbox & dropdown contrast fix */
      [data-baseweb="select"] > div {
        background-color: #161B22 !important;
        color: #FFFFFF !important;
        border-color: #484F58 !important;
      }
      [data-baseweb="select"] span,
      [data-baseweb="select"] input,
      [data-baseweb="select"] svg {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
      }
      ul[role="listbox"] {
        background-color: #161B22 !important;
        color: #FFFFFF !important;
        border: 1px solid #484F58 !important;
      }
      ul[role="listbox"] li {
        color: #FFFFFF !important;
      }
      ul[role="listbox"] li:hover {
        background-color: #238636 !important;
        color: #FFFFFF !important;
      }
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
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def find_logo():
    for p in [
        BASE_DIR / "assets" / "logo.png",
        BASE_DIR / "logo.png",
        BASE_DIR / "assets" / "image_a2e59d48.png",
    ]:
        if p.exists():
            return p
    return None


def fmt_num(v) -> str:
    return "—" if pd.isna(v) else f"{int(round(v)):,}"


def style_plotly_white(fig, height=None, hovermode=None):
    layout_kwargs = dict(
        template="plotly_dark",
        paper_bgcolor="#0E1117",
        plot_bgcolor="#161B22",
        font=dict(color="#FFFFFF", size=12),
        xaxis=dict(color="#FFFFFF", tickfont=dict(color="#FFFFFF"), title_font=dict(color="#FFFFFF"), gridcolor="#2A313C"),
        yaxis=dict(color="#FFFFFF", tickfont=dict(color="#FFFFFF"), title_font=dict(color="#FFFFFF"), gridcolor="#2A313C"),
        legend=dict(font=dict(color="#FFFFFF"), title_font=dict(color="#FFFFFF")),
    )
    if height is not None:
        layout_kwargs["height"] = height
    if hovermode is not None:
        layout_kwargs["hovermode"] = hovermode
    fig.update_layout(**layout_kwargs)
    return fig


monthly_df = load_monthly_data()
regional_df = load_regional_data()
geojson_data = load_geojson()
logo_path = find_logo()

if logo_path:
    st.sidebar.image(str(logo_path), use_container_width=True)
    c_logo, c_hero = st.columns([1.2, 10], vertical_alignment="center")
    with c_logo:
        st.image(str(logo_path), width=76)
    with c_hero:
        st.markdown(
            """
            <div class="hero-banner">
              <h2 style="margin:0;color:#FFFFFF;">Pakistan Traffic Crash Command Center</h2>
              <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px;">
                <span class="badge badge-exact">Exact</span>
                <span class="badge badge-pace">Pace</span>
                <span class="badge badge-est">Estimated</span>
                <span style="color:#FFFFFF;font-size:13px;">
                  Multi-agency telemetry • Monthly logs in v4 PDF start from 2022 (2000–2021 monthly tables are not in the PDF).
                </span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
else:
    st.markdown(
        """
        <div class="hero-banner">
          <h2 style="margin:0;color:#FFFFFF;">Pakistan Traffic Crash Command Center</h2>
          <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px;">
            <span class="badge badge-exact">Exact</span>
            <span class="badge badge-pace">Pace</span>
            <span class="badge badge-est">Estimated</span>
            <span style="color:#FFFFFF;font-size:13px;">
              Multi-agency telemetry • Monthly logs in v4 PDF start from 2022 (2000–2021 monthly tables are not in the PDF).
            </span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

if monthly_df.empty:
    st.error("`data/pakistan_monthly_crashes_v4.csv` nahi mili.")
    st.stop()

st.sidebar.header("Command Filters")
years = sorted(monthly_df["Year"].dropna().unique().tolist())
sel_years = st.sidebar.multiselect("Years", years, default=years)
agencies = sorted(monthly_df["Agency"].dropna().unique().tolist())
sel_agencies = st.sidebar.multiselect("Agencies", agencies, default=agencies)
dtypes = sorted(monthly_df["Data_Type"].dropna().unique().tolist())
sel_dtypes = st.sidebar.multiselect("Data Quality", dtypes, default=dtypes)

filtered = monthly_df[
    monthly_df["Year"].isin(sel_years)
    & monthly_df["Agency"].isin(sel_agencies)
    & monthly_df["Data_Type"].isin(sel_dtypes)
].sort_values(["Period", "Agency"]).copy()

tabs = st.tabs([
    "Command Overview",
    "Month Inspector & Peaks",
    "Monthly Trends",
    "Agency Comparison",
    "Provincial Map",
    "Data Ledger",
])

with tabs[0]:
    cards = [
        ("Total Crashes", filtered["Total_Crashes"].sum(), f"{filtered['Total_Crashes'].notna().sum()} monthly logs"),
        ("Fatalities (Killed)", filtered["Killed"].sum(), f"{filtered['Killed'].notna().sum()} monthly logs"),
        ("Injured", filtered["Injured"].sum(), f"{filtered['Injured'].notna().sum()} monthly logs"),
        ("Serious Injured (2026)", filtered["Serious_Injured"].sum(), "Rescue 1122 2026 series"),
    ]
    st.markdown(
        '<div class="kpi-grid">'
        + "".join(
            f'<div class="kpi-card"><div class="kpi-label">{l}</div>'
            f'<div class="kpi-value">{fmt_num(v)}</div><div class="kpi-sub">{s}</div></div>'
            for l, v, s in cards
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("### Agency Scorecards")
    ag_cards = []
    for ag, grp in filtered.groupby("Agency"):
        ag_cards.append(
            f'<div class="agency-card">'
            f'<div style="font-weight:700;font-size:15px;color:#FFFFFF;">{ag}</div>'
            f'<div class="kpi-sub">{len(grp)} records • {grp["Year"].min()}–{grp["Year"].max()}</div>'
            f'<div style="margin-top:10px;font-size:13px;color:#FFFFFF;">'
            f'Crashes: <b>{fmt_num(grp["Total_Crashes"].sum())}</b><br>'
            f'Killed: <b>{fmt_num(grp["Killed"].sum())}</b><br>'
            f'Injured: <b>{fmt_num(grp["Injured"].sum())}</b>'
            f'</div></div>'
        )
    st.markdown('<div class="agency-grid">' + "".join(ag_cards) + "</div>", unsafe_allow_html=True)

    c_left, c_right = st.columns([1.45, 1])
    with c_left:
        st.markdown("### Monthly Fatalities Timeline")
        timeline_df = filtered.dropna(subset=["Killed", "Period"]).sort_values(["Agency", "Period"])
        fig_line = go.Figure()
        for agency, grp in timeline_df.groupby("Agency", sort=False):
            grp = grp.sort_values("Period")
            fig_line.add_trace(
                go.Scatter(
                    x=grp["Period"], y=grp["Killed"], mode="lines+markers",
                    name=agency, connectgaps=False,
                    hovertemplate="<b>" + agency + "</b><br>%{x|%b %Y}<br>Killed: %{y:,}<extra></extra>",
                )
            )
        style_plotly_white(fig_line, height=400, hovermode="x unified")
        st.plotly_chart(fig_line, use_container_width=True)

    with c_right:
        st.markdown("### Annual Summary Breakdown")
        yr_sum = filtered.groupby("Year", as_index=False)[["Total_Crashes", "Killed", "Injured", "Serious_Injured"]].sum()
        fig_yr = px.bar(yr_sum, x="Year", y="Killed", template="plotly_dark", title="Fatalities by Year")
        style_plotly_white(fig_yr, height=220)
        fig_yr.update_layout(margin=dict(t=36, b=20))
        st.plotly_chart(fig_yr, use_container_width=True)
        st.dataframe(yr_sum, use_container_width=True, hide_index=True)

with tabs[1]:
    st.markdown("### Selected Month Intelligence (Below Chart)")
    periods_avail = filtered.dropna(subset=["Period"]).sort_values("Period", ascending=False)
    period_labels = periods_avail["Period"].dt.strftime("%B %Y").unique().tolist()
    picked_label = st.selectbox("Month / Year inspect karein", period_labels, index=0 if period_labels else None)

    if picked_label:
        picked_dt = pd.to_datetime(picked_label)
        snap = filtered[filtered["Period"] == picked_dt]
        st.markdown(
            f'<div class="panel-card"><b>{picked_label} Snapshot</b> — '
            f'Total Killed: <b>{fmt_num(snap["Killed"].sum())}</b> | '
            f'Total Crashes: <b>{fmt_num(snap["Total_Crashes"].sum())}</b> | '
            f'Injured: <b>{fmt_num(snap["Injured"].sum())}</b> | '
            f'Serious Injured: <b>{fmt_num(snap["Serious_Injured"].sum())}</b></div>',
            unsafe_allow_html=True,
        )
        st.dataframe(
            snap[["Agency", "Location", "Data_Type", "Total_Crashes", "Fatal_Crashes", "Non_Fatal_Crashes", "Killed", "Injured", "Serious_Injured"]],
            use_container_width=True, hide_index=True,
        )

    st.markdown("### Peak Months Highlights")
    p1, p2, p3 = st.columns(3)
    if filtered["Killed"].notna().any():
        r = filtered.loc[filtered["Killed"].idxmax()]
        p1.info(f"Peak Fatalities: **{r['Agency']}** ({r['Month']} {r['Year']}) — **{fmt_num(r['Killed'])}**")
    if filtered["Total_Crashes"].notna().any():
        r = filtered.loc[filtered["Total_Crashes"].idxmax()]
        p2.info(f"Peak Crashes: **{r['Agency']}** ({r['Month']} {r['Year']}) — **{fmt_num(r['Total_Crashes'])}**")
    if filtered["Serious_Injured"].notna().any():
        r = filtered.loc[filtered["Serious_Injured"].idxmax()]
        p3.info(f"Peak Serious Injured: **{r['Agency']}** ({r['Month']} {r['Year']}) — **{fmt_num(r['Serious_Injured'])}**")

with tabs[2]:
    metric_choice = st.selectbox("Metric", ["Total_Crashes", "Killed", "Injured", "Serious_Injured", "Fatal_Crashes", "Non_Fatal_Crashes"])
    pivot_df = filtered.pivot_table(index="Month", columns="Year", values=metric_choice, aggfunc="sum").reindex(MONTH_ORDER)
    fig_heat = go.Figure(
        data=go.Heatmap(
            z=pivot_df.values,
            x=[str(c) for c in pivot_df.columns],
            y=pivot_df.index,
            colorscale="YlOrRd",
            colorbar=dict(tickfont=dict(color="#FFFFFF"), title=dict(text=metric_choice, font=dict(color="#FFFFFF"))),
        )
    )
    style_plotly_white(fig_heat, height=520)
    st.plotly_chart(fig_heat, use_container_width=True)
    st.dataframe(pivot_df, use_container_width=True)

with tabs[3]:
    agg_agency = filtered.groupby(["Agency", "Data_Type"], as_index=False)[["Total_Crashes", "Killed", "Injured"]].sum()
    fig_bar = px.bar(agg_agency, x="Agency", y="Killed", color="Data_Type", barmode="group", template="plotly_dark")
    style_plotly_white(fig_bar)
    st.plotly_chart(fig_bar, use_container_width=True)
    st.dataframe(agg_agency, use_container_width=True, hide_index=True)

with tabs[4]:
    if regional_df.empty or geojson_data is None:
        st.info("Provincial CSV ya GeoJSON missing hai.")
    else:
        map_metric = st.selectbox("Map Metric", ["Total_Crashes", "Persons_Killed", "Persons_Injured"])
        reg_agg = regional_df[regional_df["Province_Territory"] != "National"].groupby(
            "Province_Territory", as_index=False
        )[["Total_Crashes", "Persons_Killed", "Persons_Injured"]].sum()
        fig_map = px.choropleth(
            reg_agg, geojson=geojson_data, locations="Province_Territory",
            featureidkey="properties.NAME_1", color=map_metric,
            color_continuous_scale="OrRd", template="plotly_dark",
        )
        fig_map.update_geos(fitbounds="locations", visible=False)
        style_plotly_white(fig_map, height=500)
        st.plotly_chart(fig_map, use_container_width=True)
        st.dataframe(regional_df, use_container_width=True, hide_index=True)

with tabs[5]:
    st.dataframe(filtered, use_container_width=True, height=480)
    st.download_button(
        "Download Filtered CSV",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="pakistan_crashes_filtered.csv",
        mime="text/csv",
    )
