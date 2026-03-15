"""
Range Filter — Python port of @DonovanWall / @guikroth / @tvenn Pine Script.
Detects directional breakouts using a smoothed volatility band.
"""
import numpy as np
import pandas as pd


def _smooth_range(src: pd.Series, period: int, multiplier: float) -> pd.Series:
    """Smoothed Average Range (smrng in Pine)."""
    wper = period * 2 - 1
    avrng = src.diff().abs().ewm(span=period, adjust=False).mean()
    return avrng.ewm(span=wper, adjust=False).mean() * multiplier


def range_filter(
    src: pd.Series,
    period: int = 100,
    multiplier: float = 3.0,
) -> pd.DataFrame:
    """
    Compute the Range Filter and its directional signals.

    Returns a DataFrame with columns:
        filt      — the range filter line
        hband     — upper target band
        lband     — lower target band
        upward    — bars since last upward turn (0 if downward)
        downward  — bars since last downward turn (0 if upward)
        long_sig  — True on a confirmed long breakout bar
        short_sig — True on a confirmed short breakout bar
    """
    smrng = _smooth_range(src, period, multiplier)

    # Build range filter iteratively (stateful — requires loop)
    filt_vals = np.full(len(src), np.nan)
    for i in range(len(src)):
        x = src.iloc[i]
        r = smrng.iloc[i]
        if np.isnan(r):
            filt_vals[i] = x
            continue
        prev = filt_vals[i - 1] if i > 0 else x
        if x > prev:
            filt_vals[i] = max(prev, x - r)
        else:
            filt_vals[i] = min(prev, x + r)

    filt = pd.Series(filt_vals, index=src.index, name="filt")

    # Directional counters
    upward   = pd.Series(0.0, index=src.index)
    downward = pd.Series(0.0, index=src.index)
    for i in range(1, len(filt)):
        if filt.iloc[i] > filt.iloc[i - 1]:
            upward.iloc[i]   = upward.iloc[i - 1] + 1
            downward.iloc[i] = 0
        elif filt.iloc[i] < filt.iloc[i - 1]:
            downward.iloc[i] = downward.iloc[i - 1] + 1
            upward.iloc[i]   = 0
        else:
            upward.iloc[i]   = upward.iloc[i - 1]
            downward.iloc[i] = downward.iloc[i - 1]

    hband = filt + smrng
    lband = filt - smrng

    # Raw long/short conditions (same bar)
    long_raw  = ((src > filt) & (upward   > 0))
    short_raw = ((src < filt) & (downward > 0))

    # Confirmed signals: only on regime change (CondIni flip)
    cond_ini = pd.Series(0, index=src.index)
    for i in range(1, len(cond_ini)):
        if long_raw.iloc[i]:
            cond_ini.iloc[i] = 1
        elif short_raw.iloc[i]:
            cond_ini.iloc[i] = -1
        else:
            cond_ini.iloc[i] = cond_ini.iloc[i - 1]

    long_sig  = long_raw  & (cond_ini.shift(1) == -1)
    short_sig = short_raw & (cond_ini.shift(1) ==  1)

    return pd.DataFrame({
        "filt":      filt,
        "hband":     hband,
        "lband":     lband,
        "upward":    upward,
        "downward":  downward,
        "long_sig":  long_sig,
        "short_sig": short_sig,
    })
