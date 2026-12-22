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
