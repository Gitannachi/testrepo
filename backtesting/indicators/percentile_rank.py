"""
Percentile Nearest Rank — Python port of LuxAlgo Pine Script.
Returns the value at a given percentile within a rolling window.
"""
import numpy as np
import pandas as pd


def percentile_nearest_rank(
    src: pd.Series,
    length: int = 15,
    pct: float = 50.0,
) -> pd.Series:
    """
    Rolling percentile using the nearest-rank method.

    Args:
        src:    Price series (typically close).
        length: Lookback window.
        pct:    Percentile to compute (0–100).

    Returns:
        Series of percentile values aligned with src.
    """
    # Nearest rank: index = round(p/100 * length) - 1, clamped to [0, length-1]
    rank_index = max(0, min(length - 1, round(pct / 100 * length) - 1))

    def _pnr(window: np.ndarray) -> float:
        sorted_w = np.sort(window)
        return sorted_w[rank_index]

    return src.rolling(window=length).apply(_pnr, raw=True).rename("pnr")
