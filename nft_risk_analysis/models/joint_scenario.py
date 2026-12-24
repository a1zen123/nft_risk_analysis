"""M5: shared daily market paths and item-level liquidation scenarios."""

import numpy as np

from ._inputs import fraction, timestamp


def market_paths(volatilities, systemic, *, horizon_days, simulations, rng,
                 stress_multiplier=1.0):
    """Simulate zero-drift prices with correlated Gaussian log innovations.

    Each M3 one-day sigma is held constant over the horizon. M4 determines
    factor order, correlation and whether to apply the supplied stress scale.
    """
    names = systemic["factors"]
    if not names or len(set(names)) != len(names) or set(names) != set(volatilities):
        raise ValueError("M3 and M4 factor names must match")
    if min(simulations, horizon_days) < 1:
        raise ValueError("Positive simulation count and horizon required")
    if not np.isfinite(stress_multiplier) or stress_multiplier < 1:
        raise ValueError("Stress scale must be finite and at least one")
    sigma = np.array([volatilities[name]["daily_sigma"] for name in names], dtype=float)
    if not np.isfinite(sigma).all() or np.any(sigma < 0):
        raise ValueError("Invalid daily volatility")
    if systemic["regime"] == "stress":
        sigma *= stress_multiplier
    corr = np.asarray(systemic["correlation"], dtype=float)
    if (corr.shape != (len(names), len(names)) or not np.isfinite(corr).all()
            or not np.allclose(corr, corr.T) or not np.allclose(corr.diagonal(), 1)):
        raise ValueError("Invalid correlation matrix")
    shocks = rng.multivariate_normal(np.zeros(len(names)), corr,
                                     size=(simulations, horizon_days), check_valid="raise")
    growth = np.exp(np.cumsum(shocks * sigma - 0.5 * sigma**2, axis=1))
    return {name: growth[:, :, i] for i, name in enumerate(names)}


def joint_scenarios(holdings, volatilities, systemic, *, reporting_currency,
                    simulations=1000, seed=None, stress_multiplier=1.0):
    """Simulate one unit per holding. All starting marks use reporting currency.

    Each holding supplies M1 valuation, M2 liquidity and a collection factor
    in the payment currency. For foreign currency supply fx_factor and fx_spot
    in reporting units per payment unit. Sold proceeds stay in cash.
    """
    holdings = list(holdings)
    if not holdings or not reporting_currency:
        raise ValueError("Supply holdings and a reporting currency")
    reference = holdings[0]["liquidity"]
    horizon = reference["horizon_days"]
    cutoff = timestamp(reference["as_of"])
    rng = np.random.default_rng(seed)
    paths = market_paths(volatilities, systemic, horizon_days=horizon,
                         simulations=simulations, rng=rng, stress_multiplier=stress_multiplier)
    rows = np.arange(simulations)
    items = {}
    seen = set()
    total = np.zeros(simulations)
    locked = np.zeros(simulations)
    initial = 0.0
    for item in holdings:
        key = item["id"]
        value, liquidity = item["valuation"], item["liquidity"]
        identity = (value["chain"], value["collection"], value["token_id"])
        if key in items or identity in seen:
            raise ValueError("Duplicate holding")
        seen.add(identity)
        if (identity[:2] != (liquidity["chain"], liquidity["collection"])
                or timestamp(value["as_of"]) != cutoff
                or timestamp(liquidity["as_of"]) != cutoff
                or liquidity["horizon_days"] != horizon):
            raise ValueError("Mismatched market, cutoff or horizon")
        start = float(item["initial_value"])
        if not np.isfinite(start) or start <= 0:
            raise ValueError("Initial holding values must be finite and positive")
        fee = fraction(item.get("fee", 0))
        slippage = fraction(item.get("slippage", 0))
        markdown = fraction(item["markdown"])
        mass = np.zeros(horizon + 1)
        for day, probability in liquidity["sale_mass"].items():
            day = int(day)
            if not 1 <= day <= horizon:
                raise ValueError("Sale day outside horizon")
            mass[day] = fraction(probability)
        mass[0] = fraction(liquidity["no_sale_probability"])
        # Day zero is the no-sale outcome, marked on the last day.
        days = rng.choice(horizon + 1, simulations, p=mass)
        sold = days > 0
        index = np.where(sold, days, horizon) - 1
        samples = rng.choice(value["prices"], simulations, p=value["weights"])
        gross = samples * paths[item["collection_factor"]][rows, index]
        if value["currency"] != reporting_currency:
            spot = float(item["fx_spot"])
            if not np.isfinite(spot) or spot <= 0:
                raise ValueError("Expected positive FX spot")
            gross *= spot * paths[item["fx_factor"]][rows, index]
        proceeds = np.where(sold, gross * (1 - slippage) * (1 - fee), 0.0)
        inventory = np.where(sold, 0.0, gross * (1 - markdown))
        ending = proceeds + inventory
        total += ending
        locked += inventory
        initial += start
        items[key] = {"chain": identity[0], "collection": identity[1],
                      "token_id": identity[2], "initial_value": start,
                      "sale_day": days.tolist(), "cash": proceeds.tolist(),
                      "inventory": inventory.tolist(), "loss": (start - ending).tolist()}
    return {"as_of": reference["as_of"], "horizon_days": horizon,
            "currency": reporting_currency, "items": items,
            "portfolio": {"initial_value": initial, "ending_value": total.tolist(),
                          "inventory": locked.tolist(), "loss": (initial - total).tolist()}}
