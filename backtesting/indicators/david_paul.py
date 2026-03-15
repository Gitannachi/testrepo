"""
Tribute to David Paul — Python port of @LOKEN94 Pine Script.
Uses SMA 21/55/89 (Fibonacci MAs) to define bull/bear regimes
and generate entry zone levels.
"""
import pandas as pd
from .moving_averages import sma


def david_paul_signals(
    close: pd.Series,
    p1: int = 21,
    p2: int = 55,
    p3: int = 89,
) -> pd.DataFrame:
    """
    Compute David Paul MA signals.

    Returns a DataFrame with columns:
        ma21, ma55, ma89  — the three SMAs
        ama               — average of the three MAs (trend anchor)
        bull              — True when close is above all three MAs
        bear              — True when close is below all three MAs
        highest_ma        — highest of the three MAs on that bar
        lowest_ma         — lowest of the three MAs on that bar
        ideal_long_entry  — low of the bar where bull regime starts
        ideal_short_entry — high of the bar where bear regime starts
        real_long_entry   — highest_ma at bull regime start
        real_short_entry  — lowest_ma at bear regime start
        long_signal       — True on the bar the bull regime begins (buy trigger)
        short_signal      — True on the bar the bear regime begins (sell/short trigger)
    """
    ma21 = sma(close, p1)
    ma55 = sma(close, p2)
    ma89 = sma(close, p3)
    ama  = (ma21 + ma55 + ma89) / 3

    bull = (close >= ma21) & (close >= ma55) & (close >= ma89)
    bear = (close <  ma21) & (close <  ma55) & (close <  ma89)

    highest_ma = pd.concat([ma21, ma55, ma89], axis=1).max(axis=1)
    lowest_ma  = pd.concat([ma21, ma55, ma89], axis=1).min(axis=1)

    bull_shift = bull.shift(1).fillna(False)
    bear_shift = bear.shift(1).fillna(False)

    # Long signal: first bar of bull regime
    long_signal  = bull & ~bull_shift
    # Short signal: first bar of bear regime
    short_signal = bear & ~bear_shift

    # Entry price levels
    ideal_long_entry  = close.index.to_series().apply(
        lambda idx: close.loc[idx] if long_signal.loc[idx] else float("nan")
    )
    ideal_short_entry = close.index.to_series().apply(
        lambda idx: close.loc[idx] if short_signal.loc[idx] else float("nan")
    )
    real_long_entry  = highest_ma.where(long_signal)
    real_short_entry = lowest_ma.where(short_signal)

    return pd.DataFrame({
        "ma21":               ma21,
        "ma55":               ma55,
        "ma89":               ma89,
        "ama":                ama,
        "bull":               bull,
        "bear":               bear,
        "highest_ma":         highest_ma,
        "lowest_ma":          lowest_ma,
        "ideal_long_entry":   ideal_long_entry,
        "ideal_short_entry":  ideal_short_entry,
        "real_long_entry":    real_long_entry,
        "real_short_entry":   real_short_entry,
        "long_signal":        long_signal,
        "short_signal":       short_signal,
    })
