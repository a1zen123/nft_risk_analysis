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
