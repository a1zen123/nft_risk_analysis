"""M4: dependence and downside indicators on aligned daily log returns."""

import numpy as np


def rolling_correlations(returns, *, window=30):
    """Columns are named factors. All sequences must share the same daily dates."""
    if not isinstance(window, int) or window < 3 or not returns:
        raise ValueError("Supply named factors and a window of at least three days")
    values = np.column_stack(list(returns.values())).astype(float)
    if values.shape[1] != len(returns) or len(values) < window or not np.isfinite(values).all():
        raise ValueError("Expected aligned, finite daily observations")
    history = []
    for end in range(window, len(values) + 1):
        block = values[end - window:end]
        if np.any(np.ptp(block, axis=0) == 0):
            raise ValueError("Constant factor in correlation window")
        matrix = np.atleast_2d(np.corrcoef(block.T))
        history.append(matrix.tolist())
    return history


def systemic_risk(returns, *, window=30, tail=0.1, stress_quantile=0.9):
    """Estimate next-day tail frequencies and classify recent aggregate volatility.

    Stress compares current equal-weight volatility with prior rolling windows.
    Spillovers measure conditional association and include the trigger count.
    """
    if not 0 < tail < 0.5 or not 0.5 < stress_quantile < 1:
        raise ValueError("Invalid tail or stress quantile")
    history = rolling_correlations(returns, window=window)
    names = list(returns)
    values = np.column_stack(list(returns.values())).astype(float)
    if len(values) < 2 * window:
        raise ValueError("Supply at least two windows of returns")
    # Estimate historical thresholds without the current window.
    thresholds = np.quantile(values[:-window], tail, axis=0)
    downside = values <= thresholds
    spillovers = {}
    for i, name in enumerate(names):
        triggers = downside[:-1, i]
        conditional = downside[1:][triggers]
        spillovers[name] = {
            "triggers": int(triggers.sum()),
            "next_day_probability": {
                other: float(conditional[:, j].mean()) if len(conditional) else None
                for j, other in enumerate(names) if j != i
            },
        }
    market = values.mean(axis=1)
    windows = np.lib.stride_tricks.sliding_window_view(market, window)
    risk = windows.std(axis=1)
    threshold = np.quantile(risk[:-window], stress_quantile)
    return {"factors": names, "correlation": history[-1],
            "rolling_correlations": history, "spillovers": spillovers,
            "market_sigma": float(risk[-1]), "stress_threshold": float(threshold),
            "regime": "stress" if risk[-1] > threshold else "normal"}
