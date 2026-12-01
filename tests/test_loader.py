from types import SimpleNamespace

import pytest

from src.cleaning import clean_all
from src.generate_data import generate
from src.loader import connect, load


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    d = tmp_path_factory.mktemp("raw")
    generate(d)
    df = clean_all(d)
    c = connect(":memory:")
    n = load(df, c)
    return SimpleNamespace(con=c, n=n, df=df)


def test_row_count_matches(env):
    con = env.con
    assert env.n == len(env.df)


def test_staging_and_model_same_size(env):
    con = env.con
    a = con.execute("select count(*) from stg_searches").fetchone()[0]
    b = con.execute("select count(*) from searches_clean").fetchone()[0]
    assert a == b


def test_dashboard_view_excludes_dups_and_unknown(env):
    con = env.con
    n = con.execute("select count(*) from v_searches_dashboard").fetchone()[0]
    assert n < env.n
    bad = con.execute(
        "select count(*) from v_searches_dashboard where is_duplicate or not destination_known"
    ).fetchone()[0]
    assert bad == 0


def test_analysis_view_keeps_everything(env):
    con = env.con
    assert con.execute("select count(*) from v_searches_analysis").fetchone()[0] == env.n


def test_source_quality_view_has_five_sources(env):
    con = env.con
    assert con.execute("select count(*) from v_source_quality").fetchone()[0] == 5


def test_reload_is_idempotent(env):
    con = env.con
    assert load(env.df, con) == env.n
