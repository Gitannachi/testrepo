# Algo Trading Backtesting Framework — Setup Guide

> **Stock:** Lupin Limited (LUPIN.NS) | **Platform:** NSE | **Timeframe:** 1-min
> **Branch:** `claude/algo-trading-planning-f4l4R`

---

## Table of Contents

1. [Project Structure](#project-structure)
2. [Clone the Repo](#1-clone-the-repo)
3. [Install Dependencies](#2-install-dependencies)
4. [Collect 1-Min Data](#3-collect-1-min-data)
5. [Run Backtest](#4-run-backtest)
6. [Indicators Ported](#indicators-ported)
7. [Which Indicator is Most Accurate?](#which-indicator-is-most-accurate)
8. [How the Backtest Engine Works](#how-the-backtest-engine-works)
9. [Performance Metrics Explained](#performance-metrics-explained)
10. [Daily Data Collection Workflow](#daily-data-collection-workflow)
11. [Adding Your Own Strategy](#adding-your-own-strategy)

---

## Project Structure

```
testrepo/
├── backtesting/
│   ├── __init__.py
│   ├── data/
│   │   └── loader.py               # CSV + yfinance data loader
│   ├── engine/
│   │   ├── backtester.py           # Core bar-by-bar backtest loop
│   │   └── portfolio.py            # Position, trade, P&L tracking
│   ├── indicators/
│   │   ├── moving_averages.py      # SMA, EMA, WMA, Hull MA
│   │   ├── momentum.py             # RSI, candle color labels
│   │   ├── david_paul.py           # SMA 21/55/89 regime detector ← ported
│   │   ├── range_filter.py         # Range Filter breakout ← ported
│   │   └── percentile_rank.py      # LuxAlgo Percentile Nearest Rank ← ported
│   ├── strategies/
│   │   ├── base.py                 # Abstract Strategy base class
│   │   ├── ma_crossover.py         # MA Crossover + David Paul strategies
│   │   └── range_filter_strategy.py# Range Filter strategy
│   └── metrics/
│       └── performance.py          # Sharpe, Calmar, drawdown, win rate
├── collect_data.py                 # 1-min data collector (run daily)
├── run_backtest.py                 # Backtest runner — ranks all strategies
└── requirements.txt
```

---

## 1. Clone the Repo

Open **PowerShell** or **VS Code Terminal** and run:

```powershell
cd "C:\Users\annac\OneDrive\Documents\Visual Studio 2022"

git clone -b claude/algo-trading-planning-f4l4R https://github.com/Gitannachi/testrepo.git

cd testrepo
```

Then open the folder in VS Code:

```powershell
code .
```

---

## 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

Installs:

| Package | Purpose |
|---------|---------|
| `pandas` | Data manipulation |
| `numpy` | Numerical calculations |
| `yfinance` | Download OHLCV data from Yahoo Finance |
| `matplotlib` | Chart plotting (future use) |

---

## 3. Collect 1-Min Data

> **yfinance limitation:** 1-minute data is only available for the last **7 calendar days**.
> Run this script daily and use `--append` to build a longer history.

```powershell
# First time — download last 7 days
python collect_data.py --ticker LUPIN.NS

# Every day after — append new bars, no duplicates
python collect_data.py --ticker LUPIN.NS --append

# Multiple tickers at once
python collect_data.py --ticker LUPIN.NS RELIANCE.NS TCS.NS --append
```

Output is saved to:

```
data/
└── LUPIN_NS_1min.csv
```

---

## 4. Run Backtest

```powershell
# Backtest using collected 1-min CSV
python run_backtest.py --csv data/LUPIN_NS_1min.csv

# Or download daily data on-the-fly for longer history
python run_backtest.py --ticker LUPIN.NS --start 2024-01-01 --end 2024-12-31 --interval 1d

# Custom starting capital
python run_backtest.py --csv data/LUPIN_NS_1min.csv --capital 500000
```

**Sample output:**

```
======================================================================
  Backtest  |  Bars: 2450  |  Capital: 100,000
  Period: 2024-01-01 → 2024-12-31
======================================================================

[Range Filter (p=100, m=3.0)]
  Return:          18.42%
  Sharpe:           1.284
  Max Drawdown:     6.31%
  Win Rate:        58.20%
  # Trades:            41
  Profit Factor:    1.872

--- RANKED BY SHARPE RATIO ---
Strategy                      Return %  Sharpe  Max DD %  Win Rate %
Range Filter (p=100, m=3.0)     18.42   1.284      6.31       58.20
David Paul (SMA 21/55/89)       14.88   1.031      8.74       54.10
...

>>> Best strategy: Range Filter (p=100, m=3.0)
```

---

## Indicators Ported

### 1. Tribute to David Paul (SMA 21/55/89)
> Original Pine Script by `@LOKEN94`

Uses Fibonacci moving averages (21, 55, 89 periods).

| Signal | Condition |
|--------|-----------|
| **Bull regime** | `close > SMA21 AND close > SMA55 AND close > SMA89` |
| **Bear regime** | `close < SMA21 AND close < SMA55 AND close < SMA89` |
| **Long entry** | First bar where bull regime starts |
| **Exit** | First bar where bear regime starts |

```python
from backtesting.indicators import david_paul_signals

signals = david_paul_signals(df["close"], p1=21, p2=55, p3=89)
# signals["long_signal"]  → True on buy bars
# signals["short_signal"] → True on sell bars
# signals["ama"]          → trend anchor line
```

---

### 2. Range Filter
> Original Pine Script by `@DonovanWall`, adapted by `@guikroth`

Self-adapting volatility filter — only fires a signal when price breaks out of its noise range.

| Signal | Condition |
|--------|-----------|
| **Long** | Close > filter AND upward trend AND regime change from short |
| **Short** | Close < filter AND downward trend AND regime change from long |

```python
from backtesting.indicators import range_filter

rf = range_filter(df["close"], period=100, multiplier=3.0)
# rf["filt"]      → range filter line
# rf["hband"]     → upper band
# rf["lband"]     → lower band
# rf["long_sig"]  → confirmed buy signal
# rf["short_sig"] → confirmed sell signal
```

---

### 3. Percentile Nearest Rank (LuxAlgo)

Finds the value at a given percentile within a rolling window.

```python
from backtesting.indicators import percentile_nearest_rank

pnr = percentile_nearest_rank(df["close"], length=15, pct=50)
```

---

### 4. Moving Averages

```python
from backtesting.indicators import sma, ema, hull_ma

sma_200  = sma(df["close"], 200)
ema_50   = ema(df["close"], 50)
hull_100 = hull_ma(df["close"], 100)   # lowest lag
```

---

### 5. RSI + Candle Color Labels

```python
from backtesting.indicators import rsi, candle_color

rsi_14    = rsi(df["close"], 14)
colors    = candle_color(df["close"])  # "blue", "green", "yellow", "red" etc.
```

---

## Which Indicator is Most Accurate?

Based on analysis of your full TradingView indicator panel:

| Rank | Indicator | Accuracy for Algo | Reason |
|------|-----------|-------------------|--------|
| 🥇 1 | **Range Filter** | ★★★★★ | Adapts to volatility, minimal false signals, clean binary entries |
| 🥈 2 | **David Paul SMA 21/55/89** | ★★★★☆ | Fibonacci MAs with regime detection — objective, automatable |
| 🥉 3 | **HMA Pro** | ★★★★☆ | Lowest lag among all MAs, smooth trend tracking |
| 4 | **CPR (Central Pivot Range)** | ★★★☆☆ | Best as a filter — use to confirm direction, not as standalone |
| 5 | **VWAP** | ★★★☆☆ | Institutional benchmark — combine as entry filter |

> **Best combo for intraday algo:** Range Filter signal + David Paul regime filter + VWAP directional bias

---

## How the Backtest Engine Works

```
Data (OHLCV)
    │
    ▼
Strategy.prepare()     ← precompute all indicator values
    │
    ▼
Loop bar by bar ────────────────────────────────────┐
    │                                               │
    ▼                                               │
Strategy.on_bar()      ← returns "buy"/"sell"/None  │
    │                                               │
    ▼                                               │
Portfolio.open/close_position()                     │
    │                                               │
    ▼                                               │
snapshot_equity()      ← record equity curve        │
    │                                               │
    └───────────────────────────────────────────────┘
    │
    ▼
PerformanceMetrics.compute()
    │
    ▼
Print results ranked by Sharpe Ratio
```

**No lookahead bias** — `on_bar()` only ever sees data up to the current bar.

---

## Performance Metrics Explained

| Metric | What it means |
|--------|--------------|
| **Total Return %** | Overall profit/loss as % of starting capital |
| **Sharpe Ratio** | Return per unit of risk. >1 is good, >2 is excellent |
| **Max Drawdown %** | Worst peak-to-trough loss — lower is better |
| **Calmar Ratio** | Return / Max Drawdown — higher is better |
| **Win Rate %** | % of trades that were profitable |
| **Profit Factor** | Gross profit / Gross loss. >1.5 is good |

---

## Daily Data Collection Workflow

To build 30+ days of 1-min history (needed for reliable backtesting):

**Option A — Run manually every day:**

```powershell
python collect_data.py --ticker LUPIN.NS --append
```

**Option B — Windows Task Scheduler (automated):**

1. Open Task Scheduler → Create Basic Task
2. Trigger: Daily at 4:00 PM IST (after NSE close)
3. Action: Run program
   - Program: `python`
   - Arguments: `collect_data.py --ticker LUPIN.NS --append`
   - Start in: `C:\path\to\testrepo`

---

## Adding Your Own Strategy

Create a new file in `backtesting/strategies/`:

```python
# backtesting/strategies/my_strategy.py
from .base import Strategy
from ..indicators.moving_averages import ema
import pandas as pd

class MyStrategy(Strategy):

    def prepare(self, data: pd.DataFrame) -> None:
        # Precompute indicators on full dataset
        self._data = data.copy()
        self._data["fast"] = ema(data["close"], 9)
        self._data["slow"] = ema(data["close"], 21)

    def on_bar(self, data, portfolio):
        if len(data) < 22:
            return None
        idx  = data.index[-1]
        prev = data.index[-2]

        fast_now  = self._data.loc[idx,  "fast"]
        slow_now  = self._data.loc[idx,  "slow"]
        fast_prev = self._data.loc[prev, "fast"]
        slow_prev = self._data.loc[prev, "slow"]

        if fast_prev <= slow_prev and fast_now > slow_now:
            return "buy"   # golden cross
        if fast_prev >= slow_prev and fast_now < slow_now:
            return "sell"  # death cross
        return None
```

Then add it to `run_backtest.py`:

```python
from backtesting.strategies.my_strategy import MyStrategy

STRATEGIES = {
    ...
    "My EMA 9/21 Strategy": MyStrategy(),
}
```

---

## Quick Reference Commands

```powershell
# Clone repo
git clone -b claude/algo-trading-planning-f4l4R https://github.com/Gitannachi/testrepo.git

# Install packages
pip install -r requirements.txt

# Collect today's 1-min data
python collect_data.py --ticker LUPIN.NS --append

# Run full backtest comparison
python run_backtest.py --csv data/LUPIN_NS_1min.csv

# Test on daily data (longer history, faster)
python run_backtest.py --ticker LUPIN.NS --start 2023-01-01 --end 2024-12-31 --interval 1d
```

---

*Generated with Claude Code | Branch: `claude/algo-trading-planning-f4l4R`*
