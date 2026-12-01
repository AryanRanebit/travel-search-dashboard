"""Load cleaned searches into DuckDB.

Layers:
  stg_searches          every cleaned row, flags included (staging)
  searches_clean        same rows with typed columns (the model)
  v_searches_analysis   all rows, duplicates and unknown destinations included
  v_searches_dashboard  deduplicated rows with a known destination
  v_source_quality      per-source quality counts over the analysis view
"""
from pathlib import Path

import duckdb
import pandas as pd

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "travel.duckdb"

VIEWS = {
    "v_searches_analysis": "SELECT * FROM searches_clean",
    "v_searches_dashboard": """
        SELECT * FROM searches_clean
        WHERE NOT is_duplicate AND destination_known
    """,
    "v_source_quality": """
        SELECT source,
               count(*) AS rows,
               sum(CASE WHEN price_inr IS NULL THEN 1 ELSE 0 END) AS missing_price,
               round(100.0 * sum(CASE WHEN price_inr IS NULL THEN 1 ELSE 0 END)
                     / count(*), 1) AS missing_price_pct,
               sum(CASE WHEN is_duplicate THEN 1 ELSE 0 END) AS duplicates,
               sum(CASE WHEN NOT destination_known THEN 1 ELSE 0 END) AS unknown_destination
        FROM searches_clean
        GROUP BY source
    """,
}


def connect(path=DB_PATH, read_only=False):
    return duckdb.connect(str(path), read_only=read_only)


def load(df: pd.DataFrame, con) -> int:
    con.register("incoming", df)
    con.execute("DROP VIEW IF EXISTS v_searches_analysis")
    con.execute("DROP VIEW IF EXISTS v_searches_dashboard")
    con.execute("DROP VIEW IF EXISTS v_source_quality")
    con.execute("DROP TABLE IF EXISTS searches_clean")
    con.execute("DROP TABLE IF EXISTS stg_searches")
    con.execute("CREATE TABLE stg_searches AS SELECT * FROM incoming")
    con.execute("""
        CREATE TABLE searches_clean AS
        SELECT source::VARCHAR AS source,
               search_id::VARCHAR AS search_id,
               searched_at::TIMESTAMP AS searched_at,
               origin::VARCHAR AS origin,
               destination::VARCHAR AS destination,
               destination_raw::VARCHAR AS destination_raw,
               destination_known::BOOLEAN AS destination_known,
               region::VARCHAR AS region,
               travel_date::DATE AS travel_date,
               lead_days::INTEGER AS lead_days,
               travellers::INTEGER AS travellers,
               price_inr::DOUBLE AS price_inr,
               price_issue::VARCHAR AS price_issue,
               date_issue::VARCHAR AS date_issue,
               is_duplicate::BOOLEAN AS is_duplicate
        FROM stg_searches
    """)
    con.unregister("incoming")
    for name, sql in VIEWS.items():
        con.execute(f"CREATE VIEW {name} AS {sql}")
    return con.execute("SELECT count(*) FROM searches_clean").fetchone()[0]
