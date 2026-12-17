from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal


def _timestamp(value):
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError("Timestamps must include a UTC offset")
    return timestamp


def demand_analysis(
    records,
    *,
    chain,
    collection,
    source,
    as_of,
    window_days=30,
    quote_currency=None,
    complete_order_feed=False,
):
    """Calculate demand features for one collection and one provider."""
    if window_days <= 0:
        raise ValueError("window_days must be positive")
    if complete_order_feed and not quote_currency:
        raise ValueError("Select a quote currency to calculate order-book metrics")

    cutoff = _timestamp(as_of)
    window = timedelta(days=window_days)
    start = cutoff - window
    previous_start = start - window

    recent_sales = 0
    previous_sales = 0
    buyers = Counter()
    listings_started = set()
    listings_sold = set()
    live_quotes = {}

    for record in records:
        if record["engine"] != "D1" or record["source"] != source:
            continue
        if record["schema_version"] != 1:
            raise ValueError("D6 expects version 1 market observations")

        subject = record["subject"]
        if (subject["chain"], subject["collection"]) != (chain, collection):
            continue

        observed = _timestamp(record["observed_at"])
        available = _timestamp(record["available_at"])
        if available < observed:
            raise ValueError("Availability cannot precede observation")
        if available > cutoff:
            continue

        flags = set(record.get("quality_flags", ()))
        if "source_id_conflict" in flags:
            if complete_order_feed:
                raise ValueError("Resolve conflicting records before using order-book metrics")
            continue

        kind = record["kind"]
        data = record["data"]
        # The provider must use the same order ID on creation and closure.
        order_id = data.get("order_id")

        if kind == "sale" and "same_buyer_and_seller" not in flags:
            if start < observed <= cutoff:
                recent_sales += 1
                buyer = data.get("buyer")
                if buyer:
                    buyers[buyer] += 1
                if order_id:
                    listings_sold.add(order_id)
            elif previous_start < observed <= start:
                previous_sales += 1

        if kind == "listing" and order_id and start < observed <= cutoff:
            listings_started.add(order_id)

        if not complete_order_feed or not order_id:
            continue
        if kind not in {"listing", "bid", "sale", "cancellation", "unsold"}:
            continue

        # On a timestamp tie, a closure takes priority over an open quote.
        closed = kind in {"sale", "cancellation", "unsold"}
        event_key = (observed, closed, available)
        previous = live_quotes.get(order_id)
        if previous is None or event_key > previous[0]:
            live_quotes[order_id] = (event_key, kind, data)

    known_buyer_sales = sum(buyers.values())
    buyer_hhi = (
        sum((count / known_buyer_sales) ** 2 for count in buyers.values())
        if known_buyer_sales else None
    )

    bid_count = best_bid = best_ask = spread = None
    if complete_order_feed:
        bids, asks = [], []
        for _, kind, data in live_quotes.values():
            if kind not in {"bid", "listing"} or data.get("currency") != quote_currency:
                continue
            expires_at = data.get("expires_at")
            if expires_at and _timestamp(expires_at) <= cutoff:
                continue
            price = Decimal(data["amount"])
            if price > 0:
                (bids if kind == "bid" else asks).append(price)

        bid_count = len(bids)
        best_bid = max(bids, default=None)
        best_ask = min(asks, default=None)
        if best_bid is not None and best_ask is not None:
            spread = (best_ask - best_bid) / best_ask

    matched_listings = len(listings_started & listings_sold)
    return {
        "chain": chain,
        "collection": collection,
        "source": source,
        "as_of": cutoff.isoformat(),
        "window_days": window_days,
        "sales": recent_sales,
        "previous_period_sales": previous_sales,
        "purchase_momentum": (
            recent_sales / previous_sales - 1 if previous_sales else None
        ),
        "active_buyers": len(buyers) if known_buyer_sales else None,
        "buyer_coverage": known_buyer_sales / recent_sales if recent_sales else None,
        "buyer_hhi": buyer_hhi,
        "listings_with_ids": len(listings_started),
        "listings_matched_to_sales": matched_listings,
        "observed_listing_sell_through": (
            matched_listings / len(listings_started) if listings_started else None
        ),
        "quote_currency": quote_currency,
        "active_bid_count": bid_count,
        "best_bid": str(best_bid) if best_bid is not None else None,
        "best_ask": str(best_ask) if best_ask is not None else None,
        "bid_to_ask_gap": float(spread) if spread is not None else None,
    }
