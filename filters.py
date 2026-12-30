"""Data loading, cleaning, schema inference and linked filtering.

The functions here are deliberately schema-driven: dropping a different CSV into
``data/`` and pointing ``DATA_FILE`` at it is enough for the dashboard to detect
date, numeric, categorical and searchable columns without rewriting anything.
Dataset-specific derived fields are added only when their source columns exist.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "Motor_Vehicle_Collisions_-_Crashes.csv"

DATE_CANDIDATES = (
    "crash_datetime", "crash_date", "datetime", "timestamp", "date",
    "order_date", "created_date", "start_date", "time",
)
ID_CANDIDATES = ("collision_id", "id", "record_id", "index", "unique_key")
PRIMARY_CATEGORY_CANDIDATES = (
    "borough", "category", "region", "country", "city", "department",
    "product_line", "gender", "segment",
)
MULTI_SELECT_CANDIDATES = (
    "primary_contributing_factor", "contributing_factor_vehicle_1",
    "vehicle_type_code1", "vehicle_type", "cause", "type", "status",
)
NUMERIC_FILTER_CANDIDATES = (
    "total_injured", "number_of_persons_injured", "total_casualties",
    "quantity", "amount", "value", "price", "sales",
)
COUNT_PREFIXES = ("number_of_", "count_", "total_")
PLACEHOLDERS = {"", "nan", "none", "null", "n/a", "na", "unknown", "unspecified", "-", "--", "?"}

# Filter keys shared between the sidebar widgets and apply_filters().
FILTER_KEYS = (
    "date_range", "category_values", "numeric_range",
    "multi_select_values", "search_text",
)


def _clean_column_name(name: str) -> str:
    return re.sub(r"[^0-9a-zA-Z]+", "_", str(name).strip().lower()).strip("_")


def _normalise_text(series: pd.Series) -> pd.Series:
    """Trim whitespace, collapse repeated spaces and turn placeholders into NaN."""
    cleaned = series.astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    return cleaned.mask(cleaned.str.lower().isin(PLACEHOLDERS))


def infer_schema(df: pd.DataFrame) -> dict:
    """Infer reusable column roles from an arbitrary cleaned DataFrame."""
    columns = list(df.columns)
    date_col = next((c for c in DATE_CANDIDATES if c in columns), None)
    if date_col is None:
        date_col = next(
            (c for c in columns if pd.api.types.is_datetime64_any_dtype(df[c])),
            None,
        )
    if date_col is None:
        date_col = next((c for c in columns if "date" in c or "time" in c), None)

    id_col = next((c for c in ID_CANDIDATES if c in columns), None)
    numeric_cols = [
        c for c in df.select_dtypes(include="number").columns
        if c != id_col and df[c].nunique(dropna=True) > 1
    ]

    text_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    categorical_cols = [
        c for c in text_cols
        if 1 < df[c].nunique(dropna=True) <= max(40, int(len(df) * 0.25))
    ]
    search_cols = text_cols + [c for c in DATE_CANDIDATES if c in columns and c not in text_cols]

    primary_category_col = next((c for c in PRIMARY_CATEGORY_CANDIDATES if c in categorical_cols), None)
    if primary_category_col is None:
        primary_category_col = next((c for c in categorical_cols if df[c].nunique() <= 20), None)
    if primary_category_col is None and categorical_cols:
        primary_category_col = categorical_cols[0]

    remaining_categories = [c for c in categorical_cols if c != primary_category_col]
    multi_select_col = next((c for c in MULTI_SELECT_CANDIDATES if c in remaining_categories), None)
    if multi_select_col is None:
        multi_select_col = next((c for c in remaining_categories if 2 <= df[c].nunique() <= 40), None)
    if multi_select_col is None and categorical_cols:
        multi_select_col = categorical_cols[-1]

    numeric_filter_col = next((c for c in NUMERIC_FILTER_CANDIDATES if c in numeric_cols), None)
    if numeric_filter_col is None and numeric_cols:
        numeric_filter_col = max(
            numeric_cols,
            key=lambda c: float(df[c].max() - df[c].min()) if np.isfinite(df[c].max() - df[c].min()) else 0,
        )

    return {
        "date_col": date_col,
        "date_display_col": "date" if "date" in columns else date_col,
        "id_col": id_col,
        "numeric_cols": numeric_cols,
        "categorical_cols": categorical_cols,
        "text_cols": text_cols,
        "search_cols": search_cols,
        "primary_category_col": primary_category_col,
        "multi_select_col": multi_select_col,
        "numeric_filter_col": numeric_filter_col,
    }


def load_and_clean_data(path: str | Path = DATA_FILE) -> tuple[pd.DataFrame, dict, dict]:
    """Load, clean and enrich the dataset; return (data, schema, cleaning_report)."""
    path = Path(path)
    raw = pd.read_csv(path, low_memory=False)
    report = {
        "source_file": path.name,
        "raw_rows": int(len(raw)),
        "raw_columns": int(raw.shape[1]),
    }
    raw_missing = int(raw.replace(r"^\s*$", np.nan, regex=True).isna().sum().sum())

    df = raw.copy()
    df.columns = [_clean_column_name(c) for c in df.columns]

    # 1. Normalise text: strip whitespace, fold case, replace placeholder tokens.
    for col in df.select_dtypes(include=["object", "string"]).columns:
        normalised = _normalise_text(df[col])
        if col in ("zip_code", "zip", "postal_code"):
            digits = normalised.str.replace(r"\D", "", regex=True)
            normalised = digits.where(digits.str.len() == 5)
            df[col] = normalised
        else:
            normalised = normalised.str.upper()
            # "DOES NOT APPLY" means no factor was assigned by the reporting officer.
            if col.startswith("contributing_factor_"):
                normalised = normalised.mask(normalised == "DOES NOT APPLY")
            df[col] = normalised

    # 2. Coerce numeric-looking columns; drop impossible negative counts.
    numeric_like = [
        c for c in df.columns
        if any(token in c for token in COUNT_PREFIXES + ("latitude", "longitude", "hour", "amount", "price", "quantity", "sales"))
    ]
    for col in numeric_like:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        if any(token in col for token in ("number_of_", "count_", "quantity")):
            df[col] = df[col].where(df[col] >= 0)

    # 3. Parse dates and optional time column.
    date_col = "crash_date" if "crash_date" in df.columns else next(
        (c for c in DATE_CANDIDATES if c in df.columns), None
    )
    if date_col is None:
        raise ValueError("No recognisable date/time column found in the dataset.")
    parsed_date = pd.to_datetime(df[date_col], errors="coerce")
    if "crash_time" in df.columns:
        # crash_date carries a "T00:00:00.000" suffix, so parse crash_time
        # separately and add it as a timedelta to the normalised date.
        parts = df["crash_time"].astype("string").str.strip().str.extract(r"^(\d{1,2}):(\d{2})$")
        hours = pd.to_numeric(parts[0], errors="coerce")
        minutes = pd.to_numeric(parts[1], errors="coerce")
        valid_time = hours.between(0, 23) & minutes.between(0, 59)
        offset = pd.to_timedelta(hours.where(valid_time).fillna(0), unit="h") + pd.to_timedelta(
            minutes.where(valid_time).fillna(0), unit="m"
        )
        df["crash_datetime"] = parsed_date.dt.normalize() + offset
        report["unparseable_times_defaulted_to_midnight"] = int(
            (~valid_time & df["crash_time"].notna()).sum()
        )
    else:
        df["crash_datetime"] = parsed_date
    df[date_col] = parsed_date

    # 4. Remove duplicates (exact rows and repeated record IDs).
    before = len(df)
    if "collision_id" in df.columns:
        df = df.drop_duplicates(subset=["collision_id"], keep="first")
    df = df.drop_duplicates()
    report["duplicates_removed"] = int(before - len(df))

    # 5. Drop rows without a valid date.
    before = len(df)
    df = df.dropna(subset=[date_col])
    report["invalid_dates_removed"] = int(before - len(df))

    # 6. Count columns: blanks in the source mean zero persons in that category.
    count_cols = [c for c in df.columns if c.startswith("number_of_")]
    for col in count_cols:
        df[col] = df[col].fillna(0).astype("int64")

    # 7. Validate NYC coordinates; out-of-range values become missing, not guessed.
    if {"latitude", "longitude"}.issubset(df.columns):
        valid_geo = df["latitude"].between(40.45, 40.92) & df["longitude"].between(-74.30, -73.65)
        report["invalid_coordinates_cleared"] = int((~valid_geo & df["latitude"].notna() & df["longitude"].notna()).sum())
        df.loc[~valid_geo, ["latitude", "longitude"]] = np.nan

    # 8. Dataset-specific derived features (only when their inputs exist).
    injured_cols = [c for c in count_cols if c.endswith("_injured")]
    killed_cols = [c for c in count_cols if c.endswith("_killed")]
    if "number_of_persons_injured" in df.columns and injured_cols and killed_cols:
        df["total_injured"] = df[injured_cols].sum(axis=1)
        df["total_killed"] = df[killed_cols].sum(axis=1)
        df["total_casualties"] = df["total_injured"] + df["total_killed"]
        df["severity"] = np.select(
            [df["total_killed"] > 0, df["total_injured"] > 0],
            ["Fatal", "Injury"],
            default="Property Damage Only",
        )

    factor_cols = [c for c in df.columns if c.startswith("contributing_factor_")]
    df["primary_contributing_factor"] = _first_non_null(df, factor_cols)
    vehicle_cols = [c for c in df.columns if c.startswith("vehicle_type_code")]
    df["primary_vehicle_type"] = _first_non_null(df, vehicle_cols)

    # 9. Generic calendar features so time-based charts work on other datasets too.
    dt = df["crash_datetime"]
    df["hour"] = dt.dt.hour
    df["day_of_week"] = dt.dt.day_name()
    df["month"] = dt.dt.to_period("M").astype(str)
    df["year"] = dt.dt.year
    df["is_weekend"] = dt.dt.dayofweek >= 5
    df["date"] = dt.dt.normalize()

    df = df.sort_values("crash_datetime").reset_index(drop=True)
    schema = infer_schema(df)
    report.update({
        "cleaned_rows": int(len(df)),
        "cleaned_columns": int(df.shape[1]),
        "missing_cells_before": raw_missing,
        "missing_cells_after": int(df.isna().sum().sum()),
        "date_min": df[date_col].min().date().isoformat(),
        "date_max": df[date_col].max().date().isoformat(),
    })
    return df, schema, report


def _first_non_null(df: pd.DataFrame, columns: list[str]) -> pd.Series:
    if not columns:
        return pd.Series(pd.NA, index=df.index, dtype="string")
    result = df[columns[0]].astype("string")
    for col in columns[1:]:
        result = result.fillna(df[col].astype("string"))
    return result


def get_filter_defaults(df: pd.DataFrame, schema: dict) -> dict:
    """Return the unfiltered default value for every filter."""
    numeric_col = schema.get("numeric_filter_col")
    numeric_range = (
        (int(df[numeric_col].min()), int(df[numeric_col].max()))
        if numeric_col and pd.api.types.is_numeric_dtype(df[numeric_col])
        else None
    )
    date_col = schema.get("date_display_col") or schema.get("date_col")
    date_range = (df[date_col].min().date(), df[date_col].max().date()) if date_col else None
    return {
        "date_range": date_range,
        "category_values": [],
        "numeric_range": numeric_range,
        "multi_select_values": [],
        "search_text": "",
    }


def apply_filters(df: pd.DataFrame, filters: dict, schema: dict) -> pd.DataFrame:
    """Apply every active filter to the data; the result feeds all charts and KPIs."""
    mask = pd.Series(True, index=df.index)

    date_col = schema.get("date_display_col") or schema.get("date_col")
    date_range = filters.get("date_range")
    if date_col and date_range and len(date_range) == 2 and date_range[0] and date_range[1]:
        start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        mask &= df[date_col].between(start, end)

    category_col = schema.get("primary_category_col")
    categories = filters.get("category_values") or []
    if category_col and categories:
        mask &= df[category_col].isin(categories)

    numeric_col = schema.get("numeric_filter_col")
    numeric_range = filters.get("numeric_range")
    if numeric_col and numeric_range and len(numeric_range) == 2:
        low, high = numeric_range
        mask &= df[numeric_col].between(low, high)

    multi_col = schema.get("multi_select_col")
    multi_values = filters.get("multi_select_values") or []
    if multi_col and multi_values:
        mask &= df[multi_col].isin(multi_values)

    search_text = (filters.get("search_text") or "").strip().lower()
    if search_text:
        text_mask = pd.Series(False, index=df.index)
        for col in schema.get("search_cols", []):
            if col in df.columns:
                text_mask |= df[col].astype("string").str.lower().str.contains(
                    search_text, na=False, regex=False
                )
        mask &= text_mask

    return df.loc[mask].copy()


def describe_filters(filters: dict, schema: dict) -> str:
    """Human-readable summary of the active filters."""
    parts = []
    date_range = filters.get("date_range")
    if date_range and len(date_range) == 2 and date_range[0] and date_range[1]:
        parts.append(f"Dates {date_range[0]} → {date_range[1]}")
    if filters.get("category_values"):
        parts.append(f"{schema.get('primary_category_col')}: {', '.join(map(str, filters['category_values']))}")
    numeric_range = filters.get("numeric_range")
    full_range = schema.get("_numeric_full_range")
    if numeric_range and full_range and tuple(numeric_range) != tuple(full_range):
        parts.append(f"{schema.get('numeric_filter_col')}: {numeric_range[0]}–{numeric_range[1]}")
    if filters.get("multi_select_values"):
        parts.append(f"{schema.get('multi_select_col')}: {', '.join(map(str, filters['multi_select_values']))}")
    if filters.get("search_text"):
        parts.append(f"Search: '{filters['search_text'].strip()}'")
    return " | ".join(parts) if parts else "No filters applied (showing full dataset)"
