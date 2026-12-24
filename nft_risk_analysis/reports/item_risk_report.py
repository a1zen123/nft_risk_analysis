"""R1: summarize one NFT over the full set of joint paths."""

import numpy as np

from ._metrics import header, loss_metrics, probability_interval, vector


def item_vectors(item, horizon, size=None):
    loss = vector(item["loss"], size)
    cash = vector(item["cash"], loss.size)
    inventory = vector(item["inventory"], loss.size)
    days = vector(item["sale_day"], loss.size)
    if (np.any(days < 0) or np.any(days > horizon) or np.any(days != np.floor(days))
            or np.any(cash < 0) or np.any(inventory < 0)
            or np.any(cash[days == 0]) or np.any(inventory[days > 0])):
        raise ValueError("Invalid sale day, cash or unsold inventory")
    # Earlier M5 outputs supplied the starting mark only implicitly.
    implied = loss + cash + inventory
    initial = float(item.get("initial_value", implied[0]))
    if initial <= 0 or not np.isfinite(initial) or not np.allclose(
            implied, initial, rtol=1e-9, atol=1e-10):
        raise ValueError("Inconsistent initial item value across scenarios")
    return initial, loss, cash, inventory, days


def item_risk_report(scenarios, item_id, *, confidence=0.95):
    """Return a JSON-ready report. Day zero denotes inventory held at horizon."""
    item = scenarios["items"][item_id]
    initial, loss, cash, inventory, days = item_vectors(item, scenarios["horizon_days"])
    sold = days > 0
    return {
        **header(scenarios),
        "item_id": item_id,
        **{key: item[key] for key in ("chain", "collection", "token_id") if key in item},
        "initial_value": initial,
        **loss_metrics(loss, confidence),
        "sale_probability_interval_95": probability_interval(sold),
        "probability_of_sale": float(sold.mean()),
        "mean_days_if_sold": float(days[sold].mean()) if sold.any() else None,
        "mean_cash": float(cash.mean()),
        "mean_capital_locked": float(inventory.mean()),
        "mean_ending_value": float((cash + inventory).mean()),
    }
