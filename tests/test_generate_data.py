import json

import pytest

from src.generate_data import ROWS_PER_SOURCE, SOURCES, generate

ID_FIELD = {"goyatra": "id", "yatranow": "searchId", "skyroute": "ref",
            "tripmint": "event_id", "farewise": "uid"}


@pytest.fixture(scope="module")
def raw(tmp_path_factory):
    d = tmp_path_factory.mktemp("raw")
    counts = generate(d)
    return d, counts


def _rows(d, source):
    return [json.loads(l) for l in (d / f"{source}.jsonl").read_text().splitlines()]


def test_five_sources(raw):
    assert len(raw[1]) == 5


@pytest.mark.parametrize("source", SOURCES)
def test_file_written_with_duplicates(raw, source):
    d, counts = raw
    rows = _rows(d, source)
    assert len(rows) == counts[source] > ROWS_PER_SOURCE
    ids = [r[ID_FIELD[source]] for r in rows]
    assert len(set(ids)) == ROWS_PER_SOURCE


def test_schemas_differ(raw):
    keysets = {frozenset(_rows(raw[0], s)[0]) for s in SOURCES}
    assert len(keysets) == 5


def test_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    generate(a)
    generate(b)
    for s in SOURCES:
        assert (a / f"{s}.jsonl").read_text() == (b / f"{s}.jsonl").read_text()
