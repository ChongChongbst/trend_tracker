"""trend_tracker: does money from compute vendors come before research attention?

Usage:
  python run.py fetch                          # paper counts from arXiv and OpenAlex
  python run.py fetch --source arxiv           # arXiv only
  python run.py fetch --topics world_models    # one topic, for a quick test
  python run.py analyze                        # compare with deals, write results/
  python run.py analyze --investors Nvidia     # Nvidia deals only
  python run.py --help
"""
import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src import analysis as A  # noqa: E402
from src.deals import DEALS_CSV, deal_series, load_deals  # noqa: E402
from src.fetch import ArxivCounter, OpenAlexCounter, fetch_counts  # noqa: E402
from src.plots import quadrant_overview, topic_timeline  # noqa: E402

CONFIG = ROOT / "config.yaml"
PROCESSED = ROOT / "data" / "processed"
RESULTS = ROOT / "results"


def load_config(path=CONFIG) -> dict:
    cfg = yaml.safe_load(Path(path).read_text())
    for key, t in cfg["topics"].items():
        if not t.get("phrases"):
            raise ValueError(f"Topic '{key}' needs at least one phrase")
        t.setdefault("label", key)
    cfg["months"] = list(pd.period_range(cfg["window"]["start"], cfg["window"]["end"], freq="M"))
    return cfg


def select_topics(cfg: dict, keys) -> dict:
    if not keys:
        return cfg["topics"]
    unknown = set(keys) - set(cfg["topics"])
    if unknown:
        sys.exit(f"Unknown topics: {', '.join(sorted(unknown))}. Known: {', '.join(cfg['topics'])}")
    return {k: cfg["topics"][k] for k in keys}


# --------------------------------------------------------------------------- #
# fetch
# --------------------------------------------------------------------------- #

def cmd_fetch(args):
    cfg = load_config(args.config)
    topics = select_topics(cfg, args.topics)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    sources = ["arxiv", "openalex"] if args.source == "both" else [args.source]
    for src in sources:
        counter = ArxivCounter() if src == "arxiv" else OpenAlexCounter(email=args.email)

        def progress(done, total, topic, month, src=src):
            print(f"\r[{src}] {done}/{total}  {topic:<26} {month}", end="", flush=True)

        new = fetch_counts(counter, topics, cfg["months"], progress)
        path = PROCESSED / f"{src}_monthly.csv"
        if path.exists() and args.topics:        # keep other topics already fetched
            old = pd.read_csv(path)
            new = pd.concat([old[~old["topic"].isin(topics)], new], ignore_index=True)
        new.to_csv(path, index=False)
        print(f"\nSaved {len(new)} rows to {path.relative_to(ROOT)}")


# --------------------------------------------------------------------------- #
# analyze
# --------------------------------------------------------------------------- #

def load_processed(directory: Path) -> dict:
    out = {}
    for src in ("arxiv", "openalex"):
        p = directory / f"{src}_monthly.csv"
        if p.exists():
            df = pd.read_csv(p)
            df["month"] = pd.PeriodIndex(df["month"], freq="M")
            out[src] = df
    return out


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        rows.append("| " + " | ".join("" if pd.isna(r[c]) else str(r[c]) for c in cols) + " |")
    return "\n".join(rows)


def cmd_analyze(args):
    cfg = load_config(args.config)
    settings = cfg["analysis"]
    months = cfg["months"]
    idx = pd.PeriodIndex(months, freq="M")
    papers = load_processed(Path(args.processed))
    if not papers:
        sys.exit("No paper counts found. Run `python run.py fetch` first.")
    deals = load_deals(args.deals)
    out = Path(args.out)
    (out / "figures").mkdir(parents=True, exist_ok=True)

    lag_rows, quad_rows = [], []
    for key, topic in cfg["topics"].items():
        deal_topic = topic.get("deal_topic")
        d_m = deal_series(deals, deal_topic, months, args.investors) if deal_topic else pd.Series(0.0, index=idx)
        shares_q = {}

        for src, df in papers.items():
            t = df[df["topic"] == key].set_index("month").reindex(idx)
            if t["papers"].isna().all():
                continue
            share_m = A.per_10k(t["papers"], t["total_papers"])
            share_q = A.per_10k(A.quarterly_sum(t["papers"]), A.quarterly_sum(t["total_papers"]))
            shares_q[src] = share_q

            # four groups
            p_dir, ratio = A.paper_direction(share_m, settings["recent_months"], settings["rising_ratio"])
            if deal_topic:
                d_dir, d_prev, d_rec = A.deal_direction(d_m, settings["recent_months"], settings["min_recent_deals"])
            else:
                d_dir, d_prev, d_rec = None, None, None
            quad_rows.append({
                "topic": key, "label": topic["label"], "source": src,
                "share_previous": round(A.recent_vs_previous(share_m, settings["recent_months"])[0], 1),
                "share_recent": round(A.recent_vs_previous(share_m, settings["recent_months"])[1], 1),
                "paper_ratio": round(ratio, 2) if pd.notna(ratio) else None,
                "papers": p_dir, "deal_category": deal_topic,
                "deals_previous": d_prev, "deals_recent": d_rec, "deals": d_dir,
                "group": A.classify(p_dir, d_dir),
            })

            # lead-lag
            if not deal_topic or d_m.sum() == 0:
                continue
            for freq, x, y, max_lag, unit in (
                    ("monthly", d_m, share_m, settings["max_lag_months"], "months"),
                    ("quarterly", A.quarterly_sum(d_m), share_q, max(settings["max_lag_months"] // 3, 1), "quarters")):
                r = A.lead_lag(x, y, max_lag=max_lag, detrend_method=args.detrend)
                lag_rows.append({
                    "topic": key, "source": src, "frequency": freq, "deals": int(x.sum()),
                    "best_lag": r.best_lag,
                    "corr": round(r.best_corr, 3) if pd.notna(r.best_corr) else None,
                    "p_value": round(r.p_value, 3) if pd.notna(r.p_value) else None,
                    "midpoint_gap": A.midpoint_gap(x, y),
                    "reading": A.describe_lag(r.best_lag, r.p_value, unit),
                })

        subtitle = f"deal category: {deal_topic}" if deal_topic else "no deal category (papers only)"
        topic_timeline(topic["label"], A.quarterly_sum(d_m), shares_q, out / "figures" / f"{key}.png", subtitle)

    quads = pd.DataFrame(quad_rows)
    lags = pd.DataFrame(lag_rows)
    quads.to_csv(out / "quadrants.csv", index=False)
    lags.to_csv(out / "leadlag.csv", index=False)
    for src in quads["source"].unique() if len(quads) else []:
        quadrant_overview(quads[quads["source"] == src], out / "figures" / f"overview_{src}.png",
                          settings["rising_ratio"])

    n = settings["recent_months"]
    lines = [
        "# trend_tracker results", "",
        f"Window {cfg['window']['start']} to {cfg['window']['end']}. Investors: "
        f"{', '.join(args.investors) if args.investors else 'all'}. Detrending: {args.detrend}.", "",
        f"## Four groups (last {n} months vs the {n} before)", "",
        "Shares are papers per 10,000. 'Money before research' topics are the candidates for a next trend.", "",
        md_table(quads[["label", "source", "share_previous", "share_recent", "papers", "deals_previous",
                        "deals_recent", "group"]]) if len(quads) else "No data.", "",
        "## Lead-lag (does money come first?)", "",
        "Positive lag = deals first. p < 0.1 is worth a look. midpoint_gap: positive = deals reached "
        "their half-way point first.", "",
        md_table(lags) if len(lags) else "No topic had both deals and paper counts.",
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nTables and figures written to {out}/")


# --------------------------------------------------------------------------- #

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(CONFIG))
    sub = ap.add_subparsers(dest="command", required=True)

    f = sub.add_parser("fetch", help="Download monthly paper counts")
    f.add_argument("--source", choices=["arxiv", "openalex", "both"], default="both")
    f.add_argument("--email", help="Your email for OpenAlex (also set OPENALEX_API_KEY)")
    f.add_argument("--topics", nargs="*", help="Only these topic keys (default: all)")
    f.set_defaults(func=cmd_fetch)

    a = sub.add_parser("analyze", help="Compare paper shares with deals")
    a.add_argument("--investors", nargs="*", help="e.g. Nvidia Google (default: all)")
    a.add_argument("--detrend", choices=["linear", "diff", "none"], default="linear")
    a.add_argument("--processed", default=str(PROCESSED), help=argparse.SUPPRESS)
    a.add_argument("--deals", default=str(DEALS_CSV), help=argparse.SUPPRESS)
    a.add_argument("--out", default=str(RESULTS), help=argparse.SUPPRESS)
    a.set_defaults(func=cmd_analyze)

    args = ap.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
