import ast
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "dashboard" / "app.py"


def test_dashboard_parses():
    ast.parse(APP.read_text())


def test_dashboard_uses_scoped_queries_only():
    src = APP.read_text()
    assert "analysis." in src
    assert ".execute(" not in src  # no ad-hoc SQL that could bypass role scoping


def test_demo_label_present():
    src = APP.read_text()
    assert "not real security" in src


def test_charts_use_sorted_category_order_and_zero_baseline():
    src = APP.read_text()
    assert src.count("categoryorder") == 2
    assert 'rangemode="tozero"' in src


def test_daily_trend_has_readable_date_ticks():
    assert 'tickformat="%d %b"' in APP.read_text()
