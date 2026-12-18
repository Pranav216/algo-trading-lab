"""Vectorized backtester. Deliberately small: read every line.

Timing convention (the single most important thing in this file):

    A strategy looks at data up to and including the CLOSE of bar t and outputs a
    target position. We can only trade at that close, so the position is held over
    bar t+1 and earns bar t+1's return.

    => held_position[t] = target_position[t-1]   (the .shift(1) below)

Forget that shift and your backtest earns returns it could never have traded.
That is the most common bug in retail backtests.

Costs: every unit of position change (turnover) pays `cost_bps`. That covers fees +
half-spread + slippage. Binance spot taker fee alone is ~10 bps; a retail CFD broker's
spread on BTC can be far wider. Model it honestly or the result is fiction.
"""

from __future__ import annotations

import pandas as pd


def run(close: pd.Series, target_position: pd.Series, cost_bps: float = 10.0) -> pd.DataFrame:
    """Return a per-bar frame: position, asset return, gross/net strategy return, equity.

    target_position: desired exposure decided at each bar's close
                     (1 = 100% long, -1 = 100% short, 0.5 = half long, 0 = flat).
    """
    target_position = target_position.reindex(close.index)
    asset_ret = close.pct_change().fillna(0.0)

    held = target_position.shift(1).fillna(0.0)          # <- no lookahead
    turnover = held.diff().abs()
    turnover.iloc[0] = abs(held.iloc[0])
    costs = turnover * cost_bps / 1e4

    gross = held * asset_ret
    net = gross - costs
    return pd.DataFrame({
        "position": held,
        "asset_ret": asset_ret,
        "gross_ret": gross,
        "cost": costs,
        "net_ret": net,
        "turnover": turnover,
        "equity": (1 + net).cumprod(),
    })
