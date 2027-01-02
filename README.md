# algo-trading-lab

A from-scratch research lab for learning systematic trading. This is a learning project
first: the goal is to build the skills to tell a real edge from a lucky backtest, and
only then decide whether any strategy deserves real capital.

New to quant or trading? Start with the **[beginner's guide](docs/beginners-guide.md)**:
a plain-language walkthrough of the whole project.

## Ground rules

1. **No real money until a strategy passes every stage below.** No exceptions for a
   "really good backtest".
2. **Costs are on from the first run.** A strategy that only works at 0 bps doesn't work.
3. **Every new strategy passes `check_no_lookahead` before any of its numbers are trusted.**
4. **Parameters are chosen in walk-forward, never by eyeballing the full-history grid.**
5. **Count your trials.** Every variant tried goes in the experiment log. Testing 50
   variants and reporting the best one is how you fool yourself.
6. **Run the synthetic control.** If a method "finds an edge" in random-walk data, the
   method is the problem.
7. **Failed experiments are written up too.** They're the evidence that the process works.

## Layout

```
src/algolab/
  data.py         download, cache and validate OHLCV data; zero-edge synthetic generator
  backtest.py     vectorized engine (signal at close t -> position over bar t+1, costs on turnover)
  metrics.py      Sharpe (+ standard error), CAGR, drawdown, turnover, cost drag
  strategies.py   buy & hold, time-series momentum, MA crossover, volatility targeting
  validation.py   lookahead checker, walk-forward optimisation, parameter sensitivity
scripts/
  run_baseline.py       experiment 001 (prints sanity warnings if results look too good)
  run_noise_control.py  experiment 002: permutation test against shuffled-return worlds
  run_exposure_control.py  experiment 003: TSMOM vs constant-weight and random-timing benchmarks
experiments/      one markdown write-up per experiment
docs/             beginner's guide
tests/            tests that pin down timing, costs and lookahead
```

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python scripts/run_baseline.py --synthetic    # control: zero-edge random walk
python scripts/run_baseline.py                # BTC/USDT daily, downloads from Binance once
python scripts/run_baseline.py --cost-bps 30  # cost stress test
python scripts/run_noise_control.py           # is the result distinguishable from noise?
python scripts/run_exposure_control.py        # is it timing, or just owning less?
```

Data comes from Binance's public market-data endpoint (`data-api.binance.vision`): no
account or API key needed. It's cached in `data/` (gitignored).

## Roadmap

| Stage | Goal | Exit criterion |
|---|---|---|
| 1. Engine | Backtester, metrics, tests, data pipeline | Can explain every line; tests pass |
| 2. Baselines | Buy & hold, TSMOM, MA crossover on BTC | Experiment 001 written up |
| 3. Validation | Walk-forward, sensitivity, cost stress, synthetic controls, deflated Sharpe | Can reject strategies with evidence |
| 4. Breadth | Multi-asset (ETH, FX majors), multiple timeframes, portfolio of signals | A signal that survives across assets |
| 5. Execution realism | Event-driven backtest, intrabar fills, funding/swap costs, broker spread data | Live-vs-backtest model |
| 6. Paper trading | 4–8 weeks live paper | Live tracking error measured and acceptable |
| 7. Real capital (decision) | Small size, hard kill switch | Only if 1–6 pass |

## Reading list (in order)

1. Robert Carver, *Systematic Trading*: realistic expectations, position sizing.
2. Ernest Chan, *Quantitative Trading*: the practical research workflow.
3. Marcos López de Prado, *Advances in Financial Machine Learning*, ch. 7, 11, 14: why most backtests lie.
4. Moskowitz, Ooi & Pedersen (2012), *Time Series Momentum*: the paper behind the baseline.
