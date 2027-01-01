"""Experiment 002: is experiment 001's result distinguishable from noise?

Permutation test. Re-run the exact walk-forward TSMOM procedure from 001 on many
copies of BTC whose daily returns have been SHUFFLED. Shuffling keeps BTC's drift,
volatility and crash days but destroys any trend/momentum by construction.

For each statistic we ask: in what fraction of shuffled worlds (no momentum) did
the procedure do at least as well as on real BTC? That fraction is the p-value.
  small p (< 0.05) -> real BTC result is hard to explain by luck alone
  large p          -> noise produces results like this routinely

Usage:
    python scripts/run_noise_control.py               # 200 shuffles of real BTC
    python scripts/run_noise_control.py --runs 500
    python scripts/run_noise_control.py --cost-bps 30
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from algolab import backtest, data, metrics, strategies, validation  # noqa: E402

LOOKBACKS = [10, 20, 40, 60, 90, 120, 180, 250]


def evaluate(df: pd.DataFrame, cost_bps: float, ppy: int) -> dict:
    """The full 001 procedure, reduced to the numbers we test."""
    oos_bt, folds = validation.walk_forward(df, strategies.tsmom, "lookback", LOOKBACKS,
                                            cost_bps=cost_bps, periods_per_year=ppy)
    bh = backtest.run(df["close"], strategies.buy_and_hold(df), cost_bps).loc[oos_bt.index]
    s, b = metrics.summarize(oos_bt, ppy), metrics.summarize(bh, ppy)
    return {
        "oos_sharpe": s["sharpe"],
        "sharpe_gap_vs_bh": s["sharpe"] - b["sharpe"],
        "dd_improvement": s["max_drawdown"] - b["max_drawdown"],  # positive = shallower
        "best_in_sample": folds["is_sharpe"].mean(),
        "overfit_tax": folds["is_sharpe"].mean() - folds["oos_sharpe"].mean(),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--interval", default="1d")
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--cost-bps", type=float, default=10.0)
    args = ap.parse_args()

    df = data.load(args.symbol, args.interval)
    ppy = metrics.PERIODS_PER_YEAR[args.interval]
    real = evaluate(df, args.cost_bps, ppy)

    rows = []
    for seed in range(args.runs):
        rows.append(evaluate(data.shuffled(df, seed), args.cost_bps, ppy))
        if (seed + 1) % 50 == 0:
            print(f"  {seed + 1}/{args.runs} shuffles done", flush=True)
    null = pd.DataFrame(rows)

    print(f"\n=== {args.symbol} {args.interval}: real vs {args.runs} shuffled-return worlds, "
          f"{args.cost_bps} bps ===\n")
    table = []
    for k in ["oos_sharpe", "sharpe_gap_vs_bh", "dd_improvement", "best_in_sample", "overfit_tax"]:
        # one-sided p-value with +1 correction (never reports an impossible p = 0)
        p = ((null[k] >= real[k]).sum() + 1) / (len(null) + 1)
        table.append({
            "statistic": k,
            "real_btc": real[k],
            "null_median": null[k].median(),
            "null_5%": null[k].quantile(0.05),
            "null_95%": null[k].quantile(0.95),
            "p_value": p,
        })
    print(pd.DataFrame(table).set_index("statistic").round(3).to_string())
    print("\np_value = share of no-momentum worlds that did at least as well as real BTC.")

    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    for ax, k, title in zip(axes, ["sharpe_gap_vs_bh", "dd_improvement", "overfit_tax"],
                            ["OOS Sharpe gap vs buy & hold", "Drawdown improvement vs B&H",
                             "Overfitting tax (IS - OOS Sharpe)"]):
        ax.hist(null[k], bins=30, color="#9aa5b1", edgecolor="white")
        ax.axvline(real[k], color="#c0392b", lw=2, label=f"real BTC = {real[k]:.2f}")
        ax.set_title(title)
        ax.legend()
    fig.suptitle(f"Experiment 002: {args.symbol} vs {args.runs} shuffled-return worlds "
                 f"({args.cost_bps} bps)")
    fig.tight_layout()
    out = ROOT / "reports" / f"002_noise_control_{args.symbol}_{args.interval}.png"
    fig.savefig(out, dpi=120)
    print(f"Chart saved: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
