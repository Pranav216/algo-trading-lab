"""Tools whose job is to KILL strategies. This is where the real learning happens.

1. check_no_lookahead  - proves a strategy doesn't peek at the future.
2. walk_forward        - picks parameters on past data only, tests on unseen data.
                         The gap between in-sample and out-of-sample Sharpe is your
                         overfitting tax. It's almost always large.
3. param_sensitivity   - a real effect works across a broad range of parameters.
                         A lone spike in the grid means you found noise.
"""

from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from . import backtest, metrics

Strategy = Callable[..., pd.Series]


def check_no_lookahead(strategy: Strategy, df: pd.DataFrame, n_checks: int = 20,
                       seed: int = 0, **params) -> None:
    """Recompute the strategy on data truncated at random bars t. The value at t must
    not change. If it does, the strategy used data after t, which is lookahead."""
    full = strategy(df, **params)
    rng = np.random.default_rng(seed)
    for t in rng.integers(len(df) // 4, len(df) - 1, n_checks):
        truncated = strategy(df.iloc[: t + 1], **params)
        a, b = full.iloc[t], truncated.iloc[-1]
        if not (np.isclose(a, b) or (np.isnan(a) and np.isnan(b))):
            raise AssertionError(
                f"LOOKAHEAD in {strategy.__name__} at {df.index[t]}: "
                f"full={a:.6f} vs truncated={b:.6f}")


def walk_forward(df: pd.DataFrame, strategy: Strategy, param_name: str, grid: list,
                 train_bars: int = 730, test_bars: int = 180, cost_bps: float = 10.0,
                 periods_per_year: int = 365, **fixed) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rolling walk-forward optimisation.

    For each fold: choose the grid value with the best net Sharpe on the train window,
    then record its returns on the following test window only. Stitched test windows
    form an honest(er) out-of-sample track record.

    Signals are computed on the full history (strategies are verified causal), so
    indicators are already warmed up at the start of each window.
    """
    close = df["close"]
    runs = {v: backtest.run(close, strategy(df, **{param_name: v}, **fixed), cost_bps)
            for v in grid}

    folds, oos = [], []
    start = train_bars
    while start < len(df):
        train = slice(start - train_bars, start)
        test = slice(start, min(start + test_bars, len(df)))
        is_sharpes = {v: _sharpe(r["net_ret"].iloc[train], periods_per_year)
                      for v, r in runs.items()}
        best = max(is_sharpes, key=lambda v: -np.inf if np.isnan(is_sharpes[v]) else is_sharpes[v])
        test_ret = runs[best].iloc[test]
        oos.append(test_ret)
        folds.append({
            "test_start": df.index[test.start].date(),
            "test_end": df.index[test.stop - 1].date(),
            f"best_{param_name}": best,
            "is_sharpe": is_sharpes[best],
            "oos_sharpe": _sharpe(test_ret["net_ret"], periods_per_year),
        })
        start += test_bars

    oos_bt = pd.concat(oos)
    oos_bt["equity"] = (1 + oos_bt["net_ret"]).cumprod()
    return oos_bt, pd.DataFrame(folds)


def param_sensitivity(df: pd.DataFrame, strategy: Strategy, param_name: str, grid: list,
                      cost_bps: float = 10.0, periods_per_year: int = 365,
                      **fixed) -> pd.DataFrame:
    rows = {}
    for v in grid:
        bt = backtest.run(df["close"], strategy(df, **{param_name: v}, **fixed), cost_bps)
        rows[v] = metrics.summarize(bt, periods_per_year)
    out = pd.DataFrame(rows).T
    out.index.name = param_name
    return out


def _sharpe(r: pd.Series, periods_per_year: int) -> float:
    s = r.std()
    return float(r.mean() / s * np.sqrt(periods_per_year)) if s > 0 else np.nan


def sanity_flags(summary: dict, folds: pd.DataFrame | None = None,
                 param_name: str | None = None, grid: list | None = None,
                 max_daily_sharpe: float = 2.0, min_overfit_tax: float = 0.2,
                 max_hit_rate: float = 0.60) -> list[str]:
    """Red flags that usually mean a BUG, not an edge. Investigate before celebrating.

    Thresholds are for daily-bar strategies on a single liquid asset. They are
    deliberately paranoid: a false alarm costs minutes, a missed bug costs money.
    """
    flags = []
    if summary.get("sharpe", 0) > max_daily_sharpe:
        flags.append(f"Sharpe {summary['sharpe']:.2f} > {max_daily_sharpe}: check for lookahead "
                     "(signal and return from the same bar?) before anything else.")
    if summary.get("hit_rate", 0) > max_hit_rate:
        flags.append(f"Daily hit rate {summary['hit_rate']:.1%} > {max_hit_rate:.0%}: "
                     "unusually high for a trend strategy; suspect leakage.")
    if folds is not None and len(folds):
        tax = folds["is_sharpe"].mean() - folds["oos_sharpe"].mean()
        if tax < min_overfit_tax:
            flags.append(f"Overfitting tax {tax:.2f} < {min_overfit_tax}: in-sample and "
                         "out-of-sample agree suspiciously well; a leak affects both equally.")
        if param_name and grid:
            chosen = folds[f"best_{param_name}"]
            at_edge = chosen.isin([min(grid), max(grid)]).mean()
            if at_edge > 0.5:
                flags.append(f"{at_edge:.0%} of folds chose a grid edge ({param_name}="
                             f"{chosen.mode().iloc[0]}): ask WHY the extreme wins before "
                             "widening the grid.")
    return flags
