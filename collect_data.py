"""
1-minute OHLCV data collector for NSE stocks.

IMPORTANT — yfinance limitations for 1-minute data:
  - Maximum lookback: 7 calendar days
  - To build a longer history run this script daily and append to CSV.

Usage:
    # Download last 7 days of 1-min data for Lupin
    python collect_data.py --ticker LUPIN.NS

    # Multiple tickers
    python collect_data.py --ticker LUPIN.NS RELIANCE.NS TCS.NS

    # Specify output directory
    python collect_data.py --ticker LUPIN.NS --outdir data/

    # Keep collecting every day (cron or manual)
    python collect_data.py --ticker LUPIN.NS --append
"""
import argparse
import os
from datetime import datetime, timedelta
import pandas as pd

try:
    import yfinance as yf
except ImportError:
    raise SystemExit("yfinance not installed. Run: pip install yfinance")


def fetch_1min(ticker: str, days_back: int = 7) -> pd.DataFrame:
    """
    Fetch up to `days_back` days of 1-minute OHLCV data.
    yfinance caps 1-min history at 7 days.
    """
    end   = datetime.now()
    start = end - timedelta(days=min(days_back, 7))

    print(f"  Fetching {ticker}  {start.date()} → {end.date()} (1min)...")
    raw = yf.download(
        ticker,
        start=start.strftime("%Y-%m-%d"),
        end=end.strftime("%Y-%m-%d"),
        interval="1m",
        progress=False,
        auto_adjust=True,
    )
    if raw.empty:
        print(f"  WARNING: No data returned for {ticker}")
        return pd.DataFrame()

    df = raw[["Open", "High", "Low", "Close", "Volume"]].copy()
    df.columns = ["open", "high", "low", "close", "volume"]
    df.index.name = "datetime"
    return df.sort_index()


def save(df: pd.DataFrame, path: str, append: bool) -> None:
    if df.empty:
        return
    if append and os.path.exists(path):
        existing = pd.read_csv(path, index_col="datetime", parse_dates=True)
        combined = pd.concat([existing, df])
        combined = combined[~combined.index.duplicated(keep="last")].sort_index()
        combined.to_csv(path)
        print(f"  Appended → {path}  ({len(combined)} total bars)")
    else:
        df.to_csv(path)
        print(f"  Saved    → {path}  ({len(df)} bars)")


def main():
    parser = argparse.ArgumentParser(description="Collect 1-min OHLCV data for backtesting.")
    parser.add_argument("--ticker",  nargs="+", default=["LUPIN.NS"],
                        help="One or more NSE tickers (e.g. LUPIN.NS RELIANCE.NS)")
    parser.add_argument("--outdir",  default="data", help="Directory to save CSV files")
    parser.add_argument("--append",  action="store_true",
                        help="Append to existing CSV instead of overwriting")
    parser.add_argument("--days",    type=int, default=7,
                        help="Days of history to fetch (max 7 for 1-min via yfinance)")
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)

    for ticker in args.ticker:
        df = fetch_1min(ticker, args.days)
        safe_name = ticker.replace(".", "_").replace("/", "_")
        path = os.path.join(args.outdir, f"{safe_name}_1min.csv")
        save(df, path, args.append)

    print("\nDone. Run backtest with:")
    for ticker in args.ticker:
        safe_name = ticker.replace(".", "_").replace("/", "_")
        csv_path = os.path.join(args.outdir, f"{safe_name}_1min.csv")
        print(f"  python run_backtest.py --csv {csv_path}")


if __name__ == "__main__":
    main()
