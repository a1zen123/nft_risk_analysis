"""Normalize NFT market history from provider-mapped records."""

from ._observations import nft_subject, number, observation


def market_history(rows):
    for row in rows:
        kind = row["kind"]
        if kind not in {"sale", "floor", "volume", "listing", "bid",
                        "cancellation", "unsold"}:
            raise ValueError(f"Unknown market observation: {kind}")
        token_id = row.get("token_id")
        if kind == "sale" and token_id is None:
            raise ValueError("A sale requires a token ID")
        amount = number(row.get("amount"))
        currency = row.get("currency")
        if kind in {"sale", "floor", "volume", "listing", "bid"}:
            if amount is None or not currency:
                raise ValueError(f"{kind} requires an amount and currency")
        yield observation(
            "D1", kind, row["source"], row["source_id"],
            row["observed_at"], row["available_at"],
            nft_subject(row["chain"], row["collection"], token_id),
            {**row.get("details", {}), "amount": amount, "currency": currency},
        )
