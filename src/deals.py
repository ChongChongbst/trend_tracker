"""Deal list (data/raw/deals.csv) -> deals per topic per month."""
from pathlib import Path
from typing import List, Optional

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEALS_CSV = ROOT / "data" / "raw" / "deals.csv"
SAMPLE_CSV = ROOT / "data" / "raw" / "deals_sample.csv"  # made-up rows, used when deals.csv is absent


def load_deals(path=DEALS_CSV) -> pd.DataFrame:
    path = Path(path)
    if not path.exists() and path == DEALS_CSV:
        print(f"WARNING: {DEALS_CSV.name} not found; using made-up {SAMPLE_CSV.name}. "
              "Results will not mean anything.")
        path = SAMPLE_CSV
    df = pd.read_csv(path)
    df["month"] = pd.PeriodIndex(df["Date"], freq="M")
    df["usd_m"] = pd.to_numeric(df["Round size ($M, whole round)"], errors="coerce")
    return df


def deal_series(deals: pd.DataFrame, deal_topic: str, months: List[pd.Period],
                investors: Optional[List[str]] = None) -> pd.Series:
    """Number of deals per month for one deal category, zeros where none.

    A round joined by both Nvidia and Google appears twice in the CSV
    (one row per investor); it is counted once here.
    """
    d = deals[deals["Topic"] == deal_topic]
    if investors:
        d = d[d["Investor"].isin(investors)]
    d = d.drop_duplicates(subset=["Company", "Date", "Round"])
    idx = pd.PeriodIndex(months, freq="M")
    return d.groupby("month").size().reindex(idx, fill_value=0).astype(float)
