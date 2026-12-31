import pandas as pd


def apply_filters(df: pd.DataFrame, years: list, min_fatal: int = 0) -> pd.DataFrame:
    filtered = df.copy()

    if "Year" in filtered.columns and years:
        filtered = filtered[filtered["Year"].isin(years)]

    if "Fatal_Accidents" in filtered.columns and min_fatal > 0:
        filtered = filtered[filtered["Fatal_Accidents"] >= min_fatal]

    return filtered
