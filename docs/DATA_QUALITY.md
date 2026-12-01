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
