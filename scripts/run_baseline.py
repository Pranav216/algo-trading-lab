"""Experiment 001: time-series momentum on BTC/USDT daily vs buy-and-hold.

Usage:
    python scripts/run_baseline.py                 # real Binance data (downloads once)
    python scripts/run_baseline.py --synthetic     # zero-edge random walk (control)
    python scripts/run_baseline.py --cost-bps 30   # stress-test costs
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

from algolab import backtest, data, metrics, strategies, validation  # noqa: E402

LOOKBACKS = [10, 20, 40, 60, 90, 120, 180, 250]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--interval", default="1d")
    ap.add_argument("--cost-bps", type=float, default=10.0)
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    if args.synthetic:
        df, label = data.synthetic(seed=args.seed), f"SYNTHETIC random walk (seed {args.seed})"
    else:
        df, label = data.load(args.symbol, args.interval), f"{args.symbol} {args.interval}"
    ppy = metrics.PERIODS_PER_YEAR[args.interval]
    print(f"\n=== {label}: {df.index[0].date()} -> {df.index[-1].date()}, "
          f"{len(df)} bars, costs {args.cost_bps} bps/turnover ===\n")

    # 0. Prove the strategies are causal before trusting any number they produce.
    for fn, p in [(strategies.tsmom, {"lookback": 60}), (strategies.ma_crossover, {})]:
        validation.check_no_lookahead(fn, df, **p)
    print("Lookahead check: passed\n")

    # 1. Headline comparison (fixed, pre-chosen parameters: no optimisation yet).
    close = df["close"]
    tsmom_pos = strategies.tsmom(df, lookback=60)
    runs = {
        "buy_and_hold": backtest.run(close, strategies.buy_and_hold(df), args.cost_bps),
        "tsmom_60": backtest.run(close, tsmom_pos, args.cost_bps),
        "tsmom_60_voltgt": backtest.run(
            close, strategies.vol_target(df, tsmom_pos, periods_per_year=ppy), args.cost_bps),
        "ma_20_100": backtest.run(close, strategies.ma_crossover(df), args.cost_bps),
    }
    print(metrics.format_table({k: metrics.summarize(v, ppy) for k, v in runs.items()}))

    # 2. Parameter sensitivity: is there a plateau or a lonely spike?
    sens = validation.param_sensitivity(df, strategies.tsmom, "lookback", LOOKBACKS,
                                        args.cost_bps, ppy)
    print("\nParameter sensitivity (tsmom lookback):")
    print(sens[["sharpe", "cagr", "max_drawdown", "ann_turnover"]].round(2).to_string())

    # 3. Walk-forward: choose lookback on the past only, then apply it to unseen data.
    oos_bt, folds = validation.walk_forward(df, strategies.tsmom, "lookback", LOOKBACKS,
                                            cost_bps=args.cost_bps, periods_per_year=ppy)
    print("\nWalk-forward folds:")
    print(folds.round(2).to_string(index=False))
    bh_oos = runs["buy_and_hold"].loc[oos_bt.index]
    print("\nOut-of-sample period only:")
    print(metrics.format_table({
        "buy_and_hold": metrics.summarize(bh_oos, ppy),
        "tsmom_walkforward": metrics.summarize(oos_bt, ppy),
    }))
    gap = folds["is_sharpe"].mean() - folds["oos_sharpe"].mean()
    print(f"\nAvg in-sample Sharpe {folds['is_sharpe'].mean():.2f} vs out-of-sample "
          f"{folds['oos_sharpe'].mean():.2f} -> overfitting tax ~{gap:.2f}")

    # 3b. Too-good-to-be-true checks.
    flags = validation.sanity_flags(metrics.summarize(oos_bt, ppy), folds, "lookback", LOOKBACKS)
    for name, bt in runs.items():
        flags += [f"[{name}] {f}" for f in validation.sanity_flags(metrics.summarize(bt, ppy))]
    if flags:
        print("\n" + "!" * 78 + "\nSANITY WARNINGS: these usually mean a bug, not an edge")
        for f in flags:
            print(f"  ! {f}")
        print("!" * 78)
    else:
        print("\nSanity checks: no red flags")

    # 4. Plot.
    out = ROOT / "reports" / f"001_{'synthetic' if args.synthetic else args.symbol}_{args.interval}.png"
    out.parent.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 5.5))
    for name, bt in runs.items():
        ax.plot(bt.index, bt["equity"], label=name, lw=1.2)
    ax.plot(oos_bt.index, oos_bt["equity"] * runs["buy_and_hold"]["equity"].loc[oos_bt.index[0]],
            label="tsmom walk-forward (OOS)", lw=2, ls="--", color="black")
    ax.set_yscale("log")
    ax.set_title(f"{label} | net of {args.cost_bps} bps costs")
    ax.set_ylabel("equity (log)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    print(f"\nChart saved: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
