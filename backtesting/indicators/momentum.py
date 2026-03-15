import pandas as pd


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index."""
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(com=period - 1, adjust=False).mean()
    avg_loss = loss.ewm(com=period - 1, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, float("inf"))
    return 100 - (100 / (1 + rs))


# Color thresholds matching the rainbow candle scheme visible in the chart.
# Each bucket maps an RSI range to a descriptive color label.
_RSI_COLORS = [
    (80, "violet"),
    (70, "blue"),
    (60, "cyan"),
    (55, "teal"),
    (50, "green"),
    (45, "yellow-green"),
    (40, "yellow"),
    (30, "orange"),
    (20, "red"),
    (0,  "pink"),
]


def candle_color(close: pd.Series, rsi_period: int = 14) -> pd.Series:
    """
    Assign a momentum color label to each candle based on RSI value.
    Returns a Series of color label strings aligned with `close`.
    """
    r = rsi(close, rsi_period)

    def _color(val):
        if pd.isna(val):
            return None
        for threshold, label in _RSI_COLORS:
            if val >= threshold:
                return label
        return "pink"

    return r.map(_color)
