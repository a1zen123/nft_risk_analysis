"""Normalize blockchain and NFT metadata from provider-mapped records."""

from ._observations import nft_subject, observation


def blockchain_metadata(rows):
    for row in rows:
        kind = row["kind"]
        if kind not in {"transfer", "ownership", "collection_metadata",
                        "token_metadata", "royalty", "network_fee"}:
            raise ValueError(f"Unknown blockchain observation: {kind}")
        token_id = row.get("token_id")
        if kind in {"transfer", "ownership", "token_metadata"} and token_id is None:
            raise ValueError(f"{kind} requires a token ID")
        yield observation(
            "D2", kind, row["source"], row["source_id"],
            row["observed_at"], row["available_at"],
            nft_subject(row["chain"], row["collection"], token_id),
            dict(row["details"]),
        )
