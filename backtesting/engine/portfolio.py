from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
import pandas as pd


@dataclass
class Trade:
    entry_date: pd.Timestamp
    entry_price: float
    direction: str          # "long" or "short"
    size: float             # number of units
    exit_date: Optional[pd.Timestamp] = None
    exit_price: Optional[float] = None

    @property
    def is_open(self) -> bool:
        return self.exit_date is None

    @property
    def pnl(self) -> float:
        if self.is_open:
            return 0.0
        multiplier = 1 if self.direction == "long" else -1
        return multiplier * (self.exit_price - self.entry_price) * self.size

    @property
    def pnl_pct(self) -> float:
        if self.is_open:
            return 0.0
        multiplier = 1 if self.direction == "long" else -1
        return multiplier * (self.exit_price - self.entry_price) / self.entry_price


class Portfolio:
    """Tracks cash, open position, and closed trades."""

    def __init__(self, initial_capital: float = 10_000.0, position_size_pct: float = 1.0):
        """
        Args:
            initial_capital:    Starting cash in account currency.
            position_size_pct:  Fraction of capital to deploy per trade (0–1).
        """
        self.initial_capital = initial_capital
        self.position_size_pct = position_size_pct

        self.cash = initial_capital
        self.current_trade: Optional[Trade] = None
        self.trades: List[Trade] = []
        self.equity_curve: List[float] = []

    # ------------------------------------------------------------------
    # Order helpers
    # ------------------------------------------------------------------

    def open_position(self, date: pd.Timestamp, price: float, direction: str) -> None:
        if self.current_trade is not None:
            return  # already in a trade
        capital_to_deploy = self.cash * self.position_size_pct
        size = capital_to_deploy / price
        self.cash -= capital_to_deploy
        self.current_trade = Trade(
            entry_date=date,
            entry_price=price,
            direction=direction,
            size=size,
        )

    def close_position(self, date: pd.Timestamp, price: float) -> None:
        if self.current_trade is None:
            return
        t = self.current_trade
        t.exit_date = date
        t.exit_price = price
        proceeds = t.size * price if t.direction == "long" else t.size * (2 * t.entry_price - price)
        self.cash += proceeds
        self.trades.append(t)
        self.current_trade = None

    # ------------------------------------------------------------------
    # Equity snapshot (call once per bar)
    # ------------------------------------------------------------------

    def snapshot_equity(self, current_price: float) -> float:
        equity = self.cash
        if self.current_trade is not None:
            t = self.current_trade
            if t.direction == "long":
                equity += t.size * current_price
            else:
                equity += t.size * (2 * t.entry_price - current_price)
        self.equity_curve.append(equity)
        return equity

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------

    def summary(self) -> dict:
        closed = [t for t in self.trades if not t.is_open]
        total_pnl = sum(t.pnl for t in closed)
        wins = [t for t in closed if t.pnl > 0]
        return {
            "initial_capital": self.initial_capital,
            "final_equity": self.equity_curve[-1] if self.equity_curve else self.initial_capital,
            "total_return_pct": (self.equity_curve[-1] / self.initial_capital - 1) * 100 if self.equity_curve else 0,
            "total_pnl": total_pnl,
            "num_trades": len(closed),
            "win_rate": len(wins) / len(closed) if closed else 0,
        }
