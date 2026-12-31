from pathlib import Path
import pandas as pd
import streamlit as st

from charts import plot_casualties, plot_trends
from filters import apply_filters

st.set_page_config(page_title="Pakistan Traffic Accidents Dashboard", layout="wide")
st.title("Pakistan Traffic Accidents Dashboard")
st.caption("Source: Kaggle — Pakistan Traffic Accidents Dataset (2008–2019)")

DATA_PATH = Path("data/traffic-accidents-annual-.csv")


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    rename_map = {}
    for col in df.columns:
        low = col.lower()
        if "year" in low:
            rename_map[col] = "Year"
        elif "non-fatal" in low or "non-accident" in low or "non accident" in low:
            rename_map[col] = "Non_Fatal_Accidents"
        elif "fatal" in low:
            rename_map[col] = "Fatal_Accidents"
        elif "kill" in low:
            rename_map[col] = "Killed"
        elif "injur" in low:
            rename_map[col] = "Injured"
        elif "place" in low or "province" in low:
            rename_map[col] = "Place"

    df = df.rename(columns=rename_map)

    for num_col in ["Year", "Fatal_Accidents", "Non_Fatal_Accidents", "Killed", "Injured"]:
        if num_col in df.columns:
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    if "Year" in df.columns:
        df = df.dropna(subset=["Year"]).sort_values("Year")
    return df


if not DATA_PATH.exists():
    st.error("Missing data/traffic-accidents-annual-.csv. Upload the extracted CSV to data/.")
    st.stop()

raw_df = pd.read_csv(DATA_PATH)
df = normalize_columns(raw_df)

st.sidebar.header("Filters")
years = sorted(df["Year"].dropna().unique().tolist()) if "Year" in df.columns else []
selected_years = st.sidebar.multiselect("Select Year(s)", years, default=years)
min_fatal = st.sidebar.number_input("Minimum Fatal Accidents", min_value=0, value=0, step=100)

filtered_df = apply_filters(df, selected_years, int(min_fatal))

c1, c2, c3, c4 = st.columns(4)
c1.metric("Fatal Accidents", f"{int(filtered_df['Fatal_Accidents'].sum()):,}" if "Fatal_Accidents" in filtered_df else "N/A")
c2.metric("Non-Fatal / Other", f"{int(filtered_df['Non_Fatal_Accidents'].sum()):,}" if "Non_Fatal_Accidents" in filtered_df else "N/A")
c3.metric("Killed Persons", f"{int(filtered_df['Killed'].sum()):,}" if "Killed" in filtered_df else "N/A")
c4.metric("Injured Persons", f"{int(filtered_df['Injured'].sum()):,}" if "Injured" in filtered_df else "N/A")

col_left, col_right = st.columns(2)
with col_left:
    st.pyplot(plot_trends(filtered_df))
with col_right:
    st.pyplot(plot_casualties(filtered_df))

st.subheader("Dataset Preview")
st.dataframe(filtered_df, use_container_width=True)
