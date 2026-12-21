# travel-search-dashboard

Offline travel search analytics pipeline: synthetic multi-source raw data, rules-based cleaning engine, DuckDB analytical model, SQL analysis, and a Streamlit dashboard with role-based row-level access. INR 0, fully reproducible.

**All data is synthetic.** Nothing is scraped, no paid APIs or AI calls are used, and no real searches, prices or users appear anywhere. Numbers in the dashboard describe the generated data, not real travel markets.

This project is based on a public travel-search-dashboard tutorial. I rebuilt it as an offline version with my own data generator, cleaning rules, SQL model and dashboard. See [docs/ADAPTATION.md](docs/ADAPTATION.md) for what is reused and what is different.

## Pipeline

```
src/generate_data.py   5 sources, 5 messy schemas (JSONL in data/raw/)
        |
src/cleaning.py        per-source adapters + shared rules (flags, no silent drops)
        |
src/loader.py          DuckDB: stg_searches -> searches_clean -> reporting views
        |
src/analysis.py        SQL queries (role-scoped via src/access.py)
        |
dashboard/app.py       Streamlit dashboard
```

## Run it

```bash
pip install -r requirements.txt
python -m src.pipeline                        # generate, clean, load, write reports/
python -m src.report                          # rewrite the committed results/
pytest                                        # test suite
python -m streamlit run dashboard/app.py      # open the dashboard
```

The dashboard builds the data on first run if `data/travel.duckdb` does not exist.

## Findings (committed in `results/`)

The repository carries its own results, so nothing has to be run to see them.
`python -m src.report` writes every table in `results/` from the same queries
the dashboard runs, and `results/findings.md` holds the full write-up with
denominators. Everything below is synthetic data.

**Headline:** 2,937 searches in the dashboard scope (deduplicated,
known destinations only), 2,583 of them priced (87.9%),
average **₹6,437 per traveller**.

| Top destination | Searches |
| --- | --- |
| Chennai | 211 |
| Amritsar | 197 |
| Patna | 195 |
| Pune | 193 |
| Hyderabad | 192 |

**Lead time:** 1,479 searches (50.4%) are more
than 60 days ahead. Average price per traveller moves by only 5% across the
four lead-time buckets, so lead time barely separates prices in this dataset.

**Source quality:** `goyatra` is the weakest feed
(20.2% missing price across all rows,
20.8% in the dashboard scope). Cleaning flags those rows
rather than dropping them silently; the rules are in
[docs/DATA_QUALITY.md](docs/DATA_QUALITY.md).

Full tables: [results/findings.md](results/findings.md), plus one CSV per
query in `results/`.

## Role-based row-level access (demo)

The sidebar role picks a region (North, South, East, West, or Admin for all). Every dashboard query gets a `region = ?` filter from `src/access.py`. This shows the pattern only. It is not real security: there is no login and the role is a dropdown.

## Data quality

See [docs/DATA_QUALITY.md](docs/DATA_QUALITY.md) for the cleaning rules and per-source findings.
