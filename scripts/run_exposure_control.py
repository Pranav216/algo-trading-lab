"""Experiment 003: does TSMOM's smaller drawdown come from TIMING or just from owning less?

TSMOM holds BTC only ~half the time. Owning less BTC shrinks drawdowns whether or not
the timing is clever. So we compare it against benchmarks that own the same amount,
without any timing:

  matched_exposure : constant BTC weight = TSMOM's average exposure, every day
  matched_vol      : constant BTC weight sized so annual volatility = TSMOM's
  random timing    : TSMOM's exact on/off pattern (same number of trades, same holding
                     lengths) slid to a random start date (circular shift), 1,000 times.
                     Same behaviour, timing unrelated to prices.

If TSMOM's drawdown is no better than these, its "risk reduction" is just lower exposure.

Usage:
    python scripts/run_exposure_control.py
    python scripts/run_exposure_control.py --lookback 60 --runs 1000 --cost-bps 10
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
COLS = ["cagr", "ann_vol", "sharpe", "max_drawdown", "exposure", "ann_turnover"]


def constant(df: pd.DataFrame, weight: float) -> pd.Series:
    """Hold `weight` of the account in BTC every day.

    Note: returns assume the weight is reset daily, but the engine only charges costs
    when the target changes, so these small rebalancing costs are ignored. That
    flatters the benchmark slightly, by ~0.1–0.3% a year at 10 bps.
    """
    return pd.Series(weight, index=df.index)


def compare(df: pd.DataFrame, tsmom_bt: pd.DataFrame, cost_bps: float, ppy: int,
            window: pd.Index) -> pd.DataFrame:
    """Summaries of TSMOM vs buy & hold and the two constant-weight benchmarks, over `window`."""
    close = df["close"]
    tsmom_bt = tsmom_bt.loc[window]
    s = metrics.summarize(tsmom_bt, ppy)
    bh = backtest.run(close, strategies.buy_and_hold(df), cost_bps).loc[window]
    bh_vol = metrics.summarize(bh, ppy)["ann_vol"]
    w_exp = tsmom_bt["position"].mean()
    w_vol = min(s["ann_vol"] / bh_vol, 1.0)
    rows = {
        "buy_and_hold": metrics.summarize(bh, ppy),
        f"matched_exposure ({w_exp:.0%})": metrics.summarize(
            backtest.run(close, constant(df, w_exp), cost_bps).loc[window], ppy),
        f"matched_vol ({w_vol:.0%})": metrics.summarize(
            backtest.run(close, constant(df, w_vol), cost_bps).loc[window], ppy),
        "tsmom": s,
    }
    return pd.DataFrame(rows).T[COLS]


def random_timing_null(df: pd.DataFrame, position: pd.Series, runs: int, cost_bps: float,
                       ppy: int, seed: int = 0) -> pd.DataFrame:
    """Slide TSMOM's position series to random start dates (circular shift)."""
    rng = np.random.default_rng(seed)
    n = len(position)
    out = []
    for k in rng.integers(180, n - 180, runs):  # at least ~6 months away from the real timing
        shifted = pd.Series(np.roll(position.to_numpy(), k), index=position.index)
        out.append(metrics.summarize(backtest.run(df["close"], shifted, cost_bps), ppy))
    return pd.DataFrame(out)


def fmt(df: pd.DataFrame) -> str:
    out = df.copy().astype(object)
    for c in df.columns:
        if c in ("sharpe", "ann_turnover"):
            out[c] = df[c].map(lambda x: f"{x:6.2f}")
        else:
            out[c] = df[c].map(lambda x: f"{x:7.1%}")
    return out.to_string()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="BTCUSDT")
    ap.add_argument("--interval", default="1d")
    ap.add_argument("--lookback", type=int, default=60)
    ap.add_argument("--runs", type=int, default=1000)
    ap.add_argument("--cost-bps", type=float, default=10.0)
    args = ap.parse_args()

    df = data.load(args.symbol, args.interval)
    ppy = metrics.PERIODS_PER_YEAR[args.interval]
    close = df["close"]
    print(f"\n=== {args.symbol} {args.interval}: {df.index[0].date()} -> {df.index[-1].date()}, "
          f"costs {args.cost_bps} bps ===")

    # A. Fixed lookback (pre-registered in 001), full history.
    pos = strategies.tsmom(df, lookback=args.lookback)
    tsmom_bt = backtest.run(close, pos, args.cost_bps)
    full = compare(df, tsmom_bt, args.cost_bps, ppy, df.index)
    print(f"\nA. Full history, TSMOM lookback {args.lookback}:")
    print(fmt(full))

    # B. Walk-forward TSMOM (the honest version from 001), out-of-sample window only.
    oos_bt, _ = validation.walk_forward(df, strategies.tsmom, "lookback", LOOKBACKS,
                                        cost_bps=args.cost_bps, periods_per_year=ppy)
    oos = compare(df, oos_bt, args.cost_bps, ppy, oos_bt.index)
    print(f"\nB. Walk-forward TSMOM, out-of-sample window "
          f"({oos_bt.index[0].date()} -> {oos_bt.index[-1].date()}):")
    print(fmt(oos))

    # C. Random-timing null for the fixed-lookback strategy.
    null = random_timing_null(df, pos, args.runs, args.cost_bps, ppy)
    real = metrics.summarize(tsmom_bt, ppy)
    print(f"\nC. Same on/off pattern, random timing ({args.runs} circular shifts), full history:")
    rows = []
    for k, better_is_higher in [("max_drawdown", True), ("sharpe", True), ("cagr", True)]:
        p = ((null[k] >= real[k]).sum() + 1) / (len(null) + 1)
        rows.append({"statistic": k, "real_tsmom": real[k], "null_median": null[k].median(),
                     "null_5%": null[k].quantile(0.05), "null_95%": null[k].quantile(0.95),
                     "p_value": p})
    print(pd.DataFrame(rows).set_index("statistic").round(3).to_string())
    print("\np_value = share of random-timing versions at least as good as real TSMOM "
          "(for max_drawdown, 'good' = shallower).")

    # Chart: drawdown curves (full history) + null distribution of max drawdown.
    def dd(bt):
        eq = (1 + bt["net_ret"]).cumprod()
        return eq / eq.cummax() - 1

    w_exp = tsmom_bt["position"].mean()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 4.8), gridspec_kw={"width_ratios": [2, 1]})
    ax1.fill_between(df.index, dd(backtest.run(close, strategies.buy_and_hold(df), args.cost_bps)),
                     0, color="#d5dbe1", label="buy & hold")
    ax1.plot(df.index, dd(backtest.run(close, constant(df, w_exp), args.cost_bps)),
             color="#2c7fb8", lw=1.3, label=f"constant {w_exp:.0%} BTC")
    ax1.plot(df.index, dd(tsmom_bt), color="#c0392b", lw=1.3, label=f"TSMOM {args.lookback}")
    ax1.set_title("Drawdown from previous high")
    ax1.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax1.legend(loc="lower left")
    ax1.grid(alpha=0.3)
    ax2.hist(null["max_drawdown"], bins=30, color="#9aa5b1", edgecolor="white")
    ax2.axvline(real["max_drawdown"], color="#c0392b", lw=2,
                label=f"real TSMOM = {real['max_drawdown']:.0%}")
    ax2.set_title("Max drawdown: random timing vs real")
    ax2.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax2.legend()
    fig.suptitle(f"Experiment 003: {args.symbol}, timing vs just owning less ({args.cost_bps} bps)")
    fig.tight_layout()
    out = ROOT / "reports" / f"003_exposure_control_{args.symbol}_{args.interval}.png"
    fig.savefig(out, dpi=120)
    print(f"\nChart saved: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
