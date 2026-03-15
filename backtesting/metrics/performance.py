from __future__ import annotations
import math
from typing import List
import numpy as np
from ..engine.portfolio import Trade


class PerformanceMetrics:
    def __init__(
        self,
        equity_curve: List[float],
        trades: List[Trade],
        initial_capital: float,
        risk_free_rate: float = 0.0,
        periods_per_year: int = 252,
    ):
        self.equity = equity_curve
        self.trades = [t for t in trades if not t.is_open]
        self.initial_capital = initial_capital
        self.rfr = risk_free_rate
        self.ppy = periods_per_year

    def compute(self) -> dict:
        eq = np.array(self.equity, dtype=float)
        returns = np.diff(eq) / eq[:-1] if len(eq) > 1 else np.array([])

        total_return = (eq[-1] / self.initial_capital - 1) * 100 if len(eq) else 0
        cagr = self._cagr(eq)
        sharpe = self._sharpe(returns)
        max_dd, max_dd_pct = self._max_drawdown(eq)
        calmar = abs(cagr / max_dd_pct) if max_dd_pct != 0 else 0

        wins  = [t for t in self.trades if t.pnl > 0]
        losses = [t for t in self.trades if t.pnl <= 0]
        win_rate = len(wins) / len(self.trades) if self.trades else 0
        avg_win  = np.mean([t.pnl for t in wins])   if wins   else 0
        avg_loss = np.mean([t.pnl for t in losses]) if losses else 0
        profit_factor = (
            sum(t.pnl for t in wins) / abs(sum(t.pnl for t in losses))
            if losses and sum(t.pnl for t in losses) != 0 else float("inf")
        )

        return {
            "total_return_pct":  round(total_return, 2),
            "cagr_pct":          round(cagr * 100, 2),
            "sharpe_ratio":      round(sharpe, 3),
            "calmar_ratio":      round(calmar, 3),
            "max_drawdown":      round(max_dd, 2),
            "max_drawdown_pct":  round(max_dd_pct * 100, 2),
            "num_trades":        len(self.trades),
            "win_rate_pct":      round(win_rate * 100, 2),
            "avg_win":           round(avg_win, 2),
            "avg_loss":          round(avg_loss, 2),
            "profit_factor":     round(profit_factor, 3),
        }

    def _cagr(self, eq: np.ndarray) -> float:
        if len(eq) < 2 or eq[0] == 0:
            return 0.0
        n_years = len(eq) / self.ppy
        return (eq[-1] / eq[0]) ** (1 / n_years) - 1 if n_years > 0 else 0.0

    def _sharpe(self, returns: np.ndarray) -> float:
        if len(returns) < 2:
            return 0.0
        excess = returns - self.rfr / self.ppy
        std = np.std(excess, ddof=1)
        return (np.mean(excess) / std * math.sqrt(self.ppy)) if std != 0 else 0.0

    def _max_drawdown(self, eq: np.ndarray):
        if len(eq) == 0:
            return 0.0, 0.0
        peak = np.maximum.accumulate(eq)
        dd = peak - eq
        dd_pct = dd / peak
        return float(np.max(dd)), float(np.max(dd_pct))
