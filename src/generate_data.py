"""Synthetic raw data generator: five travel-search sources, five messy schemas.

Everything here is SYNTHETIC. No real searches, prices or users. The generator
is seeded so the same files are produced every run.

Sources and their quirks:
  goyatra   - dd/mm/yyyy dates, price as text like "Rs 5,400" (often blank)
  yatranow  - epoch-second timestamps, numeric price or null, string traveller count
  skyroute  - route as "DEL-BOM" codes, price in USD
  tripmint  - compact yyyymmdd dates, adults + children split, price as text
  farewise  - human dates ("04 Mar 2026 10:22"), party as "2 adults", price as "Rs.5400"
"""
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

SEED = 2026
ROWS_PER_SOURCE = 600
START = datetime(2026, 1, 1, 8, 0, 0)
DAYS = 90
USD_RATE_NOTE = 83.0  # fixed demo rate used by the cleaner; stated in docs

SOURCES = ["goyatra", "yatranow", "skyroute", "tripmint", "farewise"]

# probability that the price field is empty, per source (synthetic design choice)
MISSING_PRICE_RATE = {
    "goyatra": 0.18,
    "yatranow": 0.10,
    "skyroute": 0.06,
    "tripmint": 0.05,
    "farewise": 0.08,
}

CITIES = [
    "Delhi", "Jaipur", "Amritsar", "Shimla", "Mumbai", "Pune", "Goa", "Ahmedabad",
    "Bengaluru", "Chennai", "Hyderabad", "Kochi", "Kolkata", "Bhubaneswar",
    "Guwahati", "Patna",
]
CODES = {
    "Delhi": "DEL", "Jaipur": "JAI", "Amritsar": "ATQ", "Shimla": "SLV", "Mumbai": "BOM",
    "Pune": "PNQ", "Goa": "GOI", "Ahmedabad": "AMD", "Bengaluru": "BLR", "Chennai": "MAA",
    "Hyderabad": "HYD", "Kochi": "COK", "Kolkata": "CCU", "Bhubaneswar": "BBI",
    "Guwahati": "GAU", "Patna": "PAT",
}
SPELLINGS = {
    "Mumbai": ["Mumbai", "Bombay", "mumbai"],
    "Bengaluru": ["Bengaluru", "Bangalore", "BENGALURU"],
    "Kolkata": ["Kolkata", "Calcutta"],
    "Chennai": ["Chennai", "Madras"],
    "Delhi": ["Delhi", "New Delhi", " delhi "],
}
UNKNOWN_DESTINATIONS = ["Atlantis", "Mumbay", "Xyz", "Test City"]
# base fare in INR to a destination, then noise
BASE_FARE = {c: 2500 + 450 * i for i, c in enumerate(CITIES)}


def _spell(rng, city):
    return rng.choice(SPELLINGS.get(city, [city]))


def _events(rng, source):
    """Canonical (truth) search events for one source."""
    events = []
    for i in range(ROWS_PER_SOURCE):
        searched = START + timedelta(
            days=rng.randrange(DAYS), minutes=rng.randrange(0, 600)
        )
        origin = rng.choice(CITIES)
        dest = rng.choice([c for c in CITIES if c != origin])
        if rng.random() < 0.02:
            dest = rng.choice(UNKNOWN_DESTINATIONS)
        lead = rng.randrange(1, 120)
        travel = (searched + timedelta(days=lead)).date()
        pax = rng.choice([1, 1, 2, 2, 3, 4])
        base = BASE_FARE.get(dest, 4000)
        price = round(base * pax * rng.uniform(0.7, 1.5) / 10) * 10
        r = rng.random()
        if r < MISSING_PRICE_RATE[source]:
            price = None
        elif r > 0.985:
            price = -abs(price)  # corrupted: negative fare
        elif r > 0.975:
            price *= 40  # corrupted: absurd outlier
        events.append(
            dict(n=i, searched=searched, origin=origin, dest=dest, travel=travel,
                 pax=pax, price=price)
        )
    return events


def _render(source, rng, e):
    sid = f"{source[:2].upper()}-{e['n']:05d}"
    o, d = _spell(rng, e["origin"]), (
        e["dest"] if e["dest"] in UNKNOWN_DESTINATIONS else _spell(rng, e["dest"])
    )
    p = e["price"]
    if source == "goyatra":
        return dict(id=sid, ts=e["searched"].strftime("%Y-%m-%d %H:%M:%S"),
                    **{"from": o, "to": d},
                    dep_date=e["travel"].strftime("%d/%m/%Y"), pax=e["pax"],
                    fare="" if p is None else f"Rs {p:,}")
    if source == "yatranow":
        epoch = int(e["searched"].replace(tzinfo=timezone.utc).timestamp())
        return dict(searchId=sid, searchedAt=epoch, origin_city=o, dest_city=d,
                    travelDate=e["travel"].isoformat(), travellers=str(e["pax"]),
                    price=p, currency="INR")
    if source == "skyroute":
        dcode = CODES.get(e["dest"], "ZZZ")
        usd = None if p is None else round(p / USD_RATE_NOTE, 2)
        return dict(ref=sid, timestamp=e["searched"].isoformat() + "Z",
                    route=f"{CODES[e['origin']]}-{dcode}",
                    depart=e["travel"].strftime("%d-%b-%Y"), passengers=e["pax"],
                    total_price_usd=usd)
    if source == "tripmint":
        adults = max(1, e["pax"] - (1 if e["pax"] > 2 else 0))
        return dict(event_id=sid,
                    time=e["searched"].strftime("%Y-%m-%dT%H:%M:%S") + "+05:30",
                    src=o, dst=d, date=e["travel"].strftime("%Y%m%d"),
                    adults=adults, children=e["pax"] - adults,
                    amount="" if p is None else f"{p:.2f}", mode="flight")
    if source == "farewise":
        return dict(uid=sid, searched=e["searched"].strftime("%d %b %Y %H:%M"),
                    origin=o, destination=d,
                    journey=e["travel"].strftime("%b %d, %Y"),
                    party=f"{e['pax']} adults" if e["pax"] > 1 else "1 adult",
                    price_inr=None if p is None else f"Rs.{p}")
    raise ValueError(source)


def generate(out_dir=RAW_DIR, seed=SEED):
    """Write one JSONL file per source and return {source: row_count}."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    for k, source in enumerate(SOURCES):
        rng = random.Random(seed + k)
        rows = [_render(source, rng, e) for e in _events(rng, source)]
        # exact duplicate rows (same id re-sent), about 3 percent
        dups = rng.sample(rows, int(len(rows) * 0.03))
        rows.extend(dict(r) for r in dups)
        rng.shuffle(rows)
        with open(out_dir / f"{source}.jsonl", "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        counts[source] = len(rows)
    return counts


if __name__ == "__main__":
    print(generate())
