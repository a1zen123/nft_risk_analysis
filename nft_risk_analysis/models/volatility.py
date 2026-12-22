"""M3: one-day volatility forecasts from daily log returns in decimal units."""

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


def log_returns(prices):
    """Use consecutive daily closes, oldest first, with no gaps."""
    prices = np.asarray(prices, dtype=float)
    if prices.ndim != 1 or len(prices) < 2 or not np.isfinite(prices).all() or min(prices) <= 0:
        raise ValueError("Expected finite positive daily prices")
    return np.diff(np.log(prices))


def _variance(y, alpha, beta):
    # Variance targeting on unit-variance returns, including one forecast step.
    variance = np.ones(len(y) + 1)
    for i, shock in enumerate(y):
        variance[i + 1] = 1 - alpha - beta + alpha * shock**2 + beta * variance[i]
    return variance


def volatility(returns):
    """Fit a constant-mean GARCH(1,1) by Gaussian quasi-likelihood."""
    x = np.asarray(returns, dtype=float)
    if x.ndim != 1 or len(x) < 30 or not np.isfinite(x).all() or x.std() == 0:
        raise ValueError("Supply at least 30 finite, varying daily returns")
    scale = x.std()
    y = (x - x.mean()) / scale

    def objective(params):
        variance = _variance(y, *params)[:-1]
        if np.any(variance <= 0):
            return 1e20
        return np.mean(np.log(variance) + y**2 / variance)

    fit = minimize(objective, [0.08, 0.88], method="SLSQP",
                   bounds=[(0, 0.999)] * 2,
                   constraints={"type": "ineq", "fun": lambda p: 0.999 - sum(p)})
    if not fit.success:
        raise ValueError(f"GARCH fitting failed: {fit.message}")
    alpha, beta = fit.x
    sigma = np.sqrt(_variance(y, alpha, beta)) * scale
    return {"alpha": float(alpha), "beta": float(beta),
            "omega": float((1 - alpha - beta) * scale**2),
            "daily_sigma": float(sigma[-1]), "history": sigma[:-1].tolist()}
