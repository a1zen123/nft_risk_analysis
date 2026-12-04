"""Shared schema and validation for data engine observations."""

from datetime import datetime, timezone
from decimal import Decimal


def utc(value):
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if timestamp.utcoffset() is None:
        raise ValueError("Timestamps must include a UTC offset")
    return timestamp.astimezone(timezone.utc).isoformat()


def number(value):
    if value is None:
        return None
    if isinstance(value, (float, bool)):
        raise ValueError("Use decimal strings or integers for numeric input")
    result = Decimal(value)
    if not result.is_finite() or result < 0:
        raise ValueError("Expected a finite, nonnegative number")
    return format(result, "f")


def observation(engine, kind, source, source_id, observed_at,
                available_at, subject, data):
    if not all((source, source_id, kind)) or not all(subject.values()):
        raise ValueError("Source, record ID, type and subject are required")
    observed_at, available_at = utc(observed_at), utc(available_at)
    if datetime.fromisoformat(available_at) < datetime.fromisoformat(observed_at):
        raise ValueError("Availability cannot precede observation")
    return {
        "schema_version": 1,
        "engine": engine,
        "kind": kind,
        "source": source,
        "source_id": source_id,
        "observed_at": observed_at,
        "available_at": available_at,
        "subject": subject,
        "data": data,
    }


def nft_subject(chain, collection, token_id):
    subject = {"chain": chain, "collection": collection}
    if token_id is not None:
        subject["token_id"] = str(token_id)
    return subject
