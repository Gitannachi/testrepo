from __future__ import annotations
import pandas as pd
from .portfolio import Portfolio
from ..strategies.base import Strategy


class Backtester:
    """
    Bar-by-bar backtesting engine.

    Usage:
        bt = Backtester(strategy, data, initial_capital=10_000)
        results = bt.run()
    """

    def __init__(
        self,
        strategy: Strategy,
        data: pd.DataFrame,
        initial_capital: float = 10_000.0,
        position_size_pct: float = 1.0,
        commission_pct: float = 0.001,   # 0.1% per side
    ):
        """
        Args:
            strategy:           A Strategy subclass instance (already has data attached).
            data:               OHLCV DataFrame with datetime index.
            initial_capital:    Starting equity.
            position_size_pct:  Fraction of available cash to deploy per trade.
            commission_pct:     One-way commission as a decimal fraction.
        """
        self.strategy = strategy
        self.data = data.copy()
        self.commission_pct = commission_pct
        self.portfolio = Portfolio(initial_capital, position_size_pct)

    def run(self) -> dict:
        """Execute the backtest bar-by-bar and return results dict."""
        self.strategy.prepare(self.data)

        for i, (ts, row) in enumerate(self.data.iterrows()):
            # Build a slice of data up to and including bar i (no lookahead)
            bar_data = self.data.iloc[: i + 1]
            price = row["close"]

            signal = self.strategy.on_bar(bar_data, self.portfolio)

            if signal == "buy" and self.portfolio.current_trade is None:
                fill_price = price * (1 + self.commission_pct)
                self.portfolio.open_position(ts, fill_price, "long")

            elif signal == "sell" and self.portfolio.current_trade is not None:
                fill_price = price * (1 - self.commission_pct)
                self.portfolio.close_position(ts, fill_price)

            elif signal == "short" and self.portfolio.current_trade is None:
                fill_price = price * (1 - self.commission_pct)
                self.portfolio.open_position(ts, fill_price, "short")

            elif signal == "cover" and self.portfolio.current_trade is not None:
                fill_price = price * (1 + self.commission_pct)
                self.portfolio.close_position(ts, fill_price)

            self.portfolio.snapshot_equity(price)

        # Close any lingering open position at last bar price
        if self.portfolio.current_trade is not None:
            last_ts = self.data.index[-1]
            last_price = self.data["close"].iloc[-1]
            self.portfolio.close_position(last_ts, last_price)

        from ..metrics.performance import PerformanceMetrics
        metrics = PerformanceMetrics(
            self.portfolio.equity_curve,
            self.portfolio.trades,
            self.portfolio.initial_capital,
        )

        return {
            "summary": self.portfolio.summary(),
            "metrics": metrics.compute(),
            "trades": self.portfolio.trades,
            "equity_curve": pd.Series(
                self.portfolio.equity_curve, index=self.data.index
            ),
        }
