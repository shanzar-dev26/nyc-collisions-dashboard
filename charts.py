import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

sns.set_theme(style="whitegrid")


def plot_trends(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    if "Year" in df.columns:
        for col, label in [
            ("Fatal_Accidents", "Fatal Accidents"),
            ("Non_Fatal_Accidents", "Non-Fatal / Non-Accidents"),
        ]:
            if col in df.columns:
                ax.plot(df["Year"], df[col], marker="o", label=label)
        ax.set_title("Pakistan Traffic Accidents Trend (Annual)")
        ax.set_xlabel("Year")
        ax.set_ylabel("Count")
        ax.legend()
    plt.tight_layout()
    return fig


def plot_casualties(df: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    if "Year" in df.columns:
        melted_cols = [c for c in ["Killed", "Injured"] if c in df.columns]
        if melted_cols:
            melted = df.melt(
                id_vars="Year",
                value_vars=melted_cols,
                var_name="Category",
                value_name="Persons",
            )
            sns.barplot(data=melted, x="Year", y="Persons", hue="Category", ax=ax)
            ax.set_title("Killed vs Injured Persons by Year")
            plt.xticks(rotation=45)
    plt.tight_layout()
    return fig
