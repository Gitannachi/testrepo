import pandas as pd


def load_csv(filepath: str) -> pd.DataFrame:
    """
    Load OHLCV data from a CSV file.

    Expected columns (case-insensitive): open, high, low, close, volume
    Index should be a datetime or will be parsed from a 'date'/'datetime' column.
    """
    df = pd.read_csv(filepath)
    df.columns = [c.lower() for c in df.columns]

    date_col = next((c for c in df.columns if c in ("date", "datetime", "time", "timestamp")), None)
    if date_col:
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.set_index(date_col)
    df.index.name = "datetime"

    required = {"open", "high", "low", "close"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")

    if "volume" not in df.columns:
        df["volume"] = 0

    return df[["open", "high", "low", "close", "volume"]].sort_index()


def load_yfinance(ticker: str, start: str, end: str, interval: str = "1d") -> pd.DataFrame:
    """
    Download OHLCV data from Yahoo Finance.

    Args:
        ticker:   e.g. "AAPL", "BTC-USD"
        start:    "YYYY-MM-DD"
        end:      "YYYY-MM-DD"
        interval: "1m","5m","15m","1h","1d","1wk","1mo"
    """
    try:
        import yfinance as yf
    except ImportError:
        raise ImportError("yfinance is not installed. Run: pip install yfinance")

    raw = yf.download(ticker, start=start, end=end, interval=interval, progress=False, auto_adjust=True)
    if raw.empty:
        raise ValueError(f"No data returned for {ticker} ({start} → {end})")

    df = raw[["Open", "High", "Low", "Close", "Volume"]].copy()
    df.columns = ["open", "high", "low", "close", "volume"]
    df.index.name = "datetime"
    return df.sort_index()
