"""Checks on made-up data. No network needed: python -m pytest -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import run  # noqa: E402
from src import analysis as A  # noqa: E402
from src.deals import DEALS_CSV, deal_series, load_deals  # noqa: E402

needs_real_deals = pytest.mark.skipif(not DEALS_CSV.exists(), reason="real deals.csv not present (not public yet)")
from src.fetch import CountCache, arxiv_query, fetch_counts, openalex_filter, parse_arxiv_total  # noqa: E402

MONTHS = pd.period_range("2023-01", "2026-11", freq="M")


# ---------- lead-lag ----------

def _lagged_pair(lag, seed=0):
    n = len(MONTHS)
    rng = np.random.default_rng(seed)
    base = rng.normal(size=n + lag).cumsum()
    x = pd.Series(base[lag:], index=MONTHS)                           # deals see it first
    y = pd.Series(base[:n] + rng.normal(0, 0.3, n), index=MONTHS)     # papers, `lag` months later
    return x, y


@pytest.mark.parametrize("lag", [0, 3, 6])
def test_recovers_known_lag(lag):
    x, y = _lagged_pair(lag)
    r = A.lead_lag(x, y, max_lag=12, detrend_method="diff")
    assert r.best_lag == lag and r.best_corr > 0.5


def test_papers_leading_gives_negative_lag():
    x, y = _lagged_pair(4)
    assert A.lead_lag(y, x, max_lag=12, detrend_method="diff").best_lag == -4


def test_unrelated_series_not_significant():
    rng = np.random.default_rng(1)
    x = pd.Series(rng.normal(size=len(MONTHS)), index=MONTHS)
    y = pd.Series(rng.normal(size=len(MONTHS)), index=MONTHS)
    assert A.lead_lag(x, y, max_lag=6, detrend_method="none").p_value > 0.05


def test_no_deals_gives_nan():
    r = A.lead_lag(pd.Series(0.0, index=MONTHS), pd.Series(np.arange(len(MONTHS), dtype=float), index=MONTHS))
    assert np.isnan(r.best_lag)


def test_midpoint_gap():
    x = pd.Series([0, 4, 0, 0, 0, 0], index=MONTHS[:6], dtype=float)
    y = pd.Series([0, 0, 0, 1, 1, 0], index=MONTHS[:6], dtype=float)
    assert A.midpoint_gap(x, y) == 2


# ---------- shares and four groups ----------

def test_per_10k_and_quarterly_sum():
    p = pd.Series([10, 20, 30], index=MONTHS[:3], dtype=float)
    t = pd.Series([1000, 1000, 1000], index=MONTHS[:3], dtype=float)
    assert A.per_10k(p, t).tolist() == [100, 200, 300]
    assert A.quarterly_sum(p).tolist() == [60]


def test_paper_direction():
    up = pd.Series([10.0] * 12 + [15.0] * 12, index=MONTHS[:24])
    down = pd.Series([15.0] * 12 + [10.0] * 12, index=MONTHS[:24])
    same = pd.Series([10.0] * 24, index=MONTHS[:24])
    assert A.paper_direction(up, 12, 1.2)[0] == "rising"
    assert A.paper_direction(down, 12, 1.2)[0] == "declining"
    assert A.paper_direction(same, 12, 1.2)[0] == "flat"


def test_deal_direction_needs_minimum():
    one = pd.Series([0.0] * 23 + [1.0], index=MONTHS[:24])
    three = pd.Series([0.0] * 21 + [1.0] * 3, index=MONTHS[:24])
    assert A.deal_direction(one, 12, 2)[0] == "flat"
    assert A.deal_direction(three, 12, 2)[0] == "rising"


def test_classify():
    assert A.classify("flat", "rising") == "Money before research: candidate"
    assert A.classify("rising", "rising") == "Both rising: current trend"
    assert A.classify("rising", "flat") == "Research before money: watch for deals"
    assert A.classify("declining", None) == "Papers only: declining"


# ---------- config and deals ----------

def test_config_has_14_topics_and_world_action_model():
    cfg = run.load_config()
    assert len(cfg["topics"]) == 14 and len(cfg["months"]) == 47
    assert "world action model" in cfg["topics"]["world_models"]["phrases"]


def test_deal_categories_in_config_exist_in_deals():
    known = set(load_deals()["Topic"])
    for key, t in run.load_config()["topics"].items():
        if t.get("deal_topic"):
            assert t["deal_topic"] in known, key


@needs_real_deals
def test_shared_round_counted_once():
    s = deal_series(load_deals(), "World models & generative media", list(MONTHS))
    assert s.loc[pd.Period("2023-06", "M")] == 1      # Runway round joined by both Nvidia and Google


@needs_real_deals
def test_nvidia_world_model_deals():
    s = deal_series(load_deals(), "World models & generative media", list(MONTHS), ["Nvidia"])
    assert s.sum() == 11 and s.loc[pd.Period("2026-02", "M")] == 3


# ---------- fetching (no network) ----------

def test_arxiv_query():
    q = arxiv_query(pd.Period("2024-02", "M"), ["world model"], ["cs.LG", "cs.RO"])
    assert q == ('(ti:"world model" OR abs:"world model") AND (cat:cs.LG OR cat:cs.RO) '
                 'AND submittedDate:[202402010000 TO 202402292359]')


def test_arxiv_total_parsing():
    assert parse_arxiv_total('<opensearch:totalResults xmlns:o="x">1234</opensearch:totalResults>') == 1234


def test_openalex_filter():
    f = openalex_filter(pd.Period("2025-06", "M"), ["drug discovery", "protein design"])
    assert f == ('title_and_abstract.search:"drug discovery" OR "protein design",'
                 'from_publication_date:2025-06-01,to_publication_date:2025-06-30')


def test_cache_prevents_second_fetch(tmp_path):
    c = CountCache("t", tmp_path)
    calls = []
    assert c.get_or_fetch("q", lambda: calls.append(1) or 7) == 7
    assert c.get_or_fetch("q", lambda: calls.append(1) or 99) == 7
    assert len(calls) == 1


def test_fetch_counts_with_fake_counter():
    class Fake:
        source = "arxiv"
        def month_counts(self, topic, month):
            return len(topic["phrases"]), 100
    df = fetch_counts(Fake(), {"a": {"phrases": ["x", "y"]}}, list(MONTHS[:3]))
    assert df["papers"].tolist() == [2, 2, 2] and set(df["source"]) == {"arxiv"}


# ---------- end to end ----------

def test_analyze_end_to_end(tmp_path):
    cfg = run.load_config()
    rng = np.random.default_rng(0)
    rows = [{"month": str(m), "topic": k, "source": "arxiv",
             "papers": int(50 + 3 * i + rng.integers(0, 10)), "total_papers": 20000}
            for k in cfg["topics"] for i, m in enumerate(cfg["months"])]
    processed = tmp_path / "processed"
    processed.mkdir()
    pd.DataFrame(rows).to_csv(processed / "arxiv_monthly.csv", index=False)
    out = tmp_path / "results"
    run.main(["analyze", "--processed", str(processed), "--out", str(out)])
    quads = pd.read_csv(out / "quadrants.csv")
    assert len(quads) == 14
    assert (out / "leadlag.csv").exists() and (out / "summary.md").exists()
    assert (out / "figures" / "world_models.png").exists()
    assert (out / "figures" / "overview_arxiv.png").exists()
