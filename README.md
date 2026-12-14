# trend_tracker

For each AI topic, compare **when compute vendors invest** (Nvidia and Google
deals) with **when research attention grows** (share of arXiv and OpenAlex
papers). The goal: test whether money leads research, and flag topics where
money has arrived but research hasn't yet.

## Setup

With conda (recommended):

```bash
cd trend_tracker
conda env create -f environment.yml
conda activate trend_tracker
python -m pytest -q                                   # 21 checks, no network needed
```

After editing `environment.yml`, update with `conda env update -f environment.yml --prune`.

Without conda: `pip install -r requirements.txt` in any Python 3.10+ environment.
Keep `environment.yml` and `requirements.txt` listing the same packages.

Optional, for OpenAlex: get a free API key at https://openalex.org/settings/api, then

```bash
export OPENALEX_API_KEY=your-key        # Windows PowerShell: $env:OPENALEX_API_KEY="your-key"
```

## Run

```bash
python run.py fetch --email you@university.edu   # paper counts; first run about 1 hour (arXiv's 3 s/request limit)
python run.py analyze                            # results/
```

Useful options:

```bash
python run.py fetch --source arxiv               # skip OpenAlex
python run.py fetch --topics world_models llm    # just these topics (others already fetched are kept)
python run.py analyze --investors Nvidia         # Nvidia deals only
python run.py analyze --detrend diff             # robustness check
python run.py --help
```

Downloads are cached in `data/cache/`, so an interrupted fetch resumes where it
stopped, and reruns are instant. Delete the cache to force fresh counts.

## Layout

```
config.yaml          Topics, search phrases, date window, analysis settings
run.py               Entry point: fetch | analyze
src/fetch.py         arXiv + OpenAlex counts, caching, polite rate limits
src/deals.py         Deal list -> deals per topic per month
src/analysis.py      Paper share, lead-lag timing, four-group classification
src/plots.py         Timeline per topic, overview chart
data/raw/deals.csv   Deal list exported from the spreadsheet (never edited by scripts; not yet public)
data/raw/deals_sample.csv  Made-up rows in the same format, used when deals.csv is absent
data/processed/      Monthly paper counts written by fetch
data/cache/          Saved API answers
tests/               Checks on made-up data
results/             summary.md, quadrants.csv, leadlag.csv, figures/
```

## Reading the results

**Paper share** is papers per 10,000 in the same scope: for arXiv, all papers
in the topic's categories that month; for OpenAlex, all works that month.
Compare shares within one source over time, not across sources. Topics overlap,
so shares don't add to 100%.

**Four groups** (`quadrants.csv`) compare the last 12 months with the 12 before:

| | Deals rising | Deals not rising |
|---|---|---|
| **Papers rising** | Both rising: current trend | Research before money: watch for deals |
| **Papers not rising** | **Money before research: candidate** | Neither rising |

"Rising" for papers means the share grew by at least 20%; for deals, at least
2 deals in the recent period and more than before. Thresholds live in
`config.yaml`. Topics with no deal category are marked "Papers only".

**Lead-lag** (`leadlag.csv`): `best_lag` is the shift with the strongest
correlation after removing a linear trend. Positive = deals first. `p_value`
comes from a circular-shift permutation test; below 0.1 is worth a look.
`midpoint_gap` compares when each series reached half its total; it is often
more reliable than correlation when most months have no deals.

## Limitations

- **Few deals:** 118 major rounds (roughly a third of Nvidia's actual deals),
  some topics under 10. Adding AMD, Amazon and Microsoft would help most.
- **Leading is not causing:** deals coming first fits "vendors create trends"
  and "vendors spot trends early" equally well.
- **Keyword search is imperfect:** check a sample of matched papers and refine
  `config.yaml`. Results won't match topic-model studies such as arXiv Trends
  exactly; compare directions, not values.
- **OpenAlex dates:** works known only by year are dated January 1. Prefer
  quarterly results for OpenAlex.
