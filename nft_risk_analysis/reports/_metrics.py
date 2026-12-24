"""Shared empirical statistics for equally weighted M5 scenarios."""

from decimal import Decimal

import numpy as np


def vector(values, size=None):
    array = np.asarray(values, dtype=float)
    if (array.ndim != 1 or not array.size or not np.isfinite(array).all()
            or (size is not None and array.size != size)):
        raise ValueError("Expected finite, nonempty, aligned scenario vectors")
    return array


def loss_metrics(loss, confidence):
    """Inverse empirical CDF and mean of the worst exact tail mass."""
    if not 0 < confidence < 1:
        raise ValueError("Confidence must lie strictly between zero and one")
    ordered = np.sort(vector(loss))[::-1]
    # Avoid moving the quantile by one scenario at an integral tail boundary.
    tail = (1 - Decimal(str(confidence))) * len(ordered)
    whole = int(tail)
    remainder = float(tail - whole)
    var = float(ordered[whole])
    shortfall = (float(ordered[:whole].sum()) + remainder * var) / float(tail)
    standard_deviation = float(ordered.std(ddof=1)) if len(ordered) > 1 else None
    return {
        "loss_std": standard_deviation,
        "mean_loss_se": standard_deviation / len(ordered)**0.5 if standard_deviation is not None else None,
        "loss_probability_interval_95": probability_interval(ordered > 0),
        "scenarios": len(ordered),
        "confidence": float(confidence),
        "probability_of_loss": float(np.mean(ordered > 0)),
        "mean_loss": float(ordered.mean()),
        "var": var,
        "expected_shortfall": shortfall,
    }


def header(scenarios):
    return {key: scenarios[key] for key in ("as_of", "horizon_days", "currency")}


def probability_interval(events):
    """95% Wilson interval for a simulated binary event under IID draws."""
    z = 1.959963984540054
    n = len(events)
    p = float(np.mean(events))
    denominator = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denominator
    width = z * (p * (1 - p) / n + z**2 / (4 * n**2))**0.5 / denominator
    return [max(0.0, center - width), min(1.0, center + width)]
