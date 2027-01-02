# 002: Is experiment 001 distinguishable from noise?

**Status:** done. Script: `scripts/run_noise_control.py`. Chart: `reports/002_noise_control_BTCUSDT_1d.png`.

## Question
Experiment 001 found walk-forward TSMOM beat buy & hold out of sample by +0.15 Sharpe
and cut max drawdown by ~21 points. Could a world with **no momentum at all** produce
results that good just by luck?

## Method: permutation test
- Take real BTCUSDT daily returns (2017-08 → 2026-12) and **shuffle their order**,
  1,000 times. Each shuffle keeps BTC's drift, volatility, fat tails and crash days,
  but trends and volatility clustering cannot exist.
- Run the identical 001 procedure (same lookback grid, 730/180 walk-forward, same costs)
  on every shuffled series.
- **p-value** = share of shuffled worlds that did at least as well as real BTC
  (one-sided, +1 corrected).
- Pre-registered threshold: p < 0.05 = "hard to explain by luck".

## Results (1,000 shuffles)

### 10 bps costs
| Statistic | Real BTC | Noise median | Noise 5–95% | p-value |
|---|---|---|---|---|
| OOS Sharpe (TSMOM) | 0.79 | 0.47 | −0.03 … 0.92 | 0.13 |
| OOS Sharpe gap vs B&H | +0.15 | −0.27 | −0.67 … 0.15 | **0.051** |
| Drawdown improvement vs B&H | +0.21 | +0.05 | −0.18 … 0.27 | 0.13 |
| Best in-sample Sharpe (avg) | 1.54 | 0.93 | 0.61 … 1.27 | **0.002** |
| Overfitting tax | 0.98 | 0.63 | 0.19 … 1.08 | 0.10 |

### 30 bps costs
| Statistic | Real BTC | Noise median | p-value |
|---|---|---|---|
| OOS Sharpe gap vs B&H | −0.02 | −0.33 | 0.11 |
| Drawdown improvement | +0.14 | +0.02 | 0.21 |
| Best in-sample Sharpe | 1.48 | 0.86 | 0.002 |
| Overfitting tax | 1.24 | 0.64 | 0.02 |

## Reading
1. **Sharpe gap: borderline, p = 0.051.** About 1 in 20 no-momentum worlds beat buy & hold
   by as much as real BTC did. That's right on the line, not convincing. At 30 bps, p = 0.11.
2. **In a no-momentum world, TSMOM usually LOSES to buy & hold (median −0.27).** Sitting
   in cash means missing BTC's drift, and trading costs money. So real BTC's +0.15 is
   ~0.4 better than the typical noise result: suggestive, not proof.
3. **Drawdown improvement is NOT clearly momentum (p = 0.13).** This corrects 001, which
   called it "the most robust finding". Being in cash ~half the time shrinks drawdowns
   even in shuffled data (median +5 points, 95th percentile +27). Much of the benefit is
   just *lower exposure*, which you could get by holding 50% BTC and never trading.
4. **In-sample, real BTC is clearly unusual (p = 0.002).** Momentum *did* exist in BTC's
   history. But the overfitting tax is also larger than noise (p = 0.10, and 0.02 at
   30 bps): the trends that existed were not reliably capturable **in advance** by
   walk-forward selection.

## Conclusion
There's weak evidence (p ≈ 0.05) of a genuine momentum effect in BTC, concentrated in
hindsight and largely eaten by selection and costs out of sample. **Not a tradeable
edge.** The drawdown benefit needs a fairer benchmark before it can be credited to the
signal.

## Caveats
- The shuffle destroys volatility clustering too, so the vol-target variant can't be
  judged this way. A block bootstrap (shuffling 20–60 day chunks) would keep it.
- One asset, one period: p ≈ 0.05 from a single test isn't robust, and this is now our
  ~11th trial on the same data.
- Trials logged: 10 (001) + 1 permutation test = 11.

## Next
- [x] Fairer drawdown benchmark: constant 50% BTC (matched exposure) vs TSMOM → experiment 003: drawdown benefit is mostly lower exposure.
- [ ] Fixed lookback ensemble (20/40/60/120) instead of walk-forward picking the best.
- [ ] Same test on ETHUSDT: does the effect generalise, or was it BTC-specific luck?
- [ ] Block bootstrap null to evaluate vol targeting.
