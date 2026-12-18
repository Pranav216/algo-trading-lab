# 001: Time-series momentum on BTC/USDT daily

**Status:** synthetic control done; real-data run pending (data download).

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

## Real data: BTCUSDT
_TODO: run `python scripts/run_baseline.py`, paste the tables, answer:_
1. Does TSMOM beat buy & hold on Sharpe and drawdown, or only on drawdown?
2. Is the sensitivity grid a plateau or a spike?
3. Out-of-sample Sharpe vs in-sample: how big is the tax compared with the synthetic control?
4. Does it survive 30 bps?
5. Run 20 synthetic seeds: how often does noise beat the real-data result?

## Conclusion
_Pending._
