"""Point-in-time inputs shared by valuation and liquidity."""

from datetime import datetime
from math import isfinite


def timestamp(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError("A timezone offset is required")
    return result


def events(records, demand, *, metadata_source=None):
    """Use one D6 snapshot to select a single market and cutoff."""
    cutoff = timestamp(demand["as_of"])
    for row in records:
        if row["engine"] == "D3":
            continue
        subject = row["subject"]
        if (subject["chain"], subject["collection"]) != (demand["chain"], demand["collection"]):
            continue
        source = metadata_source if row["engine"] == "D2" else demand["source"]
        if row["source"] != source or "source_id_conflict" in row["quality_flags"]:
            continue
        observed = timestamp(row["observed_at"])
        available = timestamp(row["available_at"])
        if observed <= available <= cutoff:
            yield observed, row


def fraction(value):
    value = float(value)
    if not isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Expected a fraction between zero and one")
    return value
