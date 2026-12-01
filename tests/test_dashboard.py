import ast
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "dashboard" / "app.py"


def test_dashboard_parses():
    ast.parse(APP.read_text())


def test_dashboard_uses_scoped_queries_only():
    src = APP.read_text()
    assert "analysis." in src
    assert ".execute(" not in src  # no ad-hoc SQL that could bypass role scoping
