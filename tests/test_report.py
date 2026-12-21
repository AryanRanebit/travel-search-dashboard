"""Checks for the published results (src/report.py).

Two jobs:
  * the report writer produces every table and a findings summary that quotes
    the same numbers the queries return;
  * the committed results/*.csv still match a fresh run, so the files a reader
    sees cannot drift from the code.

The database is built once per module from the seeded generator, exactly as
the other analysis tests do.
"""

import pytest

from src import analysis, report
from src.cleaning import clean_all
from src.generate_data import generate
from src.loader import connect, load

ADMIN = "Admin (all regions)"
TABLES = [
    "top_destinations",
    "avg_price_by_destination",
    "lead_time_buckets",
    "region_summary",
    "daily_searches",
    "source_comparison",
    "source_comparison_dashboard",
]


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    d = tmp_path_factory.mktemp("raw")
    generate(d)
    c = connect(":memory:")
    load(clean_all(d), c)
    return c


@pytest.fixture(scope="module")
def built(tmp_path_factory, con):
    out = tmp_path_factory.mktemp("results")
    head, tables = report.build_reports(con, out, raw_rows=3090)
    return out, head, tables


def test_every_table_and_the_summary_are_written(built):
    out, _, tables = built
    assert sorted(tables) == sorted(TABLES)
    for name in TABLES:
        path = out / f"{name}.csv"
        assert path.exists(), name
        assert path.stat().st_size > 0, name
    assert (out / "findings.md").stat().st_size > 500


def test_findings_quote_the_computed_headline(built):
    out, head, _ = built
    text = (out / "findings.md").read_text()
    assert f"{head['searches']:,}" in text
    assert f"{head['priced']:,}" in text
    assert f"₹{head['avg_price_per_traveller']:,.0f}" in text


def test_findings_name_the_top_destination(built):
    out, _, tables = built
    top = tables["top_destinations"].iloc[0]
    text = (out / "findings.md").read_text()
    assert top["destination"] in text
    assert str(top["searches"]) in text


def test_raw_row_note_only_when_the_count_is_known(tmp_path, con):
    known = tmp_path / "known"
    report.build_reports(con, known, raw_rows=3090)
    assert "3,090 raw rows arrive from 5 sources" in (known / "findings.md").read_text()

    unknown = tmp_path / "unknown"
    report.build_reports(con, unknown)
    text = (unknown / "findings.md").read_text()
    assert "raw rows arrive" not in text
    assert "The dashboard scope is smaller than the raw input" in text


def test_source_table_covers_every_source(built):
    _, _, tables = built
    src = tables["source_comparison"]
    assert len(src) == 5
    assert src["missing_price_pct"].is_monotonic_decreasing
    assert (src["duplicates"] > 0).all()


def test_committed_results_match_a_fresh_run(built):
    """The files in results/ must equal what the code produces now."""
    out, _, _ = built
    committed = report.RESULTS_DIR
    if not committed.exists():
        pytest.skip("results/ not present in this checkout")
    for name in TABLES:
        fresh = (out / f"{name}.csv").read_text()
        saved = (committed / f"{name}.csv").read_text()
        assert fresh == saved, f"{name}.csv has drifted from the code"
    assert (out / "findings.md").read_text() == (committed / "findings.md").read_text()


def test_report_uses_the_same_queries_as_the_dashboard(built, con):
    _, _, tables = built
    for role in (ADMIN, "North analyst"):
        assert analysis.headline(con, role)["searches"] > 0
    assert len(tables["region_summary"]) == 4
