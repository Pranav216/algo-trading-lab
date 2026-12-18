"""Performance metrics. Know what each one hides.

* Sharpe hides fat tails and is unstable over short samples: its standard error is
  roughly sqrt((1 + 0.5*SR^2) / years). Over 3 years, a Sharpe of 1.0 has an error
  of ~±0.7. "Sharpe 1.5" from 2 years of data is not evidence of anything.
* Max drawdown is a single path statistic: your live drawdown WILL exceed it eventually.
* CAGR without turnover and costs is meaningless.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

PERIODS_PER_YEAR = {"1d": 365, "4h": 365 * 6, "1h": 365 * 24}  # crypto trades 24/7


def summarize(bt: pd.DataFrame, periods_per_year: int = 365) -> dict:
    r = bt["net_ret"]
    years = len(r) / periods_per_year
    equity = (1 + r).cumprod()
    total = equity.iloc[-1] - 1
    cagr = equity.iloc[-1] ** (1 / years) - 1 if years > 0 and equity.iloc[-1] > 0 else np.nan
    vol = r.std() * np.sqrt(periods_per_year)
    sharpe = r.mean() / r.std() * np.sqrt(periods_per_year) if r.std() > 0 else np.nan
    dd = equity / equity.cummax() - 1
    active = bt["position"] != 0
    return {
        "years": round(years, 2),
        "total_return": total,
        "cagr": cagr,
        "ann_vol": vol,
        "sharpe": sharpe,
        "sharpe_stderr": np.sqrt((1 + 0.5 * sharpe**2) / years) if years > 0 else np.nan,
        "max_drawdown": dd.min(),
        "ann_turnover": bt["turnover"].sum() / years if years > 0 else np.nan,
        "cost_drag": bt["cost"].sum() / years if years > 0 else np.nan,
        "exposure": active.mean(),
        "hit_rate": (r[active] > 0).mean() if active.any() else np.nan,
    }


def format_table(rows: dict[str, dict]) -> str:
    df = pd.DataFrame(rows).T
    pct = ["total_return", "cagr", "ann_vol", "max_drawdown", "cost_drag", "exposure", "hit_rate"]
    out = df.copy().astype(object)
    for c in df.columns:
        if c in pct:
            out[c] = df[c].map(lambda x: f"{x:7.1%}")
        else:
            out[c] = df[c].map(lambda x: f"{x:6.2f}")
    return out.to_string()
