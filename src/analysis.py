"""Share of papers, lead-lag timing, and four-group classification.

Lead-lag compares a deal series x with a paper-share series y:
  - Cross-correlation corr(x_t, y_{t+k}) for k = -K..K, after removing a
    linear trend. A peak at k > 0 means deals lead papers by k periods.
  - p-value from a circular-shift permutation test: x is rotated by every
    possible offset (keeping its own autocorrelation but breaking any timing
    link) and we count how often a rotated x fits as well.
  - Midpoint gap: periods between the point where deals reached half their
    window total and the point where papers did. Robust when most months
    have zero deals.

Four groups compare the recent period (last N months) with the N before it:
  papers rising + deals rising       -> "Both rising: current trend"
  papers not rising + deals rising   -> "Money before research: candidate"
  papers rising + deals not rising   -> "Research before money: watch for deals"
  neither                            -> "Neither rising"

All of this is descriptive. With ~4 years of data and few deals per topic,
treat results as evidence to inspect, not proof.
"""
from dataclasses import dataclass, field
from typing import Dict, Optional

import numpy as np
import pandas as pd

QUADRANTS = {
    (True, True): "Both rising: current trend",
    (False, True): "Money before research: candidate",
    (True, False): "Research before money: watch for deals",
    (False, False): "Neither rising",
}


# ---------- shares ----------

def per_10k(papers: pd.Series, total: pd.Series) -> pd.Series:
    """Papers per 10,000 papers in the same scope."""
    return 1e4 * papers / total.replace(0, np.nan)


def quarterly_sum(s: pd.Series) -> pd.Series:
    return s.groupby(s.index.asfreq("Q")).sum()


# ---------- lead-lag ----------

def detrend(s: pd.Series, method: str = "linear") -> pd.Series:
    v = s.astype(float)
    if method == "none":
        return v
    if method == "diff":
        return v.diff().dropna()
    if method == "linear":
        t = np.arange(len(v))
        ok = v.notna().to_numpy()
        if ok.sum() < 3:
            return v * np.nan
        slope, intercept = np.polyfit(t[ok], v.to_numpy()[ok], 1)
        return v - (slope * t + intercept)
    raise ValueError("method must be 'linear', 'diff' or 'none'")


def _corr(a: np.ndarray, b: np.ndarray) -> float:
    ok = ~(np.isnan(a) | np.isnan(b))
    a, b = a[ok], b[ok]
    if len(a) < 4 or a.std() == 0 or b.std() == 0:
        return np.nan
    return float(np.corrcoef(a, b)[0, 1])


def cross_correlation(x: np.ndarray, y: np.ndarray, max_lag: int) -> Dict[int, float]:
    """corr(x_t, y_{t+k}); positive k means x leads y."""
    n = len(x)
    return {k: (_corr(x[: n - k], y[k:]) if k >= 0 else _corr(x[-k:], y[: n + k]))
            for k in range(-max_lag, max_lag + 1)}


@dataclass
class LeadLag:
    best_lag: float
    best_corr: float
    p_value: float
    n_periods: int
    corrs: Dict[int, float] = field(repr=False, default_factory=dict)


def lead_lag(x: pd.Series, y: pd.Series, max_lag: int = 12, detrend_method: str = "linear") -> LeadLag:
    df = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
    a = detrend(df["x"], detrend_method).to_numpy()
    b = detrend(df["y"], detrend_method).to_numpy()
    n = len(a)
    max_lag = min(max_lag, max(n // 3, 1))
    corrs = cross_correlation(a, b, max_lag)
    valid = {k: c for k, c in corrs.items() if not np.isnan(c)}
    if not valid:
        return LeadLag(np.nan, np.nan, np.nan, n, corrs)
    best_k = max(valid, key=lambda k: abs(valid[k]))
    best_c = valid[best_k]
    null = []
    for s in range(1, n):
        vals = [abs(c) for c in cross_correlation(np.roll(a, s), b, max_lag).values() if not np.isnan(c)]
        if vals:
            null.append(max(vals))
    p = (1 + sum(v >= abs(best_c) for v in null)) / (1 + len(null)) if null else np.nan
    return LeadLag(best_k, best_c, p, n, corrs)


def midpoint_gap(x: pd.Series, y: pd.Series) -> Optional[int]:
    """Periods from x's half-way point to y's (positive: x got there first)."""
    def mid(s):
        total = s.sum()
        return None if total <= 0 else s.index[np.argmax(s.cumsum().to_numpy() >= total / 2)]
    mx, my = mid(x), mid(y)
    return None if mx is None or my is None else (my - mx).n


def describe_lag(lag, p, unit: str) -> str:
    if pd.isna(lag):
        return "not enough data"
    lag = int(lag)
    caveat = "" if p < 0.1 else " (weak: could be chance)"
    if lag > 0:
        return f"deals lead papers by {lag} {unit}{caveat}"
    if lag < 0:
        return f"papers lead deals by {-lag} {unit}{caveat}"
    return f"move together{caveat}"


# ---------- four groups ----------

def recent_vs_previous(s: pd.Series, recent: int, how: str = "mean"):
    """(previous, recent) aggregates over the last `recent` periods and the `recent` before."""
    prev_part, rec_part = s.iloc[-2 * recent:-recent], s.iloc[-recent:]
    agg = (lambda v: v.mean()) if how == "mean" else (lambda v: v.sum())
    return float(agg(prev_part)), float(agg(rec_part))


def paper_direction(share: pd.Series, recent: int, rising_ratio: float):
    prev, rec = recent_vs_previous(share, recent, "mean")
    if not prev or np.isnan(prev):
        return "unknown", np.nan
    ratio = rec / prev
    if ratio >= rising_ratio:
        return "rising", ratio
    if ratio <= 1 / rising_ratio:
        return "declining", ratio
    return "flat", ratio


def deal_direction(deals: pd.Series, recent: int, min_recent: int):
    prev, rec = recent_vs_previous(deals, recent, "sum")
    if rec >= min_recent and rec > prev:
        direction = "rising"
    elif rec < prev:
        direction = "falling"
    else:
        direction = "flat"
    return direction, int(prev), int(rec)


def classify(paper_dir: str, deal_dir: Optional[str]) -> str:
    if deal_dir is None:
        return f"Papers only: {paper_dir}"
    return QUADRANTS[(paper_dir == "rising", deal_dir == "rising")]
