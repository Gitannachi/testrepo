from abc import ABC, abstractmethod
from typing import Optional
import pandas as pd
from ..engine.portfolio import Portfolio


class Strategy(ABC):
    """
    Base class for all trading strategies.

    Subclasses must implement:
        prepare(data)  — precompute any indicators on the full dataset
        on_bar(data, portfolio)  — return a signal for the current bar
    """

    @abstractmethod
    def prepare(self, data: pd.DataFrame) -> None:
        """
        Called once before the backtest loop with the full OHLCV DataFrame.
        Use this to precompute indicator columns that will be sliced per bar.
        """

    @abstractmethod
    def on_bar(self, data: pd.DataFrame, portfolio: Portfolio) -> Optional[str]:
        """
        Called on each bar with data up to and including the current bar.

        Returns one of:
            "buy"    — open a long position
            "sell"   — close a long position
            "short"  — open a short position
            "cover"  — close a short position
            None     — do nothing
        """
