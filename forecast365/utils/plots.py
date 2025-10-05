"""Generación de visualizaciones para el pronóstico."""

from __future__ import annotations

from calendar import month_abbr
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from forecast365 import config


sns.set_style("whitegrid")


def plot_probability_line(df: pd.DataFrame, path) -> None:
    plt.figure(figsize=(14, 4))
    plt.plot(df["date"], df["prob_lluvia"], label="Prob. lluvia", color="#1f77b4")
    plt.axhline(0.5, color="gray", linestyle="--", linewidth=1, label="Umbral 0.5")
    plt.fill_between(df["date"], 0, df["prob_lluvia"], color="#1f77b4", alpha=0.2)
    plt.ylabel("Probabilidad")
    plt.xlabel("Fecha")
    plt.title("Probabilidad de lluvia 365 días")
    plt.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def plot_calendar_heatmap(df: pd.DataFrame, path) -> None:
    calendar_df = df.copy()
    calendar_df["month"] = calendar_df["date"].dt.month
    calendar_df["day"] = calendar_df["date"].dt.day
    calendar_df["year"] = calendar_df["date"].dt.year

    years = sorted(calendar_df["year"].unique())
    fig, axes = plt.subplots(
        1,
        len(years),
        figsize=(5 * len(years), 6),
        sharey=True,
    )
    if len(years) == 1:
        axes = [axes]

    for ax, year in zip(axes, years):
        year_df = calendar_df[calendar_df["year"] == year]
        pivot = year_df.pivot_table(
            index="day",
            columns="month",
            values="prob_lluvia",
            aggfunc="mean",
        )
        pivot = pivot.reindex(index=range(1, 32), columns=range(1, 13))
        sns.heatmap(
            pivot,
            cmap="Blues",
            cbar_kws={"label": "Probabilidad"} if ax is axes[-1] else None,
            linewidths=0.3,
            ax=ax,
        )
        ax.set_title(f"Prob. lluvia {year}")
        ax.set_xlabel("Mes")
        ax.set_xticklabels([month_abbr[m] for m in range(1, 13)], rotation=45, ha="right")
        ax.set_ylabel("Día del mes")
        ax.set_yticks(range(1, 32, 2))

    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()
