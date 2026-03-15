"""
Range Filter Strategy — uses the Range Filter breakout signals directly.
"""
from __future__ import annotations
from typing import Optional
import pandas as pd
from .base import Strategy
from ..indicators.range_filter import range_filter
from ..engine.portfolio import Portfolio


class RangeFilterStrategy(Strategy):
    """
    Buy on confirmed long breakout; sell on confirmed short breakout.
    Optimised defaults for 5-min charts (per original Pine Script).
    """

    def __init__(self, period: int = 100, multiplier: float = 3.0):
        self.period = period
        self.multiplier = multiplier
        self._signals: Optional[pd.DataFrame] = None

    def prepare(self, data: pd.DataFrame) -> None:
        self._signals = range_filter(data["close"], self.period, self.multiplier)

    def on_bar(self, data: pd.DataFrame, portfolio: Portfolio) -> Optional[str]:
        if len(data) < self.period * 2:
            return None

        idx = data.index[-1]
        long_sig  = self._signals.loc[idx, "long_sig"]
        short_sig = self._signals.loc[idx, "short_sig"]

        if long_sig and portfolio.current_trade is None:
            return "buy"
        if short_sig and portfolio.current_trade is not None:
            return "sell"
        return None
