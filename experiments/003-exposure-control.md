# 003: Timing, or just owning less?

**Status:** done. Script: `scripts/run_exposure_control.py`. Chart: `reports/003_exposure_control_BTCUSDT_1d.png`.

## Question
Experiment 002 showed that TSMOM's smaller drawdown also shows up in shuffled data,
probably because TSMOM sits in cash about half the time. So: **does TSMOM's timing
reduce drawdowns, or would simply owning less BTC do the same?**

## Prediction (recorded before running)
"TSMOM will still have a smaller drawdown" than a constant ~50% BTC position.

## Method
Three benchmarks, each owning BTC without any timing:
- **Matched exposure:** constant BTC weight = TSMOM's average exposure (52% full history,
  60% in the out-of-sample window).
- **Matched volatility:** constant BTC weight sized so its annual volatility equals
  TSMOM's (70% / 73%). This is the fairest like-for-like risk comparison.
- **Random timing:** TSMOM's exact on/off pattern (same number of trades, same holding
  lengths), slid to a random start date, 1,000 times.

Compared on (A) the full history with the pre-registered lookback 60, and (B) the
walk-forward out-of-sample window from 001. Costs 10 bps; stress test at 30 bps.
Constant-weight benchmarks ignore daily rebalancing costs (~0.1–0.3%/yr), which flatters
them slightly.

## Results

### B. Walk-forward, out-of-sample (2019-08 → 2026-12), 10 bps (the honest comparison)
| | CAGR | Volatility | Sharpe | Max DD |
|---|---|---|---|---|
| Buy & hold | 22.1% | 60.2% | 0.64 | −76.6% |
| Constant 60% BTC (matched exposure) | 18.0% | 36.2% | 0.64 | **−55.9%** |
| Constant 73% BTC (matched volatility) | 20.0% | 43.8% | 0.64 | −63.6% |
| **TSMOM walk-forward** | 28.1% | 43.8% | 0.79 | **−55.9%** |

### Same, at 30 bps
| | CAGR | Sharpe | Max DD |
|---|---|---|---|
| Constant 59% BTC (matched exposure) | 17.7% | 0.64 | −55.0% |
| Constant 72% BTC (matched volatility) | 20.0% | 0.64 | −63.4% |
| **TSMOM walk-forward** | 18.9% | 0.62 | −63.0% |

### A. Full history, lookback 60, 10 bps
| | CAGR | Volatility | Sharpe | Max DD |
|---|---|---|---|---|
| Constant 52% BTC (matched exposure) | 20.7% | 34.9% | 0.71 | −56.8% |
| Constant 70% BTC (matched volatility) | 25.1% | 46.6% | 0.71 | −68.8% |
| TSMOM 60 | 47.0% | 46.6% | 1.06 | −60.2% |

### C. Random timing, same on/off pattern (1,000 shifts), full history
| Statistic | Real TSMOM | Random-timing median | 5–95% | p-value |
|---|---|---|---|---|
| Max drawdown | −60.2% | −74.4% | −88.5% … −61.1% | **0.047** |
| Sharpe | 1.06 | 0.47 | −0.01 … 0.97 | **0.029** |
| CAGR | 47.0% | 11.6% | −11.8% … 42.0% | **0.030** |

## Reading
1. **The prediction was wrong.** Out of sample, TSMOM's max drawdown (−55.9%) is
   **identical** to just holding 60% BTC. Over the full history it's *worse* (−60.2% vs
   −56.8% for 52%). Owning less BTC gets you the same drawdown protection, with no trades
   and no costs.
2. **Against the fair risk benchmark (same volatility), TSMOM does better:** about 8
   points shallower drawdown and +0.15 Sharpe out of sample. So timing adds something
   *per unit of risk*, but only at low costs. At 30 bps the advantage is gone (−63.0% vs
   −63.4%, Sharpe 0.62 vs 0.64).
3. **Every constant-weight portfolio has the same Sharpe as buy & hold** (0.64 / 0.71).
   Scaling a position up or down changes return and risk in proportion, so Sharpe
   measures *skill*, independent of position size. That's why Sharpe, not drawdown, is
   the right way to compare strategies that carry different amounts of risk.
4. **Timing is better than random (p ≈ 0.03–0.05).** The same on/off pattern at random
   dates usually does *far worse* than constant exposure: median drawdown −74%. Being
   all-in or all-out at the wrong times concentrates risk. TSMOM's timing avoids that,
   consistent with 002's p ≈ 0.05. But it's still borderline, one asset, and in
   hindsight for the full-history test.
5. **Side observation:** in the late-2026 sell-off, TSMOM was in cash (drawdown ~−20%)
   while constant 52% BTC fell ~−40%. One episode is an anecdote, not evidence.

## Conclusion
TSMOM's "drawdown protection" is **mostly just owning less BTC**: a constant 50–60%
position matches it with zero trading. Its timing adds a small, borderline-significant
improvement in risk-adjusted return that disappears at retail costs. **Still not a
tradeable edge.** If the goal is simply smaller crashes, hold less BTC.

Trials logged: 11 (001–002) + 1 = **12**.

## Next
- [ ] Fixed lookback ensemble (20/40/60/120) instead of walk-forward picking the best.
- [ ] Same tests on ETHUSDT: does the timing effect generalise?
- [ ] Block bootstrap null to evaluate vol targeting.
