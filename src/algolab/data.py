"""Market data: download, cache, load.

Source: Binance public market-data API (no API key, no account).
Why BTC/USDT spot first: free, long, clean history and 24/7 trading, so there are no
weekend/holiday gaps to reason about while you're learning the basics.

Lessons baked in here:
  * The last candle returned by an exchange is usually still FORMING. Using it in a
    backtest is a subtle form of lookahead. We drop any candle whose close time is in
    the future.
  * Always cache raw data to disk. Re-downloading on every run makes results
    non-reproducible (exchanges occasionally revise data).
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

BINANCE_URL = "https://data-api.binance.vision/api/v3/klines"
DATA_DIR = Path(__file__).resolve().parents[2] / "data"

_INTERVAL_MS = {
    "1h": 3_600_000,
    "4h": 14_400_000,
    "1d": 86_400_000,
}


def download_binance(symbol: str = "BTCUSDT", interval: str = "1d",
                     start: str = "2017-08-01") -> pd.DataFrame:
    """Download full kline history, paginating 1000 candles per request."""
    if interval not in _INTERVAL_MS:
        raise ValueError(f"interval must be one of {list(_INTERVAL_MS)}")
    start_ms = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    rows: list[list] = []
    while True:
        query = urllib.parse.urlencode(
            {"symbol": symbol, "interval": interval, "startTime": start_ms, "limit": 1000})
        with urllib.request.urlopen(f"{BINANCE_URL}?{query}", timeout=30) as resp:
            batch = json.loads(resp.read())
        if not batch:
            break
        rows.extend(batch)
        start_ms = batch[-1][0] + _INTERVAL_MS[interval]
        if len(batch) < 1000:
            break
        time.sleep(0.2)  # be polite to the public endpoint

    df = pd.DataFrame(rows, columns=[
        "open_time", "open", "high", "low", "close", "volume", "close_time",
        "quote_volume", "trades", "taker_base", "taker_quote", "ignore"])
    now_ms = int(time.time() * 1000)
    df = df[df["close_time"] < now_ms]  # drop the still-forming candle
    df.index = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df.index.name = "time"
    df = df[["open", "high", "low", "close", "volume"]].astype(float)
    df = df[~df.index.duplicated(keep="first")].sort_index()
    return df


def cache_path(symbol: str, interval: str) -> Path:
    return DATA_DIR / f"{symbol}_{interval}.csv"


def load(symbol: str = "BTCUSDT", interval: str = "1d", refresh: bool = False) -> pd.DataFrame:
    """Load cached data, downloading it first if missing (or if refresh=True)."""
    path = cache_path(symbol, interval)
    if refresh or not path.exists():
        df = download_binance(symbol, interval)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path)
    df = pd.read_csv(path, index_col="time", parse_dates=["time"])
    validate(df)
    return df


def validate(df: pd.DataFrame) -> None:
    """Fail loudly on data problems instead of silently backtesting garbage."""
    if df.empty:
        raise ValueError("empty dataset")
    if not df.index.is_monotonic_increasing:
        raise ValueError("timestamps not sorted")
    if df.index.has_duplicates:
        raise ValueError("duplicate timestamps")
    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("non-positive prices")
    if (df["high"] < df[["open", "close"]].max(axis=1)).any():
        raise ValueError("high below open/close")
    if (df["low"] > df[["open", "close"]].min(axis=1)).any():
        raise ValueError("low above open/close")


def synthetic(n: int = 2500, seed: int = 0, drift: float = 0.0,
              vol: float = 0.04) -> pd.DataFrame:
    """Random-walk prices with ZERO edge by construction.

    Use it as a control: any strategy that looks profitable on this data is showing
    you how much "performance" pure luck plus parameter search can produce.
    """
    rng = np.random.default_rng(seed)
    rets = rng.normal(drift, vol, n)
    close = 10_000 * np.exp(np.cumsum(rets))
    idx = pd.date_range("2018-01-01", periods=n, freq="D", tz="UTC", name="time")
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, vol / 4, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, vol / 4, n)))
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close,
                         "volume": 1.0}, index=idx)


def shuffled(df: pd.DataFrame, seed: int = 0) -> pd.DataFrame:
    """Same daily returns as `df`, in random order: a permutation null.

    Keeps everything about the return DISTRIBUTION (drift, volatility, fat tails,
    crash days) but destroys the ORDER, so trends, momentum and volatility
    clustering cannot exist by construction. If a timing strategy does as well on
    shuffled data as on real data, its 'edge' never depended on timing.
    Only close is meaningful; open/high/low are rebuilt so the frame validates.
    """
    rng = np.random.default_rng(seed)
    log_ret = np.log(df["close"]).diff().dropna().to_numpy()
    perm = np.r_[0.0, rng.permutation(log_ret)]
    close = df["close"].iloc[0] * np.exp(np.cumsum(perm))
    open_ = np.r_[close[0], close[:-1]]
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close),
                         "low": np.minimum(open_, close), "close": close,
                         "volume": 1.0}, index=df.index)
