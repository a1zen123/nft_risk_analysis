"""Normalize market context from provider-mapped records."""

from decimal import Decimal

from ._observations import number, observation


def market_context(rows):
    for row in rows:
        kind = row["kind"]
        if kind not in {"asset_price", "fx_rate", "nft_index", "market_activity"}:
            raise ValueError(f"Unknown context observation: {kind}")
        value = number(row["value"])
        unit = row["unit"]
        if value is None or not unit:
            raise ValueError(f"{kind} requires a value and unit")
        if kind in {"asset_price", "fx_rate"} and Decimal(value) <= 0:
            raise ValueError("Prices and exchange rates must be positive")
        yield observation(
            "D3", kind, row["source"], row["source_id"],
            row["observed_at"], row["available_at"],
            {"series_id": row["series_id"]},
            {**row.get("details", {}), "value": value, "unit": unit},
        )
