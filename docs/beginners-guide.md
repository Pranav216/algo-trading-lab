# Beginner's guide to this project

A plain-language walkthrough of everything in this repo, for someone with no background
in quant finance or trading. Read it once from top to bottom; it takes about 20 minutes.

**Contents**
1. [The big idea](#part-1-the-big-idea)
2. [The project, piece by piece](#part-2-the-project-piece-by-piece)
3. [What we found so far](#part-3-what-we-found-so-far)
4. [Where this goes next](#part-4-where-this-goes-next)
5. [Glossary](#part-5-glossary)
6. [Check your understanding](#part-6-check-your-understanding)

---

## Part 1: The big idea

### What is trading?
You buy something, here Bitcoin (BTC), hoping to sell it later for more. The hard part
is deciding **when** to own it and when to stay out.

### What is algorithmic trading?
Instead of deciding by gut feeling, you write down **exact rules** a computer can follow.
Think of it as a recipe:

> "Every evening, check X. If X is true, own Bitcoin. If not, hold cash."

No emotions, no "I have a feeling about this week". Just rules.

### The central problem
Anyone can invent a rule. **How do you know whether it works before you risk real money?**

The usual answer is to test it on the past: pretend you followed the rule from 2017 to
today and see what would have happened. That's called a **backtest**.

The danger is that backtests are very easy to fool yourself with. Think of a student who
memorises last year's exam answers. They score 100% on last year's paper, then fail the
real exam, because they learned the answers, not the subject. **Most of this project is
machinery to stop you from being that student.**

---

## Part 2: The project, piece by piece

The project is a pipeline. Each step is a file in the repo:

```
 1. Get price history        →  src/algolab/data.py
 2. Define the rules         →  src/algolab/strategies.py
 3. Simulate trading         →  src/algolab/backtest.py
 4. Score the results        →  src/algolab/metrics.py
 5. Try to break it          →  src/algolab/validation.py, tests/
 6. Write down what we found →  experiments/*.md
```

### Step 1: The data (`data.py`)

We download Bitcoin's price for every day since August 2017, from Binance, a large crypto
exchange. It's free and needs no account.

Each day is summarised as one **candle** with four prices:

| | Meaning |
|---|---|
| **Open** | the price when the day started |
| **High** | the highest it went that day |
| **Low** | the lowest it went that day |
| **Close** | the price when the day ended |

We mostly use **close**. That's about 3,400 days of data.

Two small but important details in that file:
- **We throw away today's candle if the day isn't over.** An unfinished day's "close"
  isn't final. Using it would be like judging a football match at half-time.
- **We check the data for errors**, such as a "high" lower than the "close", which is
  impossible. Garbage data gives garbage results, and nothing warns you.

**Why Bitcoin?** The data is free and clean, and it trades 24/7 with no weekends or
holidays, which keeps things simple while learning.

### Step 2: The rules, called "strategies" (`strategies.py`)

We test four recipes:

**A. Buy and hold.** Buy Bitcoin on day one and never touch it. This is the
**benchmark**: the do-nothing option. If a clever strategy can't beat doing nothing,
it's pointless. This is the most important row in every table.

**B. Trend-following, "TSMOM" (time-series momentum).** Every evening, ask: *is
Bitcoin's price higher than it was 60 days ago?*
- Today $95,000, 60 days ago $80,000 → it's been rising → **own Bitcoin**.
- Today $95,000, 60 days ago $110,000 → it's been falling → **hold cash**.

The idea is that things that have been rising tend to keep rising for a while, and things
that have been falling tend to keep falling. It's one of the best-documented patterns in
finance research. The "60" is the **lookback**, and we also test 10, 20, 40, 90, 120, 180
and 250 days.

**C. Moving-average crossover.** A moving average is the average price over the last N
days. This rule owns Bitcoin when the 20-day average is above the 100-day average: recent
prices are higher than longer-term prices, so it's trending up. It's the most popular
retail indicator, and it's included so you can see how it really performs.

**D. Volatility targeting.** The same trend signal as B, but with a volume knob. When
Bitcoin is swinging wildly, own less of it; when it's calm, own more, never more than
100%. It's like driving slower in a storm.

### Step 3: The simulator (`backtest.py`)

This takes a strategy's decisions and calculates what would have happened to your money.
Two rules make it honest.

**Rule 1: the one-day delay (the `.shift(1)`).**
The strategy decides **after** seeing today's closing price. So the earliest it can act
is at that close, and it only experiences **tomorrow's** price move.

> You decide on Monday evening, after Monday's close, to buy. You get Tuesday's gain or
> loss. You can't get Monday's, because Monday is already over.

Remove that delay and the simulator lets the strategy earn Monday's move with a decision
made after Monday was already known. It's like **betting on a horse race after it's
finished.** Deleting that one `.shift(1)` turns an ordinary strategy into a fake
285%-per-year one (see Part 3).

**Rule 2: every trade costs money.**
Each time you buy or sell, you pay fees and a small price disadvantage (the **spread**:
the gap between the buying price and the selling price). We charge **0.10% per trade** by
default, about what Binance charges. Retail CFD brokers often cost more, which is why we
also test 0.30%. A strategy that trades a lot can look great before costs and lose money
after them.

### Step 4: The scorecard (`metrics.py`)

| Measure | Plain meaning |
|---|---|
| **Total return** | $1,000 became how much? |
| **CAGR** | the same result expressed as an average yearly growth rate |
| **Volatility** | how bumpy the ride was |
| **Max drawdown** | the worst fall from a high point. −83% means $10,000 dropped to $1,700 at one point |
| **Sharpe ratio** | return per unit of bumpiness: how much reward you got for the stress you took |
| **Sharpe stderr** | **how uncertain that Sharpe number is.** The honesty column |
| **Turnover / cost drag** | how much you traded, and how much it cost you per year |
| **Exposure** | share of days you held any Bitcoin |
| **Hit rate** | share of days in the market that were winning days |

Rough guide to Sharpe on daily data: below 0.5 is poor, 0.5–1.0 is decent, 1.0–2.0 is
good if it's real, and above 2.0 is probably a bug.

A rough 95% range for the true Sharpe is **Sharpe ± 2 × stderr**. If two strategies'
ranges overlap heavily, you can't say one is better.

### Step 5: Trying to break it (`validation.py` and `tests/`)

This is the part that separates real research from fooling yourself. Each tool catches a
different kind of self-deception.

**🔍 Lookahead check: "did the strategy peek at the future?"**
We compute the strategy's decision for a given day twice: once with all the data, and
once with everything after that day deleted. If the decision changes, the strategy was
using future information. It's like covering the answers and checking the student still
gets the same result.

**📝 Walk-forward testing: "practice exams vs the real exam".**
Remember the student who memorised old answers? Walk-forward stops that:
1. Look only at the **past 2 years**. Pick the lookback that worked best there (the
   practice exams).
2. Use that lookback for the **next 6 months**, which it has never seen (the real exam).
3. Move forward 6 months and repeat.

Join all the real-exam periods together and you get an honest track record. The gap
between how good it looked in practice and how it did in the real exam is the
**overfitting tax**.

```
Data:   2017-08 ──────────────────────────────────────────── 2026-12
Fold 1: [==== train 2y ====][ test 6m ]
Fold 2:        [==== train 2y ====][ test 6m ]
Fold 3:               [==== train 2y ====][ test 6m ]
 ...                                 ...slides forward 6 months each time
```

**🧂 Parameter sensitivity: "does the recipe still work with a bit more salt?"**
If the strategy works with a 40-day lookback but fails at 30 and 50, that's luck. A real
effect works across a range of settings.

**🃏 The shuffle test (experiment 002): "could pure luck do this?"**
Take every one of Bitcoin's ~3,400 daily price moves, write each on a card, **shuffle the
deck**, and lay the cards out again. You get a fake Bitcoin history made of the same real
daily moves, in random order. Do that 1,000 times, run the same strategy on every fake
history, and compare with real Bitcoin. If real Bitcoin's result is ordinary among the
fakes, luck could explain it. The **p-value** is the share of fake histories that did at
least as well as the real one.

**🚨 Sanity warnings: a smoke alarm.**
If a result looks too good (Sharpe above 2, say), the script prints a big warning. In
this field, too good to be true almost always means a bug.

**✅ Automated tests (`tests/`).**
Small checks that run in a second with `pytest` and confirm the machinery still works:
the one-day delay is there, costs are charged correctly, and the lookahead detector
catches a cheater. Run them after every change.

### Step 6: Writing it down (`experiments/`)

Every experiment gets a write-up:
- **Hypothesis:** what we expected.
- **Method:** exactly what we did, fixed *before* seeing results.
- **Results:** the numbers.
- **Honest reading:** what they mean.
- **Trials count:** how many things we've tried so far.

Why count trials? If you test 100 random ideas, about 5 will look good by pure luck.
Counting keeps you honest about that.

---

## Part 3: What we found so far

**Experiment 001: does trend-following beat holding Bitcoin?**
([full write-up](../experiments/001-tsmom-btc.md))
- **First look, using the whole history:** trend-following earned 47% a year against 29%
  for holding, with a much smaller worst crash. Looks amazing.
- **But** that used hindsight: we picked the lookback knowing how it would turn out.
- **The honest walk-forward test:** 28% a year against 22%, and a Sharpe of 0.79 against
  0.64. The difference is **smaller than the margin of error**.
- **At broker-level costs (0.30%)**, the advantage disappears completely.

**The bug exercise.** Deleting one `.shift(1)` in `backtest.py` produced +2,000,000% and
a Sharpe of 3.5, and walk-forward didn't notice, because the leak was equally present in
the practice and real exams. Lesson: validation tools catch overfitting, not bugs. You
need the tests and the smoke alarm as well.

**Experiment 002: could luck explain 001?**
([full write-up](../experiments/002-noise-control.md))
- About **1 in 20** shuffled fake histories beat holding by as much as real Bitcoin did.
  That's borderline: maybe something real, maybe luck.
- The smaller-crash benefit shows up in shuffled histories too. Most of it comes from
  simply **holding cash half the time**, not from clever timing. Experiment 001 had
  called it "robust"; the shuffle test showed otherwise, and the write-up was corrected.
  That's the process working.

**Experiment 003: timing, or just owning less?**
([full write-up](../experiments/003-exposure-control.md))
- Simply holding **60% of your money in Bitcoin, all the time, with no trading** had
  exactly the same worst crash as trend-following (−55.9%) in the honest test.
- So most of the "crash protection" came from owning less Bitcoin, not from clever
  timing.
- Compared fairly (same amount of bumpiness), trend-following was slightly better, but
  only at low trading costs.
- Side lesson: scaling a position up or down never changes its Sharpe ratio. That's why
  Sharpe is the right way to compare strategies that carry different amounts of risk.

**Bottom line:** no money-making strategy found yet. Most rules don't survive honest
testing, so that's the normal outcome. What exists now is a working machine that can tell
a real edge from a lucky one, and that machine is the real asset.

---

## Part 4: Where this goes next

| Stage | What | Status |
|---|---|---|
| 1. Build the machine | data, simulator, scorecard, tests | ✅ done |
| 2. Simple strategies | buy & hold, trend-following | ✅ done (exp 001) |
| 3. Learn to kill strategies | walk-forward, shuffle test, smoke alarms, fair benchmarks | ✅ done (exp 002–003) |
| 4. Breadth | Does it work on ETH? On 4-hour candles? | next |
| 5. Realism | better cost modelling, how orders actually fill | later |
| 6. Paper trading | run it live with fake money for 1–2 months | later |
| 7. Real money decision | only if everything above passes | much later |

---

## Part 5: Glossary

| Term | Plain meaning |
|---|---|
| Backtest | testing rules on past data |
| Benchmark | the do-nothing option you must beat (buy and hold) |
| Candle | one period's open, high, low and close prices |
| Strategy / signal | the rule that says own it or don't |
| Lookback | how many days back the rule looks |
| Lookahead bias | accidentally using future information, i.e. cheating |
| In-sample | data used to choose or tune the rule (practice exams) |
| Out-of-sample (OOS) | data the rule never saw (the real exam) |
| Overfitting | a rule that memorised the past instead of learning a pattern |
| Walk-forward | repeatedly tuning on the past and testing on the next unseen period |
| Drawdown | a fall from a previous high |
| Volatility | how much returns swing around |
| Sharpe ratio | reward per unit of bumpiness |
| Standard error | how uncertain an estimate is |
| p-value | the chance luck alone would produce a result this good |
| Costs / spread | what every trade costs you |
| Turnover | how much of the account is traded per year |
| bps (basis points) | hundredths of a percent: 10 bps = 0.10% |

---

## Part 6: Check your understanding

Answer these in your own words before moving on. If you can't, reread the section named
in brackets.

1. Why must the simulator apply a one-day delay between a decision and its result?
   *(Step 3)*
2. A strategy shows Sharpe 1.5 with stderr 0.8. Is it proven better than one with Sharpe
   0.7? *(Step 4)*
3. Why is the "best" lookback's in-sample Sharpe almost always higher than its
   out-of-sample Sharpe? *(Step 5, walk-forward)*
4. You shuffle Bitcoin's daily moves like a deck of cards. Do you end up at the same
   final price? Think about multiplying a set of numbers together in a different order.
   *(Step 5, shuffle test)*
5. Trend-following makes money by catching streaks: runs of up days in a row. What
   happens to the streaks when you shuffle the deck? *(Step 5, shuffle test)*
6. Walk-forward didn't catch the deleted `.shift(1)`. Which tools did, and why?
   *(Part 3)*
