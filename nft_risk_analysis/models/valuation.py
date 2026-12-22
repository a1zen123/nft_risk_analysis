"""M1: empirical prices conditional on a sale, in the payment currency."""

from math import isfinite

from ._inputs import events, fraction, timestamp


def comparable_sales(records, demand, *, currency, metadata_source=None):
    """Join sales to the latest known token traits at the analysis cutoff."""
    metadata = {}
    sales = []
    for observed, row in events(records, demand, metadata_source=metadata_source):
        token = row["subject"].get("token_id")
        data = row["data"]
        if row["kind"] == "token_metadata":
            version = (observed, timestamp(row["available_at"]))
            if token not in metadata or version > metadata[token][0]:
                metadata[token] = (version, data)
        elif row["kind"] == "sale" and data["currency"] == currency:
            if "same_buyer_and_seller" in row["quality_flags"]:
                continue
            price = float(data["amount"])
            if isfinite(price) and price > 0:
                sales.append((observed, token, price))
    return sorted(sales), {key: pair[1] for key, pair in metadata.items()}


def valuation(records, demand, *, token_id, currency, metadata_source=None,
              half_life_days=90):
    """D6 momentum shortens the recency half-life in fast-changing markets.

    Traits are flat mappings. Optional rarity is a percentile in [0, 1].
    Prices and weights form a discrete distribution for M5.
    """
    if not isfinite(half_life_days) or half_life_days <= 0:
        raise ValueError("Expected a positive half-life")
    sales, metadata = comparable_sales(records, demand, currency=currency,
                                       metadata_source=metadata_source)
    if not sales:
        raise ValueError("No eligible sales in the requested currency")
    target = metadata.get(str(token_id), {})
    traits = target.get("traits") or {}
    momentum = demand.get("purchase_momentum") or 0
    decay = half_life_days / (1 + min(abs(momentum), 2))
    newest = sales[-1][0]
    samples = []
    for observed, token, price in sales:
        other = metadata.get(token, {})
        age = (newest - observed).total_seconds() / 86400
        weight = 2 ** (-age / decay)
        candidate = other.get("traits") or {}
        if traits:
            matches = sum(k in candidate and candidate[k] == v for k, v in traits.items())
            weight *= 1 + matches / len(traits)
        if target.get("rarity") is not None and other.get("rarity") is not None:
            distance = abs(fraction(target["rarity"]) - fraction(other["rarity"]))
            weight /= 1 + distance
        samples.append((price, weight))

    prices, weights = zip(*sorted(samples))
    total = sum(weights)
    cumulative = 0
    median = prices[-1]
    for price, weight in zip(prices, weights):
        cumulative += weight
        if cumulative >= total / 2:
            median = price
            break
    return {"currency": currency, "as_of": demand["as_of"], "token_id": str(token_id),
            "chain": demand["chain"], "collection": demand["collection"],
            "prices": list(prices), "weights": [w / total for w in weights],
            "median": median, "comparables": len(prices)}
