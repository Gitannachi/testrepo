from __future__ import annotations
from typing import Optional
import pandas as pd
from .base import Strategy
from ..indicators.moving_averages import sma, hull_ma, ema
from ..engine.portfolio import Portfolio


class MACrossoverStrategy(Strategy):
    """
    Classic dual-MA crossover strategy.
    Buy when fast MA crosses above slow MA; sell on the cross below.
    """

    def __init__(self, fast: int = 50, slow: int = 200, ma_type: str = "sma"):
        """
        Args:
            fast:     Fast MA period.
            slow:     Slow MA period.
            ma_type:  "sma", "ema", or "hull"
        """
        self.fast = fast
        self.slow = slow
        self.ma_type = ma_type
        self._data: Optional[pd.DataFrame] = None

    def _ma(self, series: pd.Series, period: int) -> pd.Series:
        if self.ma_type == "ema":
            return ema(series, period)
        if self.ma_type == "hull":
            return hull_ma(series, period)
        return sma(series, period)

    def prepare(self, data: pd.DataFrame) -> None:
        self._data = data.copy()
        self._data["fast_ma"] = self._ma(data["close"], self.fast)
        self._data["slow_ma"] = self._ma(data["close"], self.slow)

    def on_bar(self, data: pd.DataFrame, portfolio: Portfolio) -> Optional[str]:
        if len(data) < self.slow + 1:
            return None

        idx = data.index[-1]
        prev_idx = data.index[-2]

        fast_now = self._data.loc[idx, "fast_ma"]
        slow_now = self._data.loc[idx, "slow_ma"]
        fast_prev = self._data.loc[prev_idx, "fast_ma"]
        slow_prev = self._data.loc[prev_idx, "slow_ma"]

        if pd.isna(fast_now) or pd.isna(slow_now):
            return None

        # Golden cross → buy
        if fast_prev <= slow_prev and fast_now > slow_now:
            return "buy"
        # Death cross → sell
        if fast_prev >= slow_prev and fast_now < slow_now:
            return "sell"
        return None


class DavidPaulStrategy(Strategy):
    """
    Python port of the 'Tribute to David Paul' Pine Script indicator.

    Bull entry: close crosses above all three SMAs (21, 55, 89).
    Bear entry: close crosses below all three SMAs.

    Uses the AMA (average of 3 MAs) as the trend anchor.
    """

    def __init__(self, p1: int = 21, p2: int = 55, p3: int = 89):
        self.p1, self.p2, self.p3 = p1, p2, p3
        self._data: Optional[pd.DataFrame] = None

    def prepare(self, data: pd.DataFrame) -> None:
        d = data.copy()
        d["ma21"] = sma(d["close"], self.p1)
        d["ma55"] = sma(d["close"], self.p2)
        d["ma89"] = sma(d["close"], self.p3)
        d["ama"]  = (d["ma21"] + d["ma55"] + d["ma89"]) / 3

        # Bull = close above ALL three MAs
        d["bull"] = (d["close"] >= d["ma21"]) & (d["close"] >= d["ma55"]) & (d["close"] >= d["ma89"])
        # Bear = close below ALL three MAs
        d["bear"] = (d["close"] < d["ma21"]) & (d["close"] < d["ma55"]) & (d["close"] < d["ma89"])

        self._data = d

    def on_bar(self, data: pd.DataFrame, portfolio: Portfolio) -> Optional[str]:
        if len(data) < self.p3 + 1:
            return None

        idx  = data.index[-1]
        prev = data.index[-2]

        bull_now  = self._data.loc[idx,  "bull"]
        bull_prev = self._data.loc[prev, "bull"]
        bear_now  = self._data.loc[idx,  "bear"]
        bear_prev = self._data.loc[prev, "bear"]

        # Transition into bull → buy signal
        if bull_now and not bull_prev and portfolio.current_trade is None:
            return "buy"

        # Transition into bear while long → sell signal
        if bear_now and not bear_prev and portfolio.current_trade is not None:
            return "sell"

        return None
