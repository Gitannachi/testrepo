"""
Main backtest runner — compare all ported indicators on 1-min data.

Usage:
    python run_backtest.py --ticker LUPIN.NS --start 2024-01-01 --end 2024-12-31
    python run_backtest.py --csv data/LUPIN_1min.csv
"""
import argparse
import pandas as pd
from backtesting import Backtester
from backtesting.data import load_csv, load_yfinance
from backtesting.strategies import MACrossoverStrategy, DavidPaulStrategy, RangeFilterStrategy


STRATEGIES = {
    "David Paul (SMA 21/55/89)":     DavidPaulStrategy(21, 55, 89),
    "Range Filter (p=100, m=3.0)":   RangeFilterStrategy(100, 3.0),
    "MA Crossover SMA 50/200":        MACrossoverStrategy(50, 200, "sma"),
    "MA Crossover EMA 50/200":        MACrossoverStrategy(50, 200, "ema"),
    "MA Crossover Hull 50/200":       MACrossoverStrategy(50, 200, "hull"),
}


def run(data: pd.DataFrame, capital: float = 100_000.0) -> None:
    print(f"\n{'='*70}")
    print(f"  Backtest  |  Bars: {len(data)}  |  Capital: {capital:,.0f}")
    print(f"  Period: {data.index[0].date()} → {data.index[-1].date()}")
    print(f"{'='*70}\n")

    results = []
    for name, strategy in STRATEGIES.items():
        bt = Backtester(strategy, data, initial_capital=capital)
        r  = bt.run()
        m  = r["metrics"]
        s  = r["summary"]
        results.append({
            "Strategy":         name,
            "Return %":         m["total_return_pct"],
            "Sharpe":           m["sharpe_ratio"],
            "Max DD %":         m["max_drawdown_pct"],
            "Win Rate %":       m["win_rate_pct"],
            "# Trades":         m["num_trades"],
            "Profit Factor":    m["profit_factor"],
        })
        print(f"[{name}]")
        print(f"  Return:        {m['total_return_pct']:>8.2f}%")
        print(f"  Sharpe:        {m['sharpe_ratio']:>8.3f}")
        print(f"  Max Drawdown:  {m['max_drawdown_pct']:>8.2f}%")
        print(f"  Win Rate:      {m['win_rate_pct']:>8.2f}%")
        print(f"  # Trades:      {m['num_trades']:>8d}")
        print(f"  Profit Factor: {m['profit_factor']:>8.3f}")
        print()

    df = pd.DataFrame(results).sort_values("Sharpe", ascending=False)
    print("\n--- RANKED BY SHARPE RATIO ---")
    print(df.to_string(index=False))
    print(f"\n>>> Best strategy: {df.iloc[0]['Strategy']}")


def main():
    parser = argparse.ArgumentParser(description="Run backtests on all ported indicators.")
    parser.add_argument("--ticker", type=str, default="LUPIN.NS", help="NSE ticker, e.g. LUPIN.NS")
    parser.add_argument("--start",  type=str, default="2024-01-01")
    parser.add_argument("--end",    type=str, default="2024-12-31")
    parser.add_argument("--interval", type=str, default="1d",
                        help="yfinance interval: 1m,5m,15m,1h,1d (1m only last 7 days via yfinance)")
    parser.add_argument("--csv",    type=str, default=None, help="Path to local CSV file")
    parser.add_argument("--capital", type=float, default=100_000.0)
    args = parser.parse_args()

    if args.csv:
        data = load_csv(args.csv)
        print(f"Loaded {len(data)} bars from {args.csv}")
    else:
        data = load_yfinance(args.ticker, args.start, args.end, args.interval)
        print(f"Downloaded {len(data)} bars for {args.ticker}")

    run(data, args.capital)


if __name__ == "__main__":
    main()
