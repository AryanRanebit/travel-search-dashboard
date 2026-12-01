"""Destination reference data and city-name normalisation.

Raw sources spell cities in different ways (Bombay, Bangalore, new delhi ...).
`normalise_city` maps any known spelling to the canonical name in
data/destinations.csv and returns None when the city is not recognised.
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

ALIASES = {
    "bombay": "Mumbai",
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "calcutta": "Kolkata",
    "madras": "Chennai",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "poona": "Pune",
    "cochin": "Kochi",
    "panaji": "Goa",
}


def load_destinations() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "destinations.csv")


def canonical_cities() -> set:
    return set(load_destinations()["city"])


def normalise_city(value):
    """Return the canonical city name, or None if unknown/blank."""
    if value is None:
        return None
    key = " ".join(str(value).strip().lower().split())
    if not key:
        return None
    if key in ALIASES:
        return ALIASES[key]
    for city in canonical_cities():
        if city.lower() == key:
            return city
    return None


def region_of(city):
    if city is None:
        return None
    df = load_destinations()
    row = df[df["city"] == city]
    return None if row.empty else row.iloc[0]["region"]
