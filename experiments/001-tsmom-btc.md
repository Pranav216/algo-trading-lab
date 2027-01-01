# 001: Time-series momentum on BTC/USDT daily

**Status:** first real-data run done (2017-08-17 → 2026-12-17, 3,410 daily bars). Open questions remain.

## Hypothesis
BTC shows time-series momentum: being long only when the trailing N-day return is
positive beats buy-and-hold on a risk-adjusted basis (Sharpe, max drawdown) after
10 bps costs, out of sample.

## Pre-registered setup (fixed before looking at real results)
- Data: Binance BTCUSDT 1d, full history from 2017-08.
- Costs: 10 bps per unit turnover; stress test at 30 bps.
- Headline strategy: `tsmom(lookback=60, long_only=True)`, chosen from the literature, not tuned.
- Walk-forward: lookback grid {10, 20, 40, 60, 90, 120, 180, 250}, train 730 bars, test 180 bars.
- Trials counted so far: 8 lookbacks + 1 vol-target variant + 1 MA crossover = **10**.

## Control: synthetic random walk (zero edge by construction), seed 0
| | Sharpe | Max DD |
|---|---|---|
| Buy & hold | -0.17 | -96.7% |
| TSMOM 60 | -0.09 | -85.3% |
| TSMOM walk-forward (OOS) | 0.09 | -73.1% |

- In-sample Sharpe of the chosen lookback reached **1.55** in individual folds on pure noise.
- Average in-sample Sharpe 0.41 vs out-of-sample -0.20: an **overfitting tax of ~0.6 Sharpe**.
- Sharpe standard error over ~7 years: **±0.38**.

**Takeaway:** on this data, a fold-level Sharpe of 1.5 is what noise looks like, so any
real-data result has to be judged against that.

## Real data: BTCUSDT (10 bps costs unless stated)
| | Sharpe (±stderr) | CAGR | Max DD |
|---|---|---|---|
| Buy & hold, full sample | 0.71 (±0.37) | 28.6% | -83.2% |
| TSMOM 60, full sample | 1.06 (±0.41) | 47.0% | -60.2% |
| TSMOM 60 + vol target | 1.13 (±0.42) | 33.5% | -45.0% |
| MA 20/100 | 0.73 (±0.37) | 26.3% | -69.8% |
| **Buy & hold, OOS window (7.3y)** | **0.64** | 22.1% | -76.6% |
| **TSMOM walk-forward, OOS** | **0.79** | 28.1% | -55.9% |
| TSMOM walk-forward, OOS, **30 bps** | 0.62 | 18.9% | -63.0% |

**Sensitivity:** Sharpe 0.90–1.31 for lookbacks 10–60, then 0.57–0.78 for 90–250. That's
a plateau at short-to-medium lookbacks, not a lone spike, which is a mild point in favour.

**Walk-forward:** average in-sample Sharpe 1.53 vs out-of-sample 0.56, a tax of ~1.0,
larger than the ~0.6 tax on pure noise. The selected lookback jumps around (20 → 90 → 40
→ 250 → 120 → 180), so the optimiser is chasing noise. The last three folds
(2025-01 → 2026-07) are all negative.

## Honest reading
1. The full-sample 1.06 vs 0.71 is the number that would fool you. It uses a lookback
   that looks good with hindsight on the same data it's scored on.
2. Out of sample, the Sharpe gap is **0.15** against a standard error of **~0.4**.
   That isn't statistically distinguishable from buy & hold.
3. What does look robust is **drawdown reduction** (-56% vs -77%) from sitting in cash
   in bear trends, and vol targeting cuts drawdown further. That's risk management,
   not alpha.
   **Correction (experiment 002):** shuffled-return tests give p = 0.13 for the drawdown
   improvement. Much of it comes from simply being in cash ~half the time, not from
   momentum timing. Not "robust" until tested against a matched-exposure benchmark.
4. At realistic retail CFD costs (≥30 bps round trip), the OOS Sharpe advantage
   disappears completely.
5. The recent regime (2025–26) is hostile to the signal. Decay or a bad patch? Not
   answerable yet.

## Next
- [x] Run 20+ synthetic seeds; how often does noise produce an OOS Sharpe gap ≥0.15? → experiment 002: p = 0.051
- [ ] Replace walk-forward "pick the best" with a fixed ensemble of lookbacks (20/40/60/120): fewer degrees of freedom.
- [ ] Repeat on ETHUSDT and 4h bars: does the effect generalise?
- [ ] Add funding/swap costs for leveraged or short positions.

## Conclusion (provisional)
Not tradeable as an alpha source. Possibly useful as a **drawdown overlay** on a long
BTC position. Trials logged: 10.
