from collections import defaultdict
from datetime import datetime
import json


def _timestamp(value):
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError("D4 requires timezone-aware timestamps")
    return timestamp


def data_quality(records, *, as_of, max_market_age=None):
    """Audit a batch of normalized D1–D3 records as of a historical cutoff."""
    cutoff = _timestamp(as_of)
    if max_market_age is not None and max_market_age.total_seconds() <= 0:
        raise ValueError("max_market_age must be a positive timedelta")

    unique = {}
    excluded_after_cutoff = 0
    duplicates = 0
    for record in records:
        if record["schema_version"] != 1 or record["engine"] not in {"D1", "D2", "D3"}:
            raise ValueError("D4 expects version 1 records from D1, D2 or D3")
        observed = _timestamp(record["observed_at"])
        available = _timestamp(record["available_at"])
        if available < observed:
            raise ValueError("Availability cannot precede observation")
        if available > cutoff:
            excluded_after_cutoff += 1
            continue

        # A reimport can change availability without changing the observation.
        content = {key: value for key, value in record.items() if key != "available_at"}
        fingerprint = json.dumps(content, sort_keys=True, allow_nan=False)
        previous = unique.get(fingerprint)
        if previous is not None:
            duplicates += 1
        if previous is None or available < _timestamp(previous["available_at"]):
            unique[fingerprint] = record

    clean = []
    by_source_id = defaultdict(list)
    by_transaction = defaultdict(lambda: {"sale": [], "transfer": []})
    latest_market_time = {}
    # Stable row indices let audit links refer to the exact returned records.
    for index, (_, record) in enumerate(sorted(unique.items())):
        engine, kind = record["engine"], record["kind"]
        subject, data = record["subject"], record["data"]
        flags = []
        clean.append({**record, "quality_flags": flags})
        by_source_id[(engine, kind, record["source"], record["source_id"])].append(index)

        if (engine, kind) in {("D1", "sale"), ("D2", "transfer")}:
            nft_transaction = (subject["chain"], subject["collection"],
                               subject.get("token_id"), data.get("tx_hash"))
            if all(nft_transaction):
                by_transaction[nft_transaction][kind].append(index)

        if (engine, kind) == ("D1", "sale"):
            buyer, seller = data.get("buyer"), data.get("seller")
            if buyer and buyer == seller:
                flags.append("same_buyer_and_seller")

        if engine == "D3":
            series = (record["source"], kind, subject["series_id"], data["unit"])
            observed = _timestamp(record["observed_at"])
            latest_market_time[series] = max(observed, latest_market_time.get(series, observed))

    for indices in by_source_id.values():
        if len(indices) > 1:
            for index in indices:
                clean[index]["quality_flags"].append("source_id_conflict")

    links = []
    for _, events in sorted(by_transaction.items()):
        sales, transfers = events["sale"], events["transfer"]
        if len(sales) == 1 and len(transfers) == 1:
            links.append({"sale_row": sales[0], "transfer_row": transfers[0]})
        elif sales and transfers:
            for index in sales + transfers:
                clean[index]["quality_flags"].append("ambiguous_sale_transfer_match")

    stale_series = []
    if max_market_age is not None:
        for (source, kind, series_id, unit), observed in sorted(latest_market_time.items()):
            if cutoff - observed > max_market_age:
                stale_series.append({
                    "source": source, "kind": kind, "series_id": series_id,
                    "unit": unit, "last_observed_at": observed.isoformat(),
                })

    return {
        "records": clean,
        "sale_transfer_links": links,
        "stale_market_series": stale_series,
        "duplicates_removed": duplicates,
        "excluded_after_cutoff": excluded_after_cutoff,
    }
