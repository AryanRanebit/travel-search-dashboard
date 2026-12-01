"""Rule-based cleaning engine.

Each source has an adapter that maps its raw record to one common shape.
Shared rules then run on every record:

  R1 city names are normalised to the reference list; unknown destinations are
     kept but flagged (destination_known = False)
  R2 price: text is parsed, USD is converted at a fixed demo rate, blank means
     missing; negative prices and absurd per-traveller prices become NULL and
     are labelled in price_issue
  R3 travel date earlier than the search date is flagged (date_issue)
  R4 duplicates (same source + search id) are kept but flagged is_duplicate on
     every repeat after the first

Nothing is silently dropped: every raw row appears in the output, with flags.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .destinations import normalise_city, region_of
from .generate_data import RAW_DIR, SOURCES

USD_INR = 83.0
MAX_PRICE_PER_TRAVELLER = 60000
MAX_TRAVELLERS = 9

CLEAN_COLUMNS = [
    "source", "search_id", "searched_at", "origin", "destination", "destination_raw",
    "destination_known", "region", "travel_date", "lead_days", "travellers",
    "price_inr", "price_issue", "date_issue", "is_duplicate",
]


def parse_price_text(value):
    """'Rs 5,400' / 'Rs.5400' / '5400.00' -> float, blank or junk -> None."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = re.sub(r"(?i)^\s*(rs\.?|inr)", "", str(value))
    digits = re.sub(r"[^\d.\-]", "", text)
    if digits in ("", "-", "."):
        return None
    try:
        return float(digits)
    except ValueError:
        return None


# ---- adapters: raw record -> common raw shape -------------------------------

def _adapt_goyatra(r):
    return dict(
        search_id=r["id"],
        searched_at=datetime.strptime(r["ts"], "%Y-%m-%d %H:%M:%S"),
        origin=r["from"], destination=r["to"],
        travel_date=datetime.strptime(r["dep_date"], "%d/%m/%Y").date(),
        travellers=int(r["pax"]), price=parse_price_text(r["fare"]),
    )


def _adapt_yatranow(r):
    return dict(
        search_id=r["searchId"],
        searched_at=datetime.fromtimestamp(r["searchedAt"], tz=timezone.utc).replace(tzinfo=None),
        origin=r["origin_city"], destination=r["dest_city"],
        travel_date=datetime.strptime(r["travelDate"], "%Y-%m-%d").date(),
        travellers=int(r["travellers"]), price=parse_price_text(r["price"]),
    )


def _adapt_skyroute(r):
    from .generate_data import CODES
    by_code = {v: k for k, v in CODES.items()}
    o, _, d = r["route"].partition("-")
    usd = parse_price_text(r["total_price_usd"])
    return dict(
        search_id=r["ref"],
        searched_at=datetime.fromisoformat(r["timestamp"].rstrip("Z")),
        origin=by_code.get(o), destination=by_code.get(d, d),
        travel_date=datetime.strptime(r["depart"], "%d-%b-%Y").date(),
        travellers=int(r["passengers"]),
        price=None if usd is None else round(usd * USD_INR, 2),
    )


def _adapt_tripmint(r):
    return dict(
        search_id=r["event_id"],
        searched_at=datetime.fromisoformat(r["time"]).replace(tzinfo=None),
        origin=r["src"], destination=r["dst"],
        travel_date=datetime.strptime(r["date"], "%Y%m%d").date(),
        travellers=int(r["adults"]) + int(r["children"]),
        price=parse_price_text(r["amount"]),
    )


def _adapt_farewise(r):
    m = re.match(r"\s*(\d+)", r["party"])
    return dict(
        search_id=r["uid"],
        searched_at=datetime.strptime(r["searched"], "%d %b %Y %H:%M"),
        origin=r["origin"], destination=r["destination"],
        travel_date=datetime.strptime(r["journey"], "%b %d, %Y").date(),
        travellers=int(m.group(1)) if m else None,
        price=parse_price_text(r["price_inr"]),
    )


ADAPTERS = {
    "goyatra": _adapt_goyatra,
    "yatranow": _adapt_yatranow,
    "skyroute": _adapt_skyroute,
    "tripmint": _adapt_tripmint,
    "farewise": _adapt_farewise,
}


# ---- shared rules ------------------------------------------------------------

def apply_rules(rec, source, seen):
    dest_raw = None if rec["destination"] is None else str(rec["destination"]).strip()
    dest = normalise_city(rec["destination"])
    origin = normalise_city(rec["origin"])

    price, issue = rec["price"], None
    trav = rec["travellers"]
    if price is None:
        issue = "missing"
    elif price <= 0:
        price, issue = None, "non_positive"
    elif trav and price / trav > MAX_PRICE_PER_TRAVELLER:
        price, issue = None, "outlier"

    if trav is not None and not (1 <= trav <= MAX_TRAVELLERS):
        trav = None

    searched = rec["searched_at"]
    lead = (rec["travel_date"] - searched.date()).days
    date_issue = "travel_before_search" if lead < 0 else None

    key = (source, rec["search_id"])
    dup = key in seen
    seen.add(key)

    return dict(
        source=source, search_id=rec["search_id"], searched_at=searched,
        origin=origin, destination=dest, destination_raw=dest_raw,
        destination_known=dest is not None, region=region_of(dest),
        travel_date=rec["travel_date"], lead_days=lead, travellers=trav,
        price_inr=price, price_issue=issue, date_issue=date_issue, is_duplicate=dup,
    )


def clean_source(source, raw_dir=RAW_DIR):
    adapter = ADAPTERS[source]
    seen, out = set(), []
    with open(Path(raw_dir) / f"{source}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            out.append(apply_rules(adapter(json.loads(line)), source, seen))
    return pd.DataFrame(out, columns=CLEAN_COLUMNS)


def clean_all(raw_dir=RAW_DIR):
    frames = [clean_source(s, raw_dir) for s in SOURCES]
    df = pd.concat(frames, ignore_index=True)
    df["searched_at"] = pd.to_datetime(df["searched_at"])
    df["travel_date"] = pd.to_datetime(df["travel_date"])
    return df
