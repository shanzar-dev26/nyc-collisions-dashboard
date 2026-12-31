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

st.dataframe(df, width="stretch")
