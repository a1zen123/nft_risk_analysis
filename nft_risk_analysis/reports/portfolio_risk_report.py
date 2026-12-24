"""R2: aggregate holdings on common M5 simulation paths."""

import numpy as np

from ._metrics import header, loss_metrics, probability_interval, vector
from .item_risk_report import item_vectors


def portfolio_risk_report(scenarios, *, portfolio_id=None, confidence=0.95):
    """Check M5 totals against the holdings before summarizing portfolio losses."""
    portfolio = scenarios["portfolio"]
    items = scenarios["items"]
    if not items:
        raise ValueError("A portfolio requires at least one holding")
    losses = vector(portfolio["loss"])
    size = len(losses)
    sold = np.zeros(size, dtype=int)
    cash = np.zeros(size)
    locked = np.zeros(size)
    marks = {}
    for key, item in items.items():
        initial, _, proceeds, inventory, days = item_vectors(item, scenarios["horizon_days"], size)
        marks[key] = initial
        sold += days > 0
        cash += proceeds
        locked += inventory

    start = sum(marks.values())
    if not np.isclose(start, float(portfolio["initial_value"]), rtol=1e-9, atol=1e-10):
        raise ValueError("Initial portfolio mark differs from the sum of holdings")
    for field, expected in (("loss", start - (cash + locked)),
                            ("ending_value", cash + locked), ("inventory", locked)):
        actual = vector(portfolio[field], size)
        if not np.allclose(actual, expected, rtol=1e-9, atol=start * 1e-12):
            raise ValueError(f"Portfolio {field} differs from aligned item outcomes")
    weights = {key: mark / start for key, mark in marks.items()}
    concentration = sum(weight**2 for weight in weights.values())
    return {
        "initial_weights": weights,
        "largest_holding_weight": max(weights.values()),
        "holding_hhi": concentration,
        "effective_holdings": 1 / concentration,
        "capital_locked_p95": float(np.quantile(locked, 0.95, method="inverted_cdf")),
        "all_sold_interval_95": probability_interval(sold == len(items)),
        "none_sold_interval_95": probability_interval(sold == 0),
        **header(scenarios),
        "portfolio_id": portfolio_id,
        "holdings": len(items),
        "initial_value": start,
        **loss_metrics(losses, confidence),
        "mean_cash": float(cash.mean()),
        "mean_ending_value": float((cash + locked).mean()),
        "mean_capital_locked": float(locked.mean()),
        "mean_items_sold": float(sold.mean()),
        "probability_all_sold": float(np.mean(sold == len(items))),
        "probability_none_sold": float(np.mean(sold == 0)),
    }
