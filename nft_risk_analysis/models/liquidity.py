"""M2: estimate sale incidence for newly opened listings."""

from collections import defaultdict
from math import ceil, isfinite

from ._inputs import events, timestamp


def listing_history(records, demand):
    """Return duration in days and first exit per provider-unique listing ID.

    Repeated listing snapshots retain the original start. A withdrawal or
    expiry ends the listing. Open listings are right-censored at the cutoff.
    """
    cutoff = timestamp(demand["as_of"])
    starts = {}
    exits = defaultdict(list)
    for when, row in events(records, demand):
        data = row["data"]
        key = data.get("order_id")
        if not key:
            continue
        kind = row["kind"]
        if kind == "listing":
            starts[key] = min(when, starts.get(key, when))
            if data.get("expires_at"):
                expiry = timestamp(data["expires_at"])
                if expiry < when:
                    raise ValueError("Listing expired before it opened")
                if expiry <= cutoff:
                    exits[key].append((expiry, "withdrawn"))
        elif kind in {"sale", "unsold", "cancellation"}:
            sold = kind == "sale" and "same_buyer_and_seller" not in row["quality_flags"]
            exits[key].append((when, "sold" if sold else "withdrawn"))

    for key, start in starts.items():
        valid = (event for event in exits[key] if event[0] >= start)
        end, status = min(valid, default=(cutoff, "open"))
        yield (end - start).total_seconds() / 86400, status, start
