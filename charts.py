"""Matplotlib / Seaborn chart functions for the dashboard.

Every function receives the *filtered* DataFrame, uses the same visual theme,
and returns a Figure ready for st.pyplot() or saving in the EDA notebook.
Column arguments are optional so the charts also work on other datasets.
"""

from __future__ import annotations

import matplotlib
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

matplotlib.use("Agg")  # safe for both Streamlit and headless notebook execution

PALETTE = ["#144552", "#1f7a8c", "#e76f51", "#f4a261", "#2a9d8f", "#6d597a", "#457b9d", "#bc4749"]
SEVERITY_COLORS = {"Fatal": "#bc4749", "Injury": "#e76f51", "Property Damage Only": "#457b9d"}

sns.set_theme(style="whitegrid", context="notebook", palette=PALETTE)
plt.rcParams.update({
    "figure.facecolor": "#f8fafc",
    "axes.facecolor": "#ffffff",
    "axes.edgecolor": "#d6dee6",
    "axes.titleweight": "bold",
    "axes.titlepad": 12,
    "axes.titlesize": 13,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "figure.dpi": 110,
    "savefig.dpi": 110,
})

HEATMAP_CANDIDATES = (
    "total_injured", "total_killed", "total_casualties",
    "number_of_pedestrians_injured", "number_of_cyclist_injured",
    "number_of_motorist_injured", "hour", "is_weekend", "year",
    "latitude", "longitude",
)


def _label(column: str) -> str:
    return str(column).replace("_", " ").title()


def _resolve(df: pd.DataFrame, candidates: tuple[str, ...] | list[str], role: str = "number") -> str | None:
    for col in candidates:
        if col in df.columns:
            return col
    if role == "number":
        numeric = [c for c in df.select_dtypes(include="number").columns if df[c].nunique() > 1]
        return numeric[0] if numeric else None
    categorical = [c for c in df.select_dtypes(include=["object", "string"]).columns if df[c].nunique() > 1]
    return categorical[0] if categorical else None


def _sample(df: pd.DataFrame, n: int, random_state: int = 42) -> pd.DataFrame:
    return df.sample(n=min(n, len(df)), random_state=random_state) if len(df) > n else df


def _empty_figure(message: str = "No data available for the current filters"):
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=11, color="#52606d")
    ax.set_axis_off()
    fig.tight_layout()
    return fig


def _finish(fig: plt.Figure) -> plt.Figure:
    fig.tight_layout()
    return fig


# ---------------------------------------------------------------------------
# 1. Pie Chart - distribution of a categorical column
# ---------------------------------------------------------------------------
def pie_chart(df: pd.DataFrame, column: str | None = None, top_n: int = 6, title: str | None = None) -> plt.Figure:
    column = column or _resolve(df, ("borough", "category", "region", "country", "severity"), "category")
    if not column or df.empty:
        return _empty_figure()
    counts = df[column].dropna().value_counts()
    if counts.empty:
        return _empty_figure()
    if len(counts) > top_n:
        counts = pd.concat([counts.iloc[:top_n - 1], pd.Series({"Other": counts.iloc[top_n - 1:].sum()})])

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    wedges, _, autotexts = ax.pie(
        counts.values,
        autopct="%1.1f%%",
        startangle=140,
        colors=PALETTE[:len(counts)],
        wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        textprops={"fontsize": 9, "color": "#1b2631"},
        pctdistance=0.78,
    )
    for text in autotexts:
        text.set_fontweight("bold")
    ax.legend(wedges, counts.index.tolist(), loc="center left", bbox_to_anchor=(0.98, 0.5), frameon=False)
    ax.set_title(title or f"Distribution of Records by {_label(column)}")
    ax.set_aspect("equal")
    return _finish(fig)


# ---------------------------------------------------------------------------
# 2. Histogram - frequency distribution of a numerical column
# ---------------------------------------------------------------------------
def histogram_chart(df: pd.DataFrame, column: str | None = None, bins: int = 35, title: str | None = None) -> plt.Figure:
    column = column or _resolve(df, ("total_injured", "number_of_persons_injured", "total_casualties"))
    if not column or df.empty:
        return _empty_figure()
    values = pd.to_numeric(df[column], errors="coerce").dropna()
    if values.empty:
        return _empty_figure()
    upper = float(values.quantile(0.995))
    lower = float(values.quantile(0.005))
    if upper > lower:
        values = values.clip(lower, upper)
    actual_bins = min(bins, max(8, int(values.nunique())))

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    sns.histplot(values, bins=actual_bins, kde=values.nunique() > 3, color=PALETTE[1], edgecolor="white", ax=ax)
    mean, median = float(values.mean()), float(values.median())
    ax.axvline(mean, color=PALETTE[2], linestyle="--", linewidth=1.8, label=f"Mean: {mean:.2f}")
    ax.axvline(median, color=PALETTE[5], linestyle=":", linewidth=2.0, label=f"Median: {median:.2f}")
    ax.set_title(title or f"Frequency Distribution of {_label(column)}")
    ax.set_xlabel(_label(column) + (" (clipped at 99.5th percentile)" if upper != float(values.max()) else ""))
    ax.set_ylabel("Number of Records")
    ax.legend(frameon=True, facecolor="white", framealpha=0.9)
    return _finish(fig)


# ---------------------------------------------------------------------------
# 3. Line Chart - trend over time
# ---------------------------------------------------------------------------
def line_chart(df: pd.DataFrame, date_col: str | None = None, title: str | None = None) -> plt.Figure:
    date_col = date_col or ("date" if "date" in df.columns else _resolve(df, ("crash_date", "datetime", "date")))
    if not date_col or df.empty:
        return _empty_figure()
    temp = df[[date_col]].copy()
    temp[date_col] = pd.to_datetime(temp[date_col], errors="coerce")
    temp = temp.dropna(subset=[date_col])
    if temp.empty:
        return _empty_figure()
    freq = "MS" if temp[date_col].nunique() > 45 else "D"
    grouped = temp.set_index(date_col).resample(freq).size()
    if len(grouped) < 2:
        return _empty_figure("Not enough time periods for a trend line")
    rolling = grouped.rolling(3, min_periods=1).mean()

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.plot(grouped.index, grouped.values, color=PALETTE[1], linewidth=1.6, alpha=0.75, label="Records")
    ax.plot(rolling.index, rolling.values, color=PALETTE[0], linewidth=2.4, label="3-period moving average")
    ax.set_title(title or "Trend of Records Over Time")
    ax.set_xlabel("Month" if freq == "MS" else "Date")
    ax.set_ylabel("Number of Records")

    injury_col = _resolve(df, ("total_injured", "number_of_persons_injured"))
    if injury_col:
        injury_index = pd.to_datetime(df[date_col], errors="coerce")
        injuries = pd.to_numeric(df[injury_col], errors="coerce").copy()
        injuries.index = injury_index
        injuries = injuries[injury_index.notna().to_numpy()].resample(freq).sum()
        ax2 = ax.twinx()
        ax2.plot(injuries.index, injuries.values, color=PALETTE[2], linewidth=1.5, alpha=0.8, label="Persons injured")
        ax2.set_ylabel("Persons Injured", color=PALETTE[2])
        ax2.tick_params(axis="y", colors=PALETTE[2])
        ax2.set_ylim(bottom=0)
        lines1, labels1 = ax.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax.legend(lines1 + lines2, labels1 + labels2, loc="upper left", frameon=True, facecolor="white", framealpha=0.9)
    else:
        ax.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.9)

    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y" if freq == "MS" else "%d %b"))
    fig.autofmt_xdate(rotation=35)
    ax.set_ylim(bottom=0)
    return _finish(fig)


# ---------------------------------------------------------------------------
# 4. Scatter Plot - relationship between two numerical variables
# ---------------------------------------------------------------------------
def scatter_chart(df: pd.DataFrame, x_col: str | None = None, y_col: str | None = None, title: str | None = None) -> plt.Figure:
    numeric = [c for c in df.select_dtypes(include="number").columns if df[c].nunique() > 1]
    x_col = x_col or ("hour" if "hour" in numeric else (numeric[0] if numeric else None))
    y_col = y_col or ("total_injured" if "total_injured" in numeric else (numeric[1] if len(numeric) > 1 else None))
    if not x_col or not y_col or df.empty:
        return _empty_figure()
    sample = _sample(df[[x_col, y_col]].dropna(), 3500).copy()
    if sample.empty:
        return _empty_figure()

    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    rng = np.random.default_rng(42)
    if x_col == "hour":
        sample[x_col] = sample[x_col] + rng.uniform(-0.25, 0.25, size=len(sample))
    sns.scatterplot(data=sample, x=x_col, y=y_col, color=PALETTE[1], alpha=0.35, s=22, linewidth=0, label="Records", ax=ax)
    if sample[x_col].nunique() > 3 and sample[y_col].nunique() > 3 and len(sample) > 20:
        try:
            sns.regplot(
                data=sample, x=x_col, y=y_col, scatter=False, lowess=True,
                line_kws={"color": PALETTE[2], "linewidth": 2.2}, label="LOWESS trend", ax=ax,
            )
        except Exception:
            pass
    ax.set_title(title or f"Relationship: {_label(y_col)} vs {_label(x_col)}")
    ax.set_xlabel(_label(x_col))
    ax.set_ylabel(_label(y_col))
    ax.legend(frameon=True, facecolor="white", framealpha=0.9)
    return _finish(fig)


# ---------------------------------------------------------------------------
# 5. Box Plot - spread, median and outliers
# ---------------------------------------------------------------------------
def box_chart(df: pd.DataFrame, x_col: str | None = None, y_col: str | None = None, title: str | None = None) -> plt.Figure:
    x_col = x_col or _resolve(df, ("borough", "severity", "category", "region"), "category")
    y_col = y_col or _resolve(df, ("total_injured", "number_of_persons_injured"))
    if not x_col or not y_col or df.empty:
        return _empty_figure()
    order = df[x_col].dropna().value_counts().head(8).index.tolist()
    subset = df.loc[df[x_col].isin(order), [x_col, y_col]].dropna()
    if subset.empty:
        return _empty_figure()

    fig, ax = plt.subplots(figsize=(8, 4.6))
    sns.boxplot(
        data=subset, x=x_col, y=y_col, order=order, hue=x_col, legend=False,
        palette=PALETTE[:len(order)], linewidth=0.9, fliersize=2.2, ax=ax,
    )
    ax.set_title(title or f"{_label(y_col)} Spread by {_label(x_col)}")
    ax.set_xlabel(_label(x_col))
    ax.set_ylabel(_label(y_col))
    ax.tick_params(axis="x", rotation=20 if max(len(str(v)) for v in order) > 10 else 0)
    return _finish(fig)


# ---------------------------------------------------------------------------
# 6. Heatmap - correlation matrix of numeric features
# ---------------------------------------------------------------------------
def heatmap_chart(df: pd.DataFrame, columns: list[str] | None = None, title: str | None = None) -> plt.Figure:
    if columns is None:
        columns = [c for c in HEATMAP_CANDIDATES if c in df.columns]
        if len(columns) < 3:
            columns = [c for c in df.select_dtypes(include="number").columns if df[c].nunique() > 1][:10]
    columns = [c for c in columns if c in df.columns and pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique() > 1]
    if len(columns) < 2 or df.empty:
        return _empty_figure()
    corr = df[columns].corr()
    fig, ax = plt.subplots(figsize=(8, 5.6))
    sns.heatmap(
        corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, vmin=-1, vmax=1,
        linewidths=0.5, annot_kws={"size": 8}, cbar_kws={"shrink": 0.8}, ax=ax,
    )
    ax.set_title(title or "Correlation Matrix of Numeric Features")
    return _finish(fig)


# ---------------------------------------------------------------------------
# 7. Area Chart - cumulative trend over time
# ---------------------------------------------------------------------------
def area_chart(df: pd.DataFrame, group_col: str | None = None, date_col: str | None = None, title: str | None = None) -> plt.Figure:
    date_col = date_col or ("date" if "date" in df.columns else _resolve(df, ("crash_date", "datetime", "date")))
    group_col = group_col or ("severity" if "severity" in df.columns else _resolve(df, ("borough", "category", "region"), "category"))
    if not date_col or not group_col or df.empty:
        return _empty_figure()
    temp = df[[date_col, group_col]].copy()
    temp[date_col] = pd.to_datetime(temp[date_col], errors="coerce")
    temp = temp.dropna(subset=[date_col, group_col])
    if temp.empty:
        return _empty_figure()
    pivot = temp.set_index(date_col).groupby([pd.Grouper(freq="MS"), group_col]).size().unstack(fill_value=0)
    if pivot.empty:
        return _empty_figure()
    cumulative = pivot.cumsum()
    order = pivot.sum().sort_values(ascending=False).index.tolist()
    cumulative = cumulative[order]

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.stackplot(cumulative.index, *[cumulative[c].values for c in order], labels=order,
                 colors=PALETTE[:len(order)], alpha=0.88)
    ax.set_title(title or f"Cumulative Records Over Time by {_label(group_col)}")
    ax.set_xlabel("Month")
    ax.set_ylabel("Cumulative Records")
    ax.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.9)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    fig.autofmt_xdate(rotation=35)
    return _finish(fig)


# ---------------------------------------------------------------------------
# 8. Count Plot - counts of categorical values
# ---------------------------------------------------------------------------
def count_chart(df: pd.DataFrame, column: str | None = None, top_n: int = 10, title: str | None = None) -> plt.Figure:
    column = column or _resolve(df, ("primary_contributing_factor", "borough", "category", "severity"), "category")
    if not column or df.empty:
        return _empty_figure()
    counts = df[column].dropna().value_counts().head(top_n).sort_values()
    if counts.empty:
        return _empty_figure()

    fig, ax = plt.subplots(figsize=(8, 4.8))
    colors = [PALETTE[i % len(PALETTE)] for i in range(len(counts))]
    bars = sns.barplot(x=counts.values, y=counts.index.tolist(), palette=colors, hue=counts.index.tolist(),
                       legend=False, ax=ax, orient="h")
    for container in bars.containers:
        ax.bar_label(container, fmt="%d", padding=4, fontsize=8)
    ax.set_title(title or f"Top {len(counts)} {_label(column)} Values")
    ax.set_xlabel("Number of Records")
    ax.set_ylabel("")
    ax.set_xlim(right=float(counts.max()) * 1.12)
    return _finish(fig)


# ---------------------------------------------------------------------------
# 9. Violin Plot - distribution and probability density
# ---------------------------------------------------------------------------
def violin_chart(df: pd.DataFrame, x_col: str | None = None, y_col: str | None = None, title: str | None = None) -> plt.Figure:
    x_col = x_col or ("severity" if "severity" in df.columns else _resolve(df, ("borough", "category", "region"), "category"))
    y_col = y_col or ("hour" if "hour" in df.columns else _resolve(df, ("total_injured", "number_of_persons_injured")))
    if not x_col or not y_col or df.empty:
        return _empty_figure()
    order = df[x_col].dropna().value_counts().head(5).index.tolist()
    subset = df.loc[df[x_col].isin(order), [x_col, y_col]].dropna()
    if subset.empty or subset[y_col].nunique() < 2:
        return _empty_figure()

    fig, ax = plt.subplots(figsize=(8, 4.6))
    palette = {k: SEVERITY_COLORS.get(k, PALETTE[i % len(PALETTE)]) for i, k in enumerate(order)}
    sns.violinplot(data=subset, x=x_col, y=y_col, order=order, hue=x_col, legend=False,
                   palette=palette, inner="quartile", cut=0, linewidth=1.0, ax=ax)
    ax.set_title(title or f"{_label(y_col)} Density by {_label(x_col)}")
    ax.set_xlabel(_label(x_col))
    ax.set_ylabel(_label(y_col))
    return _finish(fig)


# ---------------------------------------------------------------------------
# Bonus 1. Bubble Chart - geographic scatter sized by casualties
# ---------------------------------------------------------------------------
def bubble_chart(df: pd.DataFrame, title: str | None = None) -> plt.Figure:
    if not {"latitude", "longitude", "total_casualties", "severity"}.issubset(df.columns) or df.empty:
        return _empty_figure("Geographic columns (latitude / longitude) are not available in this dataset")
    sample = _sample(df.dropna(subset=["latitude", "longitude"]), 4000)
    if sample.empty:
        return _empty_figure()

    fig, ax = plt.subplots(figsize=(8, 5.2))
    sns.scatterplot(
        data=sample, x="longitude", y="latitude",
        size="total_casualties", sizes=(12, 200),
        hue="severity", palette=SEVERITY_COLORS,
        alpha=0.6, edgecolor="white", linewidth=0.35, ax=ax,
    )
    ax.set_title(title or "Geographic Bubble Map: Crash Locations Sized by Casualties")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_aspect(1.25)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=True, facecolor="white", framealpha=0.9)
    return _finish(fig)


# ---------------------------------------------------------------------------
# Bonus 2. Pair Plot - optional, computed on a small sample
# ---------------------------------------------------------------------------
def pair_plot(df: pd.DataFrame, columns: list[str] | None = None) -> plt.Figure:
    preferred = ["total_injured", "total_killed", "hour", "latitude"]
    columns = columns or [c for c in preferred if c in df.columns]
    if len(columns) < 2:
        columns = [c for c in df.select_dtypes(include="number").columns if df[c].nunique() > 1][:4]
    if len(columns) < 2 or df.empty:
        return _empty_figure()
    hue = "severity" if "severity" in df.columns else None
    sample = _sample(df[columns + ([hue] if hue else [])], 180)
    grid = sns.pairplot(
        sample, vars=columns, hue=hue, corner=True, diag_kind="hist",
        palette=SEVERITY_COLORS if hue else PALETTE,
        plot_kws={"alpha": 0.65, "s": 16, "edgecolor": "none"},
    )
    grid.fig.suptitle("Pair Plot of Selected Numeric Features (sample of 180 records)", y=1.02, fontweight="bold")
    return grid.fig


ALL_CHART_FUNCTIONS = (
    pie_chart, histogram_chart, line_chart, scatter_chart, box_chart,
    heatmap_chart, area_chart, count_chart, violin_chart, bubble_chart, pair_plot,
)
