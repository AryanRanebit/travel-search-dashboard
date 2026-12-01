"""Analysis queries over the DuckDB model.

Every dashboard-facing function takes a `role` and applies the row-level scope
from src.access. Source-quality uses the analysis view (all rows).
"""
import pandas as pd

from .access import scope


def _q(con, sql, params=None):
    return con.execute(sql, params or []).df()


def source_quality(con):
    """Per-source quality over ALL rows (duplicates and unknown destinations included)."""
    return _q(con, "SELECT * FROM v_source_quality ORDER BY missing_price_pct DESC")


def source_quality_dashboard(con, role):
    """Same measure over the dashboard scope: deduplicated, known destinations."""
    where, p = scope(role)
    return _q(con, f"""
        SELECT source, count(*) AS rows,
               round(100.0 * sum(CASE WHEN price_inr IS NULL THEN 1 ELSE 0 END)
                     / count(*), 1) AS missing_price_pct
        FROM v_searches_dashboard WHERE {where}
        GROUP BY source ORDER BY missing_price_pct DESC, source
    """, p)


def top_destinations(con, role, limit=10):
    where, p = scope(role)
    return _q(con, f"""
        SELECT destination, count(*) AS searches
        FROM v_searches_dashboard WHERE {where}
        GROUP BY destination ORDER BY searches DESC, destination LIMIT ?
    """, p + [limit])


def avg_price_by_destination(con, role):
    where, p = scope(role)
    return _q(con, f"""
        SELECT destination,
               round(avg(price_inr / travellers), 0) AS avg_price_per_traveller,
               count(price_inr) AS priced_searches
        FROM v_searches_dashboard
        WHERE {where} AND price_inr IS NOT NULL AND travellers IS NOT NULL
        GROUP BY destination ORDER BY avg_price_per_traveller DESC, destination
    """, p)


def daily_searches(con, role):
    where, p = scope(role)
    return _q(con, f"""
        SELECT CAST(searched_at AS DATE) AS day, count(*) AS searches
        FROM v_searches_dashboard WHERE {where}
        GROUP BY day ORDER BY day
    """, p)


def lead_time_buckets(con, role):
    where, p = scope(role)
    return _q(con, f"""
        SELECT CASE WHEN lead_days < 0 THEN 'invalid'
                    WHEN lead_days <= 7 THEN '0-7 days'
                    WHEN lead_days <= 30 THEN '8-30 days'
                    WHEN lead_days <= 60 THEN '31-60 days'
                    ELSE '61+ days' END AS lead_bucket,
               count(*) AS searches,
               round(avg(price_inr / travellers), 0) AS avg_price_per_traveller
        FROM v_searches_dashboard WHERE {where}
        GROUP BY lead_bucket
        ORDER BY min(lead_days)
    """, p)


def region_summary(con, role):
    where, p = scope(role)
    return _q(con, f"""
        SELECT region, count(*) AS searches,
               round(avg(price_inr / travellers), 0) AS avg_price_per_traveller
        FROM v_searches_dashboard WHERE {where}
        GROUP BY region ORDER BY searches DESC
    """, p)


def headline(con, role):
    where, p = scope(role)
    row = con.execute(f"""
        SELECT count(*), count(price_inr), avg(price_inr / travellers)
        FROM v_searches_dashboard WHERE {where}
    """, p).fetchone()
    return dict(searches=row[0], priced=row[1], avg_price_per_traveller=row[2])
