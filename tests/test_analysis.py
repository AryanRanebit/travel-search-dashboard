from types import SimpleNamespace

import pytest

from src import analysis
from src.access import ROLES, region_for, scope
from src.cleaning import clean_all
from src.generate_data import generate
from src.loader import connect, load
from src.pipeline import run

ADMIN = "Admin (all regions)"


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    d = tmp_path_factory.mktemp("raw")
    generate(d)
    c = connect(":memory:")
    load(clean_all(d), c)
    return c


def test_scope_admin_is_unfiltered():
    assert scope(ADMIN) == ("TRUE", [])


def test_scope_region_is_parameterised():
    assert scope("North analyst") == ("region = ?", ["North"])


def test_unknown_role_rejected():
    with pytest.raises(ValueError):
        region_for("Hacker")


@pytest.mark.parametrize("role", [r for r in ROLES if r != ADMIN])
def test_role_only_sees_own_region(con, role):
    df = analysis.region_summary(con, role)
    assert set(df["region"]) == {region_for(role)}


def test_roles_partition_the_admin_total(con):
    total = analysis.headline(con, ADMIN)["searches"]
    parts = sum(analysis.headline(con, r)["searches"] for r in ROLES if r != ADMIN)
    assert parts == total


def test_top_destinations_sorted_desc(con):
    df = analysis.top_destinations(con, ADMIN)
    assert list(df["searches"]) == sorted(df["searches"], reverse=True)
    assert len(df) == 10


def test_avg_price_sorted_desc(con):
    df = analysis.avg_price_by_destination(con, ADMIN)
    assert list(df["avg_price_per_traveller"]) == sorted(df["avg_price_per_traveller"], reverse=True)


def test_daily_searches_ordered_by_date(con):
    df = analysis.daily_searches(con, ADMIN)
    assert df["day"].is_monotonic_increasing


def test_lead_buckets_present(con):
    assert "0-7 days" in set(analysis.lead_time_buckets(con, ADMIN)["lead_bucket"])


def test_goyatra_has_worst_missing_price_rate(con):
    q = analysis.source_quality(con)
    assert q.iloc[0]["source"] == "goyatra"
    assert q.iloc[0]["missing_price_pct"] > q.iloc[1]["missing_price_pct"]


def test_dashboard_scope_is_smaller_than_analysis_scope(con):
    q = analysis.source_quality(con).set_index("source")
    d = analysis.source_quality_dashboard(con, ADMIN).set_index("source")
    assert (d["rows"] < q.loc[d.index, "rows"]).all()


def test_pipeline_end_to_end(tmp_path):
    out = run(tmp_path / "raw", tmp_path / "t.duckdb", tmp_path / "rep")
    assert out["loaded"] > 3000
    assert (tmp_path / "rep" / "source_comparison.csv").exists()


def test_docs_name_the_worst_source_correctly(con):
    from pathlib import Path
    worst = analysis.source_quality(con).iloc[0]
    doc = (Path(__file__).resolve().parent.parent / "docs" / "DATA_QUALITY.md").read_text()
    assert f"{worst['source']} has the worst missing-price rate ({worst['missing_price_pct']}%)" in doc
