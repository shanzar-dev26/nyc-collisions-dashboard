import pandas as pd

df = pd.read_csv("data/traffic-accidents-annual-.csv", header=1)
df = df.dropna(how="all").reset_index(drop=True)

# Pehli row agar abhi bhi 'Region'/'Year' jaisa label ho to drop karein
if str(df.iloc[0, 1]).strip().lower() == "year":
    df = df.iloc[1:].reset_index(drop=True)

# Extra spaces aur asterisks clean karein
df.columns = [str(c).strip() for c in df.columns]
if "Year" in df.columns:
    df["Year"] = df["Year"].astype(str).str.replace("*", "", regex=False).str.strip()

# Numeric columns convert karein
for col in ["Total number of accidents", "Fatal Accidents", "Non-Fatal Accidents", "Killed", "Injured"]:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", "").str.strip(), errors="coerce")
