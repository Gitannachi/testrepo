import numpy as np
import pandas as pd


def sma(series: pd.Series, period: int) -> pd.Series:
    """Simple Moving Average."""
    return series.rolling(window=period).mean()


def ema(series: pd.Series, period: int) -> pd.Series:
    """Exponential Moving Average."""
    return series.ewm(span=period, adjust=False).mean()


def wma(series: pd.Series, period: int) -> pd.Series:
    """Weighted Moving Average (linearly weighted)."""
    weights = np.arange(1, period + 1, dtype=float)

    def _wma(x):
        return np.dot(x, weights) / weights.sum()

    return series.rolling(window=period).apply(_wma, raw=True)


def hull_ma(series: pd.Series, period: int) -> pd.Series:
    """
    Hull Moving Average — reduces lag while maintaining smoothness.
    Formula: WMA(2 * WMA(n/2) − WMA(n), sqrt(n))
    """
    half = max(1, period // 2)
    sqrt_period = max(1, int(np.sqrt(period)))
    return wma(2 * wma(series, half) - wma(series, period), sqrt_period)
