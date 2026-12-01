# Data quality

## Cleaning rules (src/cleaning.py)

| Rule | What it does |
|---|---|
| R1 | City names are normalised (Bombay to Mumbai etc.). Unknown destinations are kept and flagged `destination_known = false`. |
| R2 | Prices are parsed from text. USD is converted at a fixed demo rate of 83. Blank is missing. Negative prices and per-traveller prices above INR 60,000 become NULL and get a `price_issue` label. |
| R3 | Travel date before search date gets a `date_issue` flag. |
| R4 | Repeats of the same (source, search id) are flagged `is_duplicate`. |

Nothing is dropped. All raw rows appear in `searches_clean`.

## Counts on the generated data (seed 2026)
- 3,090 raw rows across 5 sources (3,000 unique searches plus 90 repeated rows)
- 65 rows with an unknown destination
- Price issues: 299 missing, 52 non-positive, 24 outliers

"Missing price" in the source comparison means the cleaned price is NULL, so it includes the corrupt prices that rule R2 nulls out.

## Per-source quality (from reports/source_comparison.csv)

| Source | Rows | Missing price | Missing % |
|---|---|---|---|
| goyatra | 618 | 125 | 20.2 |
| yatranow | 618 | 87 | 14.1 |
| farewise | 618 | 57 | 9.2 |
| tripmint | 618 | 54 | 8.7 |
| skyroute | 618 | 52 | 8.4 |

**Finding:** goyatra has the worst missing-price rate (20.2%), followed by yatranow (14.1%). The other three sit between 8% and 9%. These rates come from how the synthetic generator was configured, so they illustrate the measurement, not any real provider.

## Why the dashboard shows slightly different percentages

The CSV above covers every raw record: its denominator is all rows, including duplicates and rows with an unknown destination. The dashboard's source-comparison table is computed over its displayed scope, which is deduplicated rows with a known destination. For goyatra that gives 20.8% (587 rows) instead of 20.2% (618 rows). Both are correct for their own denominator.
