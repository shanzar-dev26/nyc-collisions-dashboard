import streamlit as st
import pandas as pd

st.set_page_config(page_title="Pakistan Traffic Accidents", layout="wide")
st.title("Pakistan Traffic Accidents Dashboard")

df = pd.read_csv("data/traffic-accidents-annual-.csv", header=1)
df = df.dropna(how="all").reset_index(drop=True)

if not df.empty and df.shape[1] > 1:
    if str(df.iloc[0, 1]).strip().lower() == "year":
        df = df.iloc[1:].reset_index(drop=True)

df.columns = [str(c).strip() for c in df.columns]
if "Year" in df.columns:
    df["Year"] = df["Year"].astype(str).str.replace("*", "", regex=False).str.strip()

for col in ["Total number of accidents", "Fatal Accidents", "Non-Fatal Accidents", "Killed", "Injured"]:
    if col in df.columns:
        df[col] = pd.to_numeric(
            df[col].astype(str).str.replace(",", "", regex=False).str.strip(),
            errors="coerce",
        )

df = df.rename(columns={"Unnamed: 0": "Region"})

# Sidebar filter
years = sorted(df["Year"].dropna().unique().tolist())
selected_years = st.sidebar.multiselect("Select Year(s)", years, default=years)
filtered_df = df[df["Year"].isin(selected_years)] if selected_years else df

# KPI cards
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Accidents", f"{int(filtered_df['Total number of accidents'].sum()):,}")
c2.metric("Fatal Accidents", f"{int(filtered_df['Fatal Accidents'].sum()):,}")
c3.metric("Killed", f"{int(filtered_df['Killed'].sum()):,}")
c4.metric("Injured", f"{int(filtered_df['Injured'].sum()):,}")

# Charts
chart_df = filtered_df.set_index("Year")[["Fatal Accidents", "Non-Fatal Accidents"]]
st.bar_chart(chart_df)

st.dataframe(filtered_df, width="stretch")
