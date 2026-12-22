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
