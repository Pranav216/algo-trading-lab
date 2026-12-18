"""Strategies: functions of (ohlc DataFrame, params) -> target position Series.

Rule: the value at bar t may only use data up to and including bar t.
`validation.check_no_lookahead` enforces this; run it on every new strategy.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def buy_and_hold(df: pd.DataFrame) -> pd.Series:
    """The benchmark every strategy must beat after costs and risk adjustment."""
    return pd.Series(1.0, index=df.index)


def tsmom(df: pd.DataFrame, lookback: int = 60, long_only: bool = True) -> pd.Series:
    """Time-series momentum: be long if price is above where it was `lookback` bars ago.

    One of the best-documented anomalies across asset classes (Moskowitz, Ooi &
    Pedersen, 2012). It's the baseline, not the destination.
    """
    signal = np.sign(df["close"].pct_change(lookback))
    if long_only:
        signal = signal.clip(lower=0)
    return signal.fillna(0.0)


def ma_crossover(df: pd.DataFrame, fast: int = 20, slow: int = 100) -> pd.Series:
    """Classic retail indicator strategy, included so you can see how it really does."""
    f = df["close"].rolling(fast).mean()
    s = df["close"].rolling(slow).mean()
    return (f > s).astype(float).where(s.notna(), 0.0)


def vol_target(df: pd.DataFrame, position: pd.Series, target_vol: float = 0.40,
               halflife: int = 30, max_leverage: float = 1.0,
               periods_per_year: int = 365) -> pd.Series:
    """Scale a position so its expected annualized volatility is ~target_vol.

    Often a bigger improvement than any signal tweak: it cuts exposure in volatile
    crashes. Realized vol uses data up to bar t only (ewm is causal).
    """
    rets = df["close"].pct_change()
    realized = rets.ewm(halflife=halflife, min_periods=halflife).std() * np.sqrt(periods_per_year)
    scale = (target_vol / realized).clip(upper=max_leverage).fillna(0.0)
    return position * scale


STRATEGIES = {
    "buy_and_hold": buy_and_hold,
    "tsmom": tsmom,
    "ma_crossover": ma_crossover,
}
