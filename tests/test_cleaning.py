from datetime import datetime

import pytest

from src.cleaning import (ADAPTERS, MAX_PRICE_PER_TRAVELLER, apply_rules, clean_all,
                          parse_price_text)
from src.generate_data import SOURCES, generate


@pytest.fixture(scope="module")
def cleaned(tmp_path_factory):
    d = tmp_path_factory.mktemp("raw")
    counts = generate(d)
    return clean_all(d), counts


def _rec(**kw):
    base = dict(search_id="X1", searched_at=datetime(2026, 2, 1, 9, 0),
                origin="Delhi", destination="Mumbai",
                travel_date=datetime(2026, 2, 11).date(), travellers=2, price=5000.0)
    base.update(kw)
    return base


@pytest.mark.parametrize(
    "raw,expected",
    [("Rs 5,400", 5400.0), ("Rs.5400", 5400.0), ("5400.00", 5400.0), ("", None),
     (None, None), (5400, 5400.0), ("N/A", None), ("-300", -300.0)],
)
def test_parse_price_text(raw, expected):
    assert parse_price_text(raw) == expected


def test_all_sources_have_adapters():
    assert set(ADAPTERS) == set(SOURCES)


def test_no_rows_dropped(cleaned):
    df, counts = cleaned
    assert len(df) == sum(counts.values())


def test_duplicates_flagged_not_dropped(cleaned):
    df, _ = cleaned
    assert df["is_duplicate"].sum() > 0
    assert not df[~df["is_duplicate"]].duplicated(["source", "search_id"]).any()


def test_unknown_destinations_flagged(cleaned):
    df, _ = cleaned
    unknown = df[~df["destination_known"]]
    assert len(unknown) > 0
    assert unknown["destination"].isna().all()
    assert unknown["region"].isna().all()


def test_city_aliases_resolved(cleaned):
    df, _ = cleaned
    names = set(df["destination"].dropna())
    assert "Bombay" not in names and "Bangalore" not in names
    assert {"Mumbai", "Bengaluru", "Kolkata", "Chennai", "Delhi"} <= names


def test_prices_are_positive_or_null(cleaned):
    df, _ = cleaned
    assert (df["price_inr"].dropna() > 0).all()


def test_rule_missing_price():
    out = apply_rules(_rec(price=None), "goyatra", set())
    assert out["price_inr"] is None and out["price_issue"] == "missing"


def test_rule_negative_price():
    out = apply_rules(_rec(price=-100.0), "goyatra", set())
    assert out["price_inr"] is None and out["price_issue"] == "non_positive"


def test_rule_outlier_price():
    out = apply_rules(_rec(price=MAX_PRICE_PER_TRAVELLER * 2 + 1), "goyatra", set())
    assert out["price_inr"] is None and out["price_issue"] == "outlier"


def test_rule_good_price_kept():
    out = apply_rules(_rec(), "goyatra", set())
    assert out["price_inr"] == 5000.0 and out["price_issue"] is None


def test_rule_bad_traveller_count():
    assert apply_rules(_rec(travellers=0), "goyatra", set())["travellers"] is None
    assert apply_rules(_rec(travellers=99), "goyatra", set())["travellers"] is None


def test_rule_travel_before_search():
    out = apply_rules(_rec(travel_date=datetime(2026, 1, 1).date()), "goyatra", set())
    assert out["date_issue"] == "travel_before_search" and out["lead_days"] < 0


def test_rule_duplicate_second_seen():
    seen = set()
    assert apply_rules(_rec(), "goyatra", seen)["is_duplicate"] is False
    assert apply_rules(_rec(), "goyatra", seen)["is_duplicate"] is True
    assert apply_rules(_rec(), "yatranow", seen)["is_duplicate"] is False
