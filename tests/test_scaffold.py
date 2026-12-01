import pytest

from src.destinations import canonical_cities, load_destinations, normalise_city, region_of


def test_reference_has_16_cities():
    assert len(load_destinations()) == 16


def test_every_city_has_a_region():
    df = load_destinations()
    assert df["region"].isin(["North", "South", "East", "West"]).all()


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Bombay", "Mumbai"),
        ("  bangalore ", "Bengaluru"),
        ("NEW   DELHI", "Delhi"),
        ("kolkata", "Kolkata"),
        ("Madras", "Chennai"),
        ("Atlantis", None),
        ("", None),
        (None, None),
    ],
)
def test_normalise_city(raw, expected):
    assert normalise_city(raw) == expected


def test_canonical_names_map_to_themselves():
    for city in canonical_cities():
        assert normalise_city(city) == city


def test_region_of():
    assert region_of("Pune") == "West"
    assert region_of(None) is None
