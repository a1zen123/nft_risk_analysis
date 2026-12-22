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


def liquidity(records, demand, *, horizon_days, recent_weight=1.0):
    """Weighted Aalen-Johansen sale incidence, with withdrawal as competing risk.

    Use an order feed with linked IDs and full opening/closure history.
    recent_weight sets the weight for listings in the D6 observation window.
    Optional D6 buyer concentration attenuates only the extra recent weight.
    """
    if not isinstance(horizon_days, int) or horizon_days < 1:
        raise ValueError("Expected a positive whole-day horizon")
    if not isfinite(recent_weight) or recent_weight < 1:
        raise ValueError("recent_weight must be at least one")
    cutoff = timestamp(demand["as_of"])
    recent = 1 + (recent_weight - 1) * (1 - (demand.get("buyer_hhi") or 0))
    counts = defaultdict(lambda: defaultdict(float))
    open_count = 0
    at_risk = 0.0
    for duration, status, start in listing_history(records, demand):
        age = (cutoff - start).total_seconds() / 86400
        weight = recent if age < demand["window_days"] else 1.0
        counts[duration][status] += weight
        at_risk += weight
        open_count += status == "open"
    if not counts:
        raise ValueError("No identifiable listings in the selected market")

    survival = 1.0
    sold_by_day = defaultdict(float)
    for duration, group in sorted(counts.items()):
        if duration > horizon_days:
            break
        day = max(1, ceil(duration))
        sold_by_day[day] += survival * group["sold"] / at_risk
        survival *= max(0.0, 1 - (group["sold"] + group["withdrawn"]) / at_risk)
        at_risk -= sum(group.values())
    if max(counts) < horizon_days and survival > 1e-12:
        raise ValueError("Insufficient follow-up for this horizon")
    probability = min(1.0, sum(sold_by_day.values()))
    expected = sum(day * mass for day, mass in sold_by_day.items())
    return {"as_of": demand["as_of"], "chain": demand["chain"],
            "collection": demand["collection"], "horizon_days": horizon_days,
            "sale_probability": probability, "no_sale_probability": 1 - probability,
            "sale_mass": dict(sold_by_day), "open_inventory": open_count,
            "mean_days_if_sold": expected / probability if probability else None}
