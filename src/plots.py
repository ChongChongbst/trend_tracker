"""Charts: one timeline per topic, plus an overview of all topics."""
from pathlib import Path
from typing import Dict

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEAL_COLOR = "#9aa5b1"
SOURCE_COLORS = {"arxiv": "#2a6fdb", "openalex": "#d97706"}


def topic_timeline(label: str, deals_q: pd.Series, shares_q: Dict[str, pd.Series], out: Path, subtitle: str = ""):
    """Bars: deals per quarter. Lines: papers per 10k, one per source."""
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = [str(p) for p in deals_q.index]
    if deals_q.sum() > 0:
        ax.bar(x, deals_q.values, color=DEAL_COLOR, label="Deals per quarter")
    ax.set_ylabel("Deals per quarter")
    ax.tick_params(axis="x", rotation=45)
    ax2 = ax.twinx()
    for src, s in shares_q.items():
        ax2.plot(x, s.reindex(deals_q.index).values, marker="o", ms=3, lw=1.8,
                 color=SOURCE_COLORS.get(src, "black"), label=f"{src}: papers per 10k")
    ax2.set_ylabel("Papers per 10,000")
    for a in (ax, ax2):
        a.spines["top"].set_visible(False)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left", fontsize=8)
    ax.set_title(label + (f"\n{subtitle}" if subtitle else ""), fontsize=10, loc="left")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def quadrant_overview(table: pd.DataFrame, out: Path, rising_ratio: float):
    """x: change in paper share (recent / previous). y: change in deals (recent - previous)."""
    t = table.dropna(subset=["paper_ratio"])
    fig, ax = plt.subplots(figsize=(8, 5.5))
    has_deals = t["deals_recent"].notna()
    y = (t["deals_recent"] - t["deals_previous"]).where(has_deals, 0)
    ax.scatter(t.loc[has_deals, "paper_ratio"], y[has_deals], color="#2a6fdb", zorder=3, label="Has deal category")
    ax.scatter(t.loc[~has_deals, "paper_ratio"], y[~has_deals], facecolors="none", edgecolors="#6b7280",
               zorder=3, label="Papers only (plotted at 0)")
    # Several topics share a deal category (same y), so stagger their labels.
    seen = {}
    for (_, r), yy in zip(t.iterrows(), y):
        k = seen.get(yy, 0)
        seen[yy] = k + 1
        ax.annotate(r["label"], (r["paper_ratio"], yy), textcoords="offset points",
                    xytext=(5, 4 - 10 * k), fontsize=7)
    ax.axvline(1.0, color="#9ca3af", lw=0.8)
    ax.axvline(rising_ratio, color="#9ca3af", lw=0.8, ls="--")
    ax.axhline(0, color="#9ca3af", lw=0.8)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.1f"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.FormatStrFormatter("%.1f"))
    ax.set_xlabel("Paper share, recent / previous period (log scale; dashed = 'rising' threshold)")
    ax.set_ylabel("Deals, recent minus previous period")
    ax.set_title("Where each topic sits: research change vs. money change", fontsize=10, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
