# Swing-trade research: large caps, holds of days to 2 months

Universe: 68 US large caps (today's survivors, so results are flattered), daily data from yfinance, 1999+, no costs.
Entries at the next open after the signal day unless stated. "Excess" = vs SPY; "alpha" = return minus beta x QQQ
(beta from the prior 252 days). From the ORCL section on, every study also reports the best high reached
(hindsight) and % of events hitting +10/+20/+30/+40% before a stop (tradable). All scripts in `backend/`, run with `deck-stack exec backend -- python <script>`.

## 1. Dip entries, 5-21 day holds (`swing_entry.py`)

- Deep-drop entries (drawdown hits -15%, 63d Sortino < -3) earn a lot per trade but cluster in crashes:
  max drawdown -60% to -75%, Sharpe 0.3-0.6.
- RSI(2) < 10: Sharpe about 0.95 but noisy (about 15 signals per stock per year).
- RSI(2) < 2 above the 200d average: 1.4 signals per stock per year, Sharpe 1.00 at 21 days.
- **Leader filter (12m return vs SPY > 0) matters more than the indicator.** Dips on laggards are about 0 since 2006.

| Dip on leaders above 200d | 5d mean | 21d mean | 21d Sharpe | 21d max DD | per stock/yr |
|---|---|---|---|---|---|
| random day | 0.28% | 1.28% | 0.84 | -47% | - |
| RSI(2) < 2 | 0.95% | 1.99% | 0.97 | -41% | 0.9 |
| Bollinger z < -2 | - | 1.99% | 0.82 | -31% | 1.9 |
| Stochastic(5) < 5 | - | 1.93% | 0.87 | -33% | 3.5 |
| IBS < 0.1 | - | 1.62% | 0.89 | -38% | 9.9 |
| RSI(2) < 2 on laggards | 0.33% | 0.81% | 0.42 | -63% | 0.5 |

## 2. Pre-earnings run-up (`preearn_by_stock.py`, `per_stock_patterns.py`)

- All stocks: +0.3% vs SPY over the 10 days before the report. It starts about day -10, strongest the last 5 days.
- Run-up stocks (MSFT NVDA AVGO V DIS MA ORCL JPM CAT): about +1.6% by day -1. MSFT +1.07% over 10d, 64% up,
  steady in both halves; +2% when MSFT is in a 10%+ drawdown (n 29).
- Tradable out of sample: stocks whose past t-stat > 2 → +0.40%, 57% up, +0.46% since 2015.
- Only per-stock pattern that beat chance out of sample (z 2.5 / 3.7).

## 3. Do per-stock patterns change by period? (`pattern_regimes.py`)

- After removing market-wide years and overlapping trades, per-stock period changes are at chance level (0-4%).
- Drivers across stocks: volatility helps the Sortino crossover, RSI(2) and run-up; momentum helps RSI(2) and drops;
  the earnings beat rate has no effect.

## 4. Selling MSFT when its 63d Sortino falls from a peak (`sortino_peak_sell.py`)

- Peak >= 5 then down 3: MSFT lagged SPY by 1.2% over 63d, 43% up (vs +1.2% on an average day).
  About 10-15 separate episodes. A trim signal for MSFT only: across all 68 it does not hold.

## 5. Big moves, +10-40% in 1-2 months (`big_moves.py`)

Hold 42 trading days; bracket = +20% target / -10% stop.

| Setup (all 68) | n | 42d mean | >= +10% | >= +20% | <= -10% | bracket mean, win% |
|---|---|---|---|---|---|---|
| random day | 449k | 2.6% | 22% | 6% | 12% | 1.6%, 54% |
| **earnings gap up >= 10%** | 157 | 7.5% | 39% | 15% | 13% | **5.1%, 61%** (same both halves) |
| earnings gap up >= 5% | 648 | 4.3% | 29% | 9% | 12% | 3.0%, 57% |
| drawdown <= -40%, back above 50d | 700 | 4.8% | 43% | 27% | 28% | 1.6%, 41% (lottery) |
| 3m return > 30% at 52w high | 2149 | 4.8% | 30% | 14% | 18% | 1.9%, 48% |

By hold, earnings gap up >= 10% leads at every horizon: +2.0% at 5d, +3.8% at 10d, +4.7% at 20d, +7.5% at 42d.

**MSFT:** a random day reaches +20% in 2 months only 4.5% of the time. Only edge: earnings gap up >= 5%
(n 16): +5.9% at 42d, 88% up, no -10% outcomes, but only +1-2% at 5-20d, so hold the full 2 months.
Earnings gap down >= 5%: loses at every hold. Momentum and drawdown-reclaim setups lose on MSFT.

## 6. MSFT vs QQQ (`msft_vs_qqq.py`)

- QQQ explains about 50-60% of MSFT's 21d moves (R^2 0.60 since 2020); beta about 0.9.
- QQQ above/below its 200d does not improve MSFT's setups; MSFT's random-day 42d return was higher with QQQ below
  its 200d (+2.9% vs +2.1%).
- Drawdown hits -15%: +3.0% at 42d, 73% up with QQQ above its 200d; 50/50 below.
- State on 2026-12-18: MSFT -18.5% off its high, -9.8% vs 50d, +0.9% vs 200d; QQQ -1.2% vs 200d, -10.8% off high.

## 7. Who has stock-specific alpha when QQQ is weak (`qqq_weak_who.py`)

Per weak-QQQ spell (each spell counted once), beta-adjusted 42d alpha:

| QQQ below 200d (17 spells) | beta | alpha 42d | % spells > 0 | t | extra vs its usual alpha |
|---|---|---|---|---|---|
| META (6 spells) | 1.26 | +7.4% | 100% | 3.6 | +5.9 |
| NKE | 0.52 | +3.9% | 76% | 3.1 | +3.5 |
| AVGO (7 spells) | 1.15 | +5.2% | 86% | 3.0 | +2.8 |
| IBM | 0.51 | +2.9% | 71% | 2.7 | +2.8 |
| TGT | 0.57 | +4.1% | 65% | 2.4 | +3.4 |
| LOW | 0.59 | +5.0% | 59% | 2.1 | +4.0 |
| ORCL | 0.94 | +4.2% | 82% | 2.0 | +4.1 |
| NVDA | 1.46 | +4.1% | 59% | 1.8 | +0.1 (no weak-market edge) |
| MSFT | 0.79 | -0.1% | 35% | -0.1 | -0.5 |

Best alpha days 30-45 (hindsight: max over days 30-45 of stock high / entry open minus beta x QQQ close / entry open;
always > 0, so compare 'extra vs all days', not its t): META +13.9% (extra +6.6), NVDA +13.3 (+0.6), AVGO +11.0 (+2.8),
LOW +10.6 (+4.5), ORCL +10.0 (+4.4), TGT +9.9 (+4.0), NKE +9.0 (+3.8), MSFT +4.4 (-0.2). Same ranking as fixed 42d.

7 of 68 stocks have t > 2 (about 1.6 by chance), but they share the same market episodes. Raw (not beta-adjusted)
42d returns are highest for high-beta tech (CRM, META, NVDA, AVGO +14-18% when QQQ is 10%+ off its high): that is
leverage to the rebound, not stock-specific.

## 8. Rebound basket as one timed trade (`rebound_basket.py`)

Buy on the signal day, hold 42d, one trade at a time. Core 5 = ORCL NKE TGT LOW IBM (picked in-sample).
Mean 42d return / win%:

| Trigger | n | QQQ | SPY | all 68 | core 5 | core+META+AVGO | best sectors |
|---|---|---|---|---|---|---|---|
| QQQ first close below 200d | 24 | 3.6 / 67 | 2.0 / 71 | 2.5 / 71 | 0.7 / 54 | 1.9 / 58 | XLK 3.3, XLP 2.5 |
| QQQ first close 10%+ off high | 26 | 5.5 / 77 | 4.5 / 81 | 4.9 / 81 | 4.2 / 65 | 5.8 / 69 | XLK 6.3, XLY 4.6 |
| day 20 of QQQ below 200d | 15 | 0.0 / 53 | 0.9 / 60 | 0.8 / 60 | 4.3 / 67 | 4.9 / 67 | XLE 4.9, XLI 2.1 |
| SPY first close below 200d | 22 | 6.5 / 82 | 4.3 / 82 | 5.6 / 82 | 3.1 / 64 | 4.4 / 68 | XLK 5.9, XLU 4.2 |
| SPY first close 10%+ off high | 13 | 3.4 / 69 | 2.6 / 69 | 2.6 / 77 | 4.4 / 77 | 5.0 / 92 | XLI 3.8, XLY 3.5 |
| day 20 of SPY below 200d | 14 | 1.5 / 50 | 3.4 / 64 | 4.7 / 71 | 7.2 / 71 | 7.4 / 71 | XLB 7.4, XLE 6.8, XLI 6.4 |

- On the first day of weakness, the basket does **not** beat QQQ: just buying QQQ/XLK is as good or better.
- Once weakness has lasted (day 20 below the 200d), the core basket beats QQQ by about 4-6%, and cyclical sectors
  (XLB, XLE, XLI) lead, while QQQ/XLK are flat. Worst trades are still -25% for every basket.
- A -10% stop per stock hurts the mean on every trigger (it sells the bottom of the dip).
- Picking the top 5 from earlier spells only (honest, out of sample) does not reliably beat the fixed core 5.

## 9. Alpha + timing indicator (`weak_alpha_dips.py`)

Inside QQQ weak spells, first day an indicator fires, hold 42d:

| Indicator | core 5: 42d return | alpha | 1999-2012 / 2013-26 alpha | other 63: alpha |
|---|---|---|---|---|
| any weak day | 3.2% | 1.7% | 2.0 / 0.8 | 0.6% |
| **RSI(2) < 5** | **5.5%** | **3.5%** | 4.2 / 1.9 | 1.6% |
| Bollinger z < -2 | 5.4% | 3.3% | 4.2 / 1.6 | 1.2% |
| Stochastic(5) < 5 | 4.8% | 3.0% | 3.5 / 1.6 | 1.6% |
| 5-day low then up close | 3.9% | 2.4% | 3.5 / 0.2 | 0.7% |
| close crosses above 50d | 1.4% | 0.6% | 1.0 / -0.7 | 0.3% |

- A short-term oversold dip (RSI(2), Bollinger, Stochastic) on the weak-market alpha names roughly doubles their
  alpha vs buying any weak day; it works on the other 63 too, but less.
- Breakout-style triggers (reclaiming a moving average) add nothing.
- The edge is smaller since 2013 in every row.

## 10. Sections 7-9 combined: SPY core + weak-market dip buys (`weak_combo.py`)

QQQ weak spell + first RSI(2) < 5 on a stock, buy the next open, exit at a target or day 42; 5 slots of 20%, idle
slot in SPY. SPY buy and hold: 8.3% CAGR, DD -55% (1999-2012 2.5%, 2013-2026 14.1%).

| Names | target | trades | mean | win | CAGR / DD | 1999-2012 | 2013-2026 |
|---|---|---|---|---|---|---|---|
| core 7 (ORCL NKE TGT LOW IBM META AVGO, in-sample) | none | 222 | 4.8% | 64% | 13.3 / -45 | 9.6 | 16.8 |
| core 7 (in-sample) | +15% | 248 | 4.5% | 68% | 15.2 / -45 | 11.8 | 18.5 |
| walk-forward top 7 (past spells only) | none | 164 | 3.3% | 62% | 10.0 / -53 | 5.0 | 14.9 |
| walk-forward top 7 | +15% | 178 | 2.9% | 62% | 8.5 / -57 | 4.0 | 13.1 |
| all 68 | none | 365 | 4.1% | 63% | 14.2 / -48 | 16.8 | 11.4 |
| all 68 | +10% | 493 | 2.8% | 70% | 15.7 / -49 | 18.2 | 13.1 |
| all 68 | +15% | 425 | 2.9% | 66% | 19.6 / -44 | 16.8 | 22.4 |

- Picking the alpha names honestly (walk-forward) adds nothing: about SPY. The core 7 edge is in-sample. All 68 is best.
- Waiting for spell day 20 lowers CAGR in every row.
- All 68, target 12-25% x 3/5/8 slots: CAGR 9-20%, median about 13%; DD -41 to -62%. The 19.6% row is a lucky
  setting. Honest read: about 12-15% CAGR vs SPY 8.3%, same drawdown as SPY.
- Dip trigger swapped (all 68, 5 slots, no target / +12 / +15 / +20%): CAGR RSI(2) < 5 12-20, RSI(14) < 30 10-12
  (DD to -74), 3 down closes 11-15, 5d return <= -8% 11-14, Bollinger z < -2 10-14. No trigger is clearly better: about
  12-14% for all. With 80-500 signals a year for 5 slots, which stock gets bought is close to random, so one setting can
  swing 12% to 20%. The edge is buying a large-cap dip while QQQ is weak, not the exact trigger.
- Survivors flatter dip buys (dead stocks missing), no costs. Walk-forward top 7 at Dec 2026: AVGO CVX IBM META NKE TGT XOM.

- Past alpha as the pick order among same-day signals (all 68, RSI(2) / Bollinger x 4 targets, mean CAGR): lowest
  score 13.3, trailing 3y alpha 13.4, past weak-spell alpha t 12.9, trailing 1y alpha 12.3, LOWEST trailing 1y alpha
  13.1. Past alpha does not pick better dips.

## 11. Alpha as an event (`alpha_events.py`)

First day a stock's trailing 21d (or 10d) beta-adjusted alpha vs QQQ is extreme for that stock (z vs its own prior
252d alpha volatility), buy the next open. Earnings gaps not removed.

| Event | where | n | 42d return | win | 42d alpha | 1999-2012 / 2013-26 alpha |
|---|---|---|---|---|---|---|
| 21d alpha z <= -2.5 (stock-specific drop) | all days | 1000 | 4.5% | 64% | +1.4 | 2.6 / 0.6 |
| 21d alpha z <= -2.5 | QQQ weak | 422 | 8.6% | 71% | +2.8 | 4.6 / 0.9 |
| 10d alpha z <= -2.5 | QQQ weak | 644 | 6.0% | 64% | +2.1 | 3.4 / 0.4 |
| 21d alpha z >= +2.5 (stock-specific surge) | QQQ weak | 345 | -0.7% | 51% | -2.5 | -3.1 / -1.8 |

- Stock-specific moves revert: a big drop beyond what beta explains is a buy, a big surge a sell/avoid, strongest in weak
  spells. The buy side has faded since 2013 (alpha +0.9).
- Banks in 2008 are the losers (GM -16, WFC -11, C -9, JPM -8 alpha): a drop that is real news keeps going.
- As the weak_combo trigger (all 68, 5 slots, idle SPY): about 15 signals/yr, mean trade 4.5-5.6%, win 64-70%, but
  CAGR only 11.2-11.5% (DD -44 to -57) vs about 13% for RSI(2): fewer trades leave more time in SPY.
- Combined (all 68, 5 slots, no target / +12 / +15 / +20%; CAGR range, worst DD; RSI(2) alone 11.9-19.6, -50):
  alpha-drop first then RSI(2) 11.8-13.9, -65; alpha-drop first then RSI(14) < 30 8.9-11.7, -73;
  RSI(2) & alpha z <= -1 10.4-11.2, -52; RSI(14) & alpha z <= -1 9.5-11.1, -69; RSI(14) < 30 alone 9.9-12.0, -74.
  Nothing beats RSI(2) alone. RSI(14) < 30 fires late (deep in a selloff) and has the worst drawdowns in every version.

## Current plan / open items

- MSFT: pre-earnings run-up from about Jan 8-12 to the last close before the late-January report; then hold 2
  months only if it gaps up >= 5%.
- Rebound: during a QQQ weak spell, buy RSI(2) < 5 dips in ORCL, NKE, TGT, LOW, IBM; hold about 42 days. QQQ is
  10%+ off its high and below its 200d now.
- Not tested: costs, options for leverage, portfolio of all signals at once, a wider (mid-cap) universe.

## Long-dated calls after a crash (`backend/crash_calls.py`)

Modeled, not real option prices: a 1-year call priced with Black-Scholes at realized 63-day vol x 1.15 as the implied vol,
bought at the close on the first day the stock's drawdown from its 252-day high reaches -20%, -30% or -50%, sold at the
model value after 42, 126 or 252 trading days. No bid/ask, no skew, no IV crush beyond the vol change.

All 68, at the money (call mean / median / % up; stock mean):

| Drop | n | 42d | 126d | 252d | stock 252d |
|---|---|---|---|---|---|
| -20% | 1075 | +24 / +12 / 59% | +29 / +1 / 51% | +49 / -15 / 46% | +20% |
| -30% | 637 | +29 / +19 / 63% | +31 / -1 / 50% | +55 / -7 / 49% | +25% |
| -50% | 170 | +32 / +23 / 68% | +29 / -8 / 46% | +79 / +16 / 54% | +45% |

- The mean is carried by a few huge winners; the median 1-year call loses money except after -50%.
- 42 days is the best hold: median positive, about 60-68% up, fewer calls losing half (4-7%).
- 10% out of the money: higher mean at 42d, but the median 1-year result is -51% to -74%.
- ORCL at the money, 126d: +11% (n 18) after -20%, +55% (n 11) after -30%, -27% (n 2) after -50%.
  Its 2000-02 events lost 76-100%; 2020, 2022 and 2008 events made +25% to +280%.
- Calls only pay when the crash is a dip, not the start of a bear market; the stock signal must pick which (see the weak-market alpha names).

## ORCL at -50% (Dec 2026) (`backend/orcl_now.py`)

ORCL's crash is its own, not the market's (QQQ only -11%). First hit of -40% / -50% from the 252d high, all 68, 1999+,
split by QQQ's drawdown that day. Stock return from the next open (mean / median / % up):

| Event | n | 21d | 42d | 126d | 252d |
|---|---|---|---|---|---|
| -50%, stock-specific (QQQ > -15%) | 27 | +4.8 / +2.9 / 63% | +9.0 / +9.7 / 67% | +21.9 / +10.0 / 56% | +32.1 / +23.9 / 56% |
| -50%, market crash | 105 | +10.3 / +6.7 / 71% | +11.1 / +10.9 / 62% | +21.0 / +12.2 / 64% | +46.8 / +40.9 / 72% |
| -40%, stock-specific | 74 | +0.5 / +0.4 / 53% | +6.3 / +6.9 / 62% | +13.3 / +12.4 / 64% | +32.7 / +28.3 / 60% |

- Own crashes rebound slower in the first month than market crashes; by 42d they are similar.
- ORCL's own -40% hit on 2025-12-12 kept falling: +3% at 21d, -15% at 42d, -42% at 252d.
- State on 2026-12-18: 120.46, -51% off high, +24% in 5 days, RSI(2) 99, +1.8% vs 50d, -18.6% vs 200d, 63d vol 73%.
  The dip entry (RSI(2) < 5) is not on: it has already bounced. 73% vol makes calls expensive.

Exit on a target instead of a fixed day: highest intraday high after entry (median) and % of events whose high hit the
target within 126 days before any low of -20% (a -20% stop):

| Event | n | best high 42d | best high 126d | +10% | +20% | +30% | +40% |
|---|---|---|---|---|---|---|---|
| -50%, stock-specific | 27 | +25% | +42% | 72% | 64% | 60% | 56% |
| -50%, market crash | 105 | +25% | +35% | 84% | 70% | 51% | 36% |
| -40%, stock-specific | 74 | +16% | +32% | 66% | 49% | 38% | 24% |
| -40%, market crash | 169 | +21% | +32% | 79% | 62% | 47% | 32% |

- The best high is hindsight (nobody sells the exact top); the target rows are tradable.
- After a -50% crash of its own, more than half reached +40% before a -20% stop. The rest are mostly stopped out, so
  the payoff is all or nothing.
- ORCL's 2025-12-12 -40% event: high +11% within 42d, then the -20% stop came before +20%.

## Redone with best high + targets (`backend/exits.py`)

Shared helper: buy the next open; best high within the hold (hindsight, median) and % of trades whose high hit each
target before the low hit the stop (tradable; a day touching both counts as stopped).

### Big moves, 42d, stop -20% (`big_moves.py`)

| Setup (all 68) | n | best high | +10% | +20% | +30% | +40% |
|---|---|---|---|---|---|---|
| random day | 449k | 8% | 38% | 12% | 4% | 2% |
| earnings gap up >= 10% | 157 | 13% | 64% | 36% | 15% | 9% |
| no earnings, gap up >= 4% on 3x volume | 279 | 11% | 53% | 27% | 16% | 10% |
| 3m return > 30% at a 52w high | 2149 | 11% | 52% | 25% | 14% | 7% |
| drawdown <= -30%, reclaims 50d | 1416 | 15% | 64% | 36% | 19% | 10% |
| **drawdown <= -40%, reclaims 50d** | 700 | **18%** | **69%** | **42%** | **25%** | **15%** |
| first 52w high in 6 months / squeeze / golden cross | | 7% | 33-36% | 8-10% | 3-4% | 1-2% |

- With targets, the drawdown-reclaim setups move from "lottery" to the best: the old -10% stop cut them; with a -20%
  stop, 42% reach +20%. The earnings gap >= 10% is second.
- Breakout setups (new high, squeeze, golden cross) are below a random day on every target.
- MSFT: no setup reaches +30% before a -20% low; random day +20% 9%. Drawdown reclaims: +10% 58-71%, +20% 14-17%.
  MSFT is a +10% stock in 2 months, not +20%.

### Dip entries, 21d, stop -10%, targets +5/+10/+20% (`swing_entry.py`)

| Setup | n | best high | +5% | +10% | +20% |
|---|---|---|---|---|---|
| random day | 451k | 5% | 49% | 20% | 4% |
| drawdown hits -15% | 6132 | 7% | 59% | 29% | 5% |
| 63d Sortino < -3 | 3305 | 7% | 59% | 32% | 10% |
| RSI(14) < 30 | 4519 | 7% | 59% | 29% | 8% |
| RSI(2) < 2 above 200d (best by Sharpe before) | 2449 | 5% | 50% | 21% | 4% |
| Bollinger / Stochastic dips on leaders | | 6% | 55% | 22-23% | 4% |

- The calm dips that had the best Sharpe (RSI(2) < 2 above the 200d) have no more upside than a random day: they are
  small, steady trades. Upside comes from the deep, volatile dips (drawdown -15%, Sortino < -3).

### Weak-QQQ alpha + indicator, 42d, stop -20% (`weak_alpha_dips.py`)

| Core 5 (ORCL NKE TGT LOW IBM) | n | best high | +10% | +20% | +30% |
|---|---|---|---|---|---|
| any weak day | 10785 | 11% | 52% | 18% | 6% |
| RSI(2) < 5 | 405 | 13% | 59% | 24% | 9% |
| Stochastic(5) < 5 | 557 | 12% | 56% | 23% | 9% |
| close crosses above 50d | 418 | 10% | 50% | 13% | 4% |

- RSI(2) < 5 is still the best trigger; realistic target on these names is +10% (59%), +20% only 24%.

### Rebound basket, 42d, per stock, stop -20% (`rebound_basket.py`)

| Trigger | who | n | best high | +10% | +20% | +30% |
|---|---|---|---|---|---|---|
| QQQ first close below 200d | QQQ | 24 | 8% | 38% | 8% | 0% |
| | core 5 | 120 | 7% | 33% | 6% | 2% |
| QQQ first close 10%+ off high | QQQ | 26 | 9% | 50% | 4% | 0% |
| | core 5 | 130 | 10% | 47% | 12% | 5% |
| day 20 of QQQ below 200d | QQQ | 15 | 8% | 33% | 7% | 0% |
| | core 5 | 75 | 12% | 57% | 20% | 5% |
| day 20 of SPY below 200d | SPY | 14 | 7% | 21% | 7% | 0% |
| | core 5 | 70 | 11% | 54% | 20% | 7% |
| | XLB XLE XLI | 42 | 9% | 45% | 12% | 5% |

- Index rebounds cap at about +10% (QQQ never +30%). The core 5 after day 20 is the only basket with a real +20% tail
  (20%). For +20-40% moves the drawdown-reclaim and post-crash setups are far better than any rebound basket.

## Crash then turn: the +20-40% setup (`backend/dd_reclaim.py`)

User trades RSI(14), not RSI(2): triggers are RSI(14) and moving-average reclaims. First day the trigger fires while the
stock is <= -30/-40/-50% off its 252d high; 42d; targets before a -20% low.

| Drawdown, trigger | n | best high | +10% | +20% | +30% | +40% | hold 42d mean | +30/-20 mean |
|---|---|---|---|---|---|---|---|---|
| -30%, reclaims 50d | 1417 | 15% | 64% | 36% | 19% | 10% | 4.5% | 3.9% |
| -30%, RSI(14) first < 30 | 1302 | 17% | 67% | 38% | 21% | 11% | 8.3% | 5.4% |
| -40%, reclaims 50d | 700 | 18% | 69% | 42% | 25% | 15% | 4.8% | 3.9% |
| -40%, RSI(14) crosses above 30 | 603 | 21% | 72% | 49% | 28% | 17% | 9.8% | 5.2% |
| -40%, RSI(14) first < 30 | 629 | 22% | 74% | 50% | 30% | 18% | 11.7% | 6.4% |
| -50%, reclaims 50d | 317 | 22% | 72% | 51% | 35% | 23% | 7.5% | 6.2% |
| **-50%, RSI(14) crosses above 30** | 297 | 26% | 74% | 56% | 37% | 25% | 13.0% | 6.5% |
| **-50%, RSI(14) first < 30** | 309 | 28% | 76% | 57% | 39% | 26% | 14.3% | 6.9% |

- Deeper is better at every trigger; RSI(14) triggers beat moving-average reclaims at -40/-50%.
- **Fixed targets cut the winners:** holding 42d has a higher mean than any +20/+30/+40% target with a -20% stop
  (-50%, RSI(14) < 30: 14.3% vs 6.9%). The +20% is reached in 57% of trades, but the big ones keep going.
  Next test: trailing stop or sell half at +20% and let the rest run.
- Own crash vs market crash (-40%): RSI(14) triggers do better in market crashes (+20% hit 51-52% vs 43%);
  reclaiming the 200d works best after the stock's own crash (n 32: +20% 66%).
- Stable by period at -40%: +20% hit 40-55% in 1999-05, 2006-12, 2013-19 (small n), 2020-26.
- Firing 2026-12-09..18: NVDA (-41..-50%, RSI(14) back above 30, reclaims 20d), ORCL (-51%, reclaims 50d),
  ADBE (-44%, RSI(14) back above 30), QCOM (-32%, reclaims 50d), CRM (-31%), BA (-40%, RSI(14) < 30), F (-30%).
- Survivorship matters most here: crashed large caps that went bankrupt or were delisted are not in the 68.

## Bounce system: SPY core + crash buys (backend/bounce_system.py, backend/dd_trade.py)
Goal: capture the bounce, not an arbitrary X-day return. Entry = stock drawdown x RSI(14)/20d trigger x market regime
(QQQ drawdown, VIX, breadth = % of the 68 above their 50d) x stock filter (fast crash: <= 196d from the high; no
earnings gap <= -10% in the last year). SPY/QQQ tested the same way.

- Best stock entry: -40% off the 252d high, RSI(14) first < 30, breadth <= 25%, fast crash, no earnings gap.
  n 91, best high median 29%, +10/+20/+30% before -20%: 81/69/45%. 42d mean +21.7% (99-12 22.4, 13-26 20.0).
- Exits (per trade, that entry): hold 42d 21.7%, hold 63d 27.1%, RSI(14) > 70 or 63d 28.1% (best), -20% stop 18.1%,
  +30% target 20.5%. Stops and fixed targets cut the bounce; RSI(14) > 70 rides it.
- Index (SPY/QQQ): best -30% + RSI(14) < 30 + VIX > 30, n 16, 42d +8.8%. Too rare and too small to matter.
- Alone it is idle ~95% of the time (10 slots: CAGR 3-5%). As an overlay it works: hold SPY, sell a slot of SPY to buy
  each signal, back to SPY on exit.
  - Full sample 1999-2026 (SPY 8.4%, DD -55%): top 1 entry, 5 slots: CAGR 14.2%, DD -40%; top 10 entries, 5 slots: 16.7%, -50%.
  - Walk-forward (entries picked on 1999-2012, traded 2013-2026; SPY 14.3%, DD -34%): top 3, 5 slots: CAGR 17.5%,
    DD -36%, 48 trades, mean +30.8%.
- Dec 2026: NVDA fired 2026-12-15 (-40% RSI(14) first < 30, QQQ <= -15%, fast, no earnings gap). Not in the breadth <= 25% version.
- Gate score (dd_trade.py, 7 gates: breadth, VIX, -50%, fast, ADX > 30, no earnings gap, MACD turn): score >= 3
  42d mean 14.3% vs 11.7% for all; helps in both halves.
- Caveats: the 68 are today's survivors (flatters crash buys most: dead crashes are missing), no costs, signals cluster
  in 2000-02/2008-09/2020/2022.

### Drop bands playbook (bounce_system.py, rewritten)
Per drop band (stock off its 252d high), the drop situation + buy-back signal with the best hit rate of the band's
target before a -20% low, 42d window. Both halves must clear 35%. "fast" = <= 196d from the high; "no earnings gap" =
no earnings gap <= -10% in the last year.

| band | drop situation | buy-back signal | n/yr | best high med | +10 / +20 / +30 / +40% |
|---|---|---|---|---|---|
| -20..-25% | VIX > 25-30 or breadth <= 25% | RSI(14) back above 30 / close back above 20d | 5-8 | 12% | 62 / 25-30 / 7 / 1 |
| -25..-30% | breadth <= 25%, fast, no earnings gap | close back above 20d | 2.8 | 15% | 68 / 35 / 14 / 11 |
| -30..-40% | breadth <= 40%, fast, no earnings gap | RSI(14) back above 30 | 5.8 | 17% | 71 / 41 / 19 / 7 (weakest band) |
| -40..-50% | breadth <= 25%, fast, no earnings gap | RSI(14) first < 30 | 2.1 | 27% | 82 / 67 / 40 / 22 |
| <= -50% | breadth <= 40%, fast, no earnings gap | RSI(14) first < 30 | 1.6 | 33% | 82 / 73 / 50 / 39 |
| SPY/QQQ -20..-30% | breadth <= 25% or VIX > 30 | RSI(14) first < 30 | 0.5 | 13% | +5%: 100, +10%: 79 |

Rule: the drop must be market-wide (breadth/VIX) and fast; a stock-specific crash (earnings gap) bounces less.
Baseline (RSI(14) first < 30, any market) per band: +10% 52/57/62/72/76%.

All bands as one system, walk-forward (picked on 1999-2012, traded 2013-2026; SPY 14.3%, DD -34%):
top 2 entries per band, 5 slots of 20%, +20% target / -20% stop: 6.6 trades/yr, win 75%, 48% reach +10%, invested 25%;
CAGR 10.2% idle cash (DD -28%), 20.1% idle in SPY (DD -32%), losing years 1 of 14. Hold 63d / RSI(14) > 70 exits: 18.5-19.6%.
Full sample 1999-2026 (SPY 8.4%, DD -55%): 12-19% idle in SPY, DD -42..-55%.

## Bounce gates: triggers x gates per drop band (`backend/bounce_gates.py`)

The script tests 28 buy-back triggers and 32 gates on each drop band (68 stocks plus SPY/QQQ, 1999-2026, 42-day window). A target counts only if it is reached before a -20% low.

The triggers include:
- daily RSI(14) crossing a level, from 20 to 50;
- RSI(14) crossing its SMA14 or EMA9, with or without an RSI cap;
- the live weekly RSI(14) crossing a level or crossing its own average;
- the Pine DD BUY, the Sortino-RSI crossing its EMA, and the DD score crossing 0;
- 1, 2 or 3 bullish RSI divergences in a row.

Rankings use the worse of the two halves (1999-2012 and 2013-2026). The walk-forward rows pick the rule on 1999-2012 only.

| Band | Best trigger | Best full-sample rule (n, n/yr) | Hit rates | Walk-forward 2013-2026 |
|---|---|---|---|---|
| -20..-25% | RSI first < 35 (base 53% reach +10%) | + very fast drop (<= 63d from the high) + SPY weekly RSI < 40 + breadth <= 25% (83, 3.0) | +10% 72, median best high 15.7% | RSI first < 25 + QQQ RSI < 30 + breadth <= 25%: 61% reach +10%, vs 49% for the trigger alone (n 23) |
| -25..-30% | weekly RSI first < 35 (base 59%) | + VIX > 30 + very fast drop + ADX > 30 (52, 1.9) | +10% 87, +20% 48, best high 20.1% | the rule with divergence x1 fell to 42% (vs 58% alone): overfit |
| -30..-40% | weekly RSI first < 35 (base 33% reach +20%) | + VIX > 30 + QQQ RSI < 30 + no earnings gap (48, 1.7) | +20% 56, +30% 31, best high 22.2% | n 8 reaching +20% 50%; exit at RSI(14) > 70 gave a mean of +21% |
| -40..-50% | weekly RSI crosses above 50 (base 48% reach +20%) | + QQQ <= -20% (101, 3.6) | +20% 49, best high 19.5% | the pick was too rare (n 1) |
| <= -50% | RSI first < 25 (base 50% reach +30%) | + VIX > 30 + ulcer > 15 + breadth <= 25% (53, 1.9) | +30% 70, +40% 51, best high 46% | RSI first < 25 + Sortino-RSI > EMA + ulcer > 15: 6 of 6 reached +10%, median best high 31.5% |
| SPY/QQQ -10% | weekly RSI crosses above 40 | + breadth <= 40% (34) | +5% 91% | |
| SPY/QQQ -15% | weekly RSI first < 35 (26) | | +5% 69% | 82% (n 11) |
| SPY/QQQ -20% | close back above 20d | + RSI > its SMA14 (36) | +5% 89%, +10% 58% | |

What helped:
- Weekly RSI is the best trigger on the -25%, -30% and -40% bands. Daily RSI first < 25-35 is best on the shallowest (-20%) and deepest (<= -50%) drops.
- RSI(14) crossing its own SMA14 or EMA9 sits mid-pack as a trigger (50-60% reach +10%), close to the first RSI < 30. As a gate ("RSI > its SMA14") it only helps the index -20% band (87% to 89%).
- Market gates matter most: VIX > 30, breadth <= 25%, SPY weekly RSI < 40, a fast drop. Pine Sortino-RSI > EMA helps the -25% and <= -50% bands. The Pine DD BUY and DD score > 0 triggers are mid-pack.
- RSI divergence, 1, 2 or 3 in a row (swing lows +-5 bars, each lower in price and higher in RSI): no edge. x1 is about as good as the base; x2 and x3 are rare (fewer than 1 per year per band) and not better. It was the walk-forward pick on the -25% band and failed out of sample.

Caveats: the gates are greedy picks out of 32 with n around 50, so the full-sample rows are optimistic; trust the walk-forward rows. Survivor stocks, no costs.

## LEAPS calls on the bounce signals (backend/leaps_bounce_bs.py model; engine/experiments/leaps_bounce.py real quotes)
Same base trigger per drop band as the bounce-gates study, one trade per stock per 63 sessions, ~1-year call at 1.1/1.2/1.3 x spot.
Model = Black-Scholes on closes, IV = 63d realized vol (vol crush included), no spread, no dividends; universe = today's large caps
(survivorship: no Lehman-type wipeouts). Mean per trade % (median), win %, 1.1x strike:

| band | n | TP +100% (all) | TP +100% 1999-2012 | hold to expiry (all) | +100% / -50% stop | stock RSI > 70 |
|---|---|---|---|---|---|---|
| -50% | 89 | 67 (100) 84% | 65 84% | 168 (21) 55% | 46 65% | 70 69% |
| -40% | 218 | 34 (100) 68% | 30 65% | 105 (8) 52% | 23 50% | 43 66% |
| -30% | 342 | 31 (100) 65% | 25 62% | 50 (-33) 43% | 17 46% | 30 62% |
| -25% | 292 | 35 (100) 66% | 24 60% | 70 (-29) 43% | 26 52% | 40 64% |
| -20% | 741 | 27 (100) 63% | 15 57% | 63 (-69) 39% | 15 45% | 31 59% |

- TP +100% is the only exit positive in every band and every period (1999-2012, 2013-19, 2020+); hold-to-expiry has a higher mean
  but a median of -30 to -100% below -50% drops (lottery ticket). The -50% stop cuts returns in half, roll-up adds nothing over TP.
- -50% band is the edge: 84% of calls double. 1.1x beats 1.2/1.3x on win rate; means are similar.
- Index (SPY/QQQ) bands: too few trades (6-18), 1.3x mostly expires worthless; not usable.

Portfolio (model, 1999-2026, 1.1x calls sold at +100% or expiry, w = % of equity per signal, cap = most of equity in open calls,
idle cash earns 0, max DD on realized P&L only so true DD is deeper):

| bands | w / cap | CAGR | max DD | worst year |
|---|---|---|---|---|
| -50 | 4% / none | 8.1 | -30.7 | -3.9 |
| -50 | 3% / 15% | 3.2 | -8.4 | -5.4 |
| -50, -40 | 4% / none | 16.3 | -34.1 | -17.7 |
| -50, -40 | 5% / 25% | 6.4 | -25.0 | -19.0 |
| -50..-30 | 4% / none | 22.3 | -54.2 | -33.5 |
| all bands | 2% / none | 14.9 | -97.2 | -90.1 |
| all bands | 4% / none | wiped out | | |
| all bands | 5% / 25% | 12.3 | -26.8 | -17.5 |

Signals cluster in long bear markets (2000-02, 2008): calls bought on each leg down expire together. Uncapped = ruin for the
shallow bands; capped = small return. Use only as a small sleeve (-50/-40 bands, <= 15-25% of capital) beside the wheel, not as a system.

Real quotes (ThetaData, 2020+, 1.1x) vs model, TP +100% mean / win: -50% band 78% / 88% vs 66% / 84% (n=17);
-40% band 41% / 71% vs 42% / 72% (n=56). The model matches real fills on TP +100%; it overstates stop and RSI > 70 exits
(stops at the bid whipsaw). -30/-25/-20 real bands: run still fetching.

Market-regime gates on the portfolio (model, 1.1x, TP +100%, w 5% / cap 25%; baseline -50,-40: 6.4 CAGR / -25.0 DD;
all bands: 12.3 / -26.8). No gate beats the baseline: each one cuts trades and CAGR more than drawdown.

| gate | -50,-40 CAGR / DD (n) | all bands CAGR / DD (n) |
|---|---|---|
| QQQ below 200d | 4.1 / -25.0 (237) | 5.6 / -42.0 (1004) |
| not QQQ below 200d | 3.2 / -19.3 (69) | 9.5 / -25.7 (675) |
| QQQ <= -20% | 2.5 / -22.2 (183) | 0.4 / -47.3 (614) |
| not QQQ <= -20% | 4.2 / -25.0 (123) | 11.5 / -27.0 (1065) |
| QQQ RSI x SMA14 in 5d | 4.4 / -17.8 (105) | 8.2 / -32.1 (603) |
| SPY weekly RSI < 40 | 3.8 / -17.0 (178) | 5.2 / -32.8 (689) |
| not SPY weekly RSI < 40 | 2.6 / -25.0 (128) | 10.5 / -35.1 (990) |
| VIX 15% off its 10d peak | 2.6 / -14.3 (32) | 3.9 / -33.8 (250) |

Daily marks + sizing by band (model, 1.1x, TP +100%). Open calls marked daily at their BS value: drawdowns are much
deeper than the realized-only numbers above, mostly when uncapped (calls bought early in 2000-02 / 2008 sit at -60-90%
before they recover or expire). Weighting the deeper bands more helps a little.

| bands | sizing / cap | CAGR | max DD daily (realized) | worst year |
|---|---|---|---|---|
| -50 | 5% / 25% | 5.4 | -19.9 (-13.3) | -8.8 |
| -50, -40 | 4% / none | 16.3 | -77.2 (-34.1) | -7.7 |
| -50, -40 | 5% / 25% | 6.4 | -35.1 (-25.0) | -13.4 |
| -50, -40 | -50 6%, -40 3% / 25% | 7.1 | -30.3 (-25.0) | -10.8 |
| all bands | 5% / 25% | 12.3 | -36.2 (-26.8) | -19.6 |
| all bands | 3% / 15% | 6.7 | -26.4 (-19.1) | -12.1 |
| all bands | -50 6%, -40 4%, rest 2% / 15% | 7.1 | -23.2 (-18.5) | -10.3 |
| all bands | -50 8%, -40 4%, rest 1% / 25% | 10.0 | -37.4 (-30.7) | -16.6 |

With marks, nothing gets above ~7% CAGR at a drawdown under 25-30%. Treat the LEAPS sleeve as small: cap 15%, -50 6% /
-40 4% / rest 2%.

Strike in the portfolio (model, TP +100%, daily-marked DD; same-day signals now in ticker order, which alone moved
all bands 5%/25% from 12.3 to 10.9 CAGR, so read +-1.5 CAGR as noise):

| bands | strike | 3% / cap 15%: CAGR / DD | 5% / cap 25%: CAGR / DD |
|---|---|---|---|
| -50, -40 | 1.1x | 3.9 / -22.1 | 6.3 / -33.4 |
| -50, -40 | 1.2x | 5.1 / -19.1 | 8.4 / -30.3 |
| -50, -40 | 1.3x | 5.9 / -17.0 | 10.1 / -28.1 |
| all bands | 1.1x | 6.1 / -27.5 | 10.9 / -38.3 |
| all bands | 1.2x | 4.3 / -35.5 | 6.5 / -53.6 |
| all bands | 1.3x | 3.3 / -34.4 | 5.4 / -51.7 |

On the deep bands (-50/-40) further OTM wins: 1.3x gives the best CAGR and the smallest drawdown. On the shallow bands
1.1x is better. Sleeve: -50/-40 only, 1.3x calls, 5% each, cap 25% (10.1 CAGR / -28 DD, model).

Exits x strike in the portfolio (model, 5% per signal, cap 25%, daily-marked DD):

| bands | strike | TP +100% | TP +200% | TP +300% | stock RSI > 70 | hold to expiry |
|---|---|---|---|---|---|---|
| -50, -40 | 1.1x | 6.3 / -33.4 | 9.5 / -43.5 | 12.5 / -41.6 | 9.6 / -35.0 | 16.6 / -48.6 |
| -50, -40 | 1.3x | 10.1 / -28.1 | 9.6 / -44.3 | 12.0 / -42.6 | 12.9 / -32.7 | 18.2 / -60.5 |
| all bands | 1.1x | 10.9 / -38.3 | 11.5 / -48.8 | 13.9 / -45.6 | 11.1 / -52.9 | 18.3 / -53.3 |
| all bands | 1.3x | 5.4 / -51.7 | 10.0 / -57.0 | 13.3 / -59.6 | 20.5 / -56.8 | 17.9 / -68.2 |

Longer holds raise CAGR and drawdown about equally (CAGR / DD stays ~0.3-0.4). Best ratio: -50/-40, 1.3x, sell when the
stock's RSI(14) > 70 (12.9 / -32.7). By-band sizing with 1.3x (-50 6% / -40 3%, cap 25%): 8.9 / -24.1, no better.

Size x cap for the better exits (model, daily-marked DD; CAGR / max DD):

| bands | strike / exit | 3% / cap 15% | 5% / cap 25% | 5% / cap 40% | 8% / cap 40% |
|---|---|---|---|---|---|
| -50, -40 | 1.2x / RSI > 70 | 6.8 / -22.3 | 11.1 / -34.0 | 14.1 / -46.7 | 17.1 / -48.9 |
| -50, -40 | 1.3x / RSI > 70 | 7.9 / -21.6 | 12.9 / -32.7 | 16.2 / -51.9 | 19.7 / -46.7 |
| -50, -40 | 1.3x / +100% or -50% stop | 5.9 / -15.4 | 9.5 / -24.0 | 11.1 / -34.6 | 14.2 / -34.9 |
| all bands | 1.2x / RSI > 70 | 8.3 / -37.6 | 14.3 / -55.2 | 22.5 / -68.1 | 23.3 / -73.9 |
| all bands | 1.3x / RSI > 70 | 12.0 / -39.2 | 20.5 / -56.8 | 30.7 / -69.7 | 33.0 / -75.4 |
| all bands | 1.3x / +100% or -50% stop | 6.6 / -35.4 | 9.7 / -54.1 | 13.2 / -63.1 | 12.1 / -74.7 |

By band, 1.3x, RSI > 70: -50 8% / -40 4% / rest 1%, cap 25% = 21.5 / -40.8 (cap 40%: 28.6 / -54.1); -50 6% / -40 4% /
rest 2%, cap 25% = 20.0 / -50.0. On -50/-40 alone, by-band sizing is worse than flat 5% (10.4-11.9 vs 12.9).
CAGR / DD tops out near 0.4-0.5 everywhere; the stop exit (-50/-40, 1.3x) has the smallest worst year (-4.5 to -12.5).
Candidates: -50/-40 1.3x with the stop, 8% / cap 40% (14.2 / -34.9); all bands 1.3x RSI > 70 by band (21.5 / -40.8).
The model has no spread, and the real quotes only roughly matched it on RSI > 70 and were worse on the stop, so check
the real 2020+ rows before trusting these.

Combined exits and a time stop (model, daily-marked DD; CAGR / max DD; "6 months" = sell after 126 sessions at the latest):

| bands | strike / exit | 3% / cap 15% | 5% / cap 25% | 8% / cap 40% |
|---|---|---|---|---|
| -50, -40 | 1.3x / RSI > 70 | 7.9 / -21.6 | 12.9 / -32.7 | 19.7 / -46.7 |
| -50, -40 | 1.3x / RSI > 70 or 6 months | **8.9 / -18.7** | **14.4 / -29.3** | **22.1 / -42.7** |
| -50, -40 | 1.3x / RSI > 70 or -50% stop | 8.5 / -31.6 | 13.3 / -47.6 | 19.7 / -65.7 |
| -50, -40 | 1.3x / +100% or 6 months | 6.3 / -17.1 | 10.4 / -27.5 | 16.5 / -41.8 |
| all bands | 1.3x / RSI > 70 | 12.0 / -39.2 | 20.5 / -56.8 | 33.0 / -75.4 |
| all bands | 1.3x / RSI > 70 or 6 months | 14.1 / -39.8 | 22.9 / -55.4 | 35.6 / -71.9 |
| all bands | 1.3x / RSI > 70 or -50% stop | 14.5 / -52.5 | 21.3 / -71.6 | 27.6 / -88.7 |
| all bands | 1.3x deep, 1.1x shallow / RSI > 70 or 6 months | 9.1 / -37.0 | 15.0 / -52.7 | 23.4 / -69.9 |

The 6-month time stop is the first change that improves both CAGR and drawdown: it sells calls that have not bounced
while they still hold time value. A -50% stop on top of RSI > 70 deepens drawdowns (it sells at the lows). 1.1x on the
shallow bands is worse than 1.3x everywhere. By-band sizing again adds nothing. Best: -50/-40, 1.3x calls, sell when the
stock's RSI(14) > 70 or after 6 months, 5% per signal, cap 25% (14.4 / -29.3, model, no spread).

Time-stop length (model, 1.3x, sell when the stock's RSI(14) > 70 or after N sessions; CAGR / max DD / worst year):

| bands | N | 3% / cap 15% | 5% / cap 25% | 8% / cap 40% |
|---|---|---|---|---|
| -50, -40 | 42 | 10.0 / -21.3 / -3.0 | 16.5 / -32.7 / -5.1 | 26.0 / -46.8 / -8.2 |
| -50, -40 | 63 | 12.4 / -18.2 / -4.7 | **20.6 / -28.0 / -7.7** | 32.8 / -40.2 / -12.2 |
| -50, -40 | 84 | 10.4 / -22.6 / -5.2 | 17.0 / -33.6 / -8.7 | 26.8 / -46.6 / -13.7 |
| -50, -40 | 189 | 8.0 / -20.5 / -10.0 | 13.1 / -31.9 / -17.0 | 20.2 / -46.3 / -27.7 |
| all bands | 42 | 23.2 / -20.8 / -3.5 | **38.6 / -32.4 / -6.8** | 61.6 / -47.0 / -13.0 |
| all bands | 63 | 23.3 / -26.5 / -0.7 | 37.8 / -41.4 / -3.2 | 57.9 / -59.2 / -9.5 |
| all bands | 84 | 17.5 / -28.2 / -15.3 | 28.1 / -40.9 / -25.3 | |

With a round-trip cost charged per trade (5% / cap 25%): all bands, 42d: 31.9 / -34.9 at 5% of premium, 25.5 / -37.6 at
10%; 63d: 32.5 / -43.4 and 27.3 / -45.3. -50/-40, RSI > 70 with no time stop: 11.6 / -34.5 and 10.4 / -36.2.

Caveat: model IV is the 63-day realized vol, which still holds the crash days for ~63 sessions after entry, so a
42-63 day exit may be marked too rich. Real 2020+ quotes, 1.1x calls (same trades; time stop sold at the bid, RSI exit at the mid),
mean per trade / win %:

| band | n | real 42d | model 42d | real 63d | model 63d |
|---|---|---|---|---|---|
| -50 | 17 | 44 / 71% | 50 / 76% | 80 / 71% | 66 / 65% |
| -40 | 56 | 19 / 62% | 32 / 68% | 34 / 62% | 46 / 70% |
| -30 | 106 | 25 / 56% | 41 / 67% | 31 / 59% | 40 / 62% |

The model overstates the short exits by ~10-15 points on -40/-30, but real returns stay strongly positive. Real RSI > 70 or
63d holds for ~3 months and makes about what sell-at-+100% makes over ~1 year (real 78 / 41 / 25 on -50/-40/-30), so the
money turns over ~3-4x faster. New best: 1.3x calls, sell when the stock's RSI(14) > 70 or after 63 sessions.

RSI level x time stop, real vs model per trade (2020+, 1.1x, mean return per trade %; real = ThetaData mid, time stop
sold at the bid; m63 / m21 = BS with IV = 63-day / 21-day realized vol):

| exit | -50 real / m63 / m21 | -40 | -30 | -25 |
|---|---|---|---|---|
| RSI > 60 or 21d | 10 / 23 / 3 | 9 / 21 / 21 | 7 / 23 / 9 | 16 / 39 / 23 |
| RSI > 60 or 42d | 26 / 36 / 5 | 17 / 29 / 17 | 21 / 37 / 9 | 23 / 44 / 17 |
| RSI > 60 or 63d | 37 / 46 / 15 | 30 / 41 / 26 | 23 / 43 / 16 | 27 / 48 / 21 |
| RSI > 70 or 42d | 44 / 50 / 9 | 19 / 32 / 22 | 25 / 41 / 9 | 28 / 51 / 19 |
| RSI > 70 or 63d | 80 / 66 / 22 | 34 / 46 / 34 | 31 / 40 / 17 | 33 / 52 / 23 |

Real: RSI > 70 beats 60; 63 sessions beats 42 and 21 on every band. Neither vol model fits: m63 is ~10-20 points too
rich, m21 too poor, so the model portfolio CAGRs for 21-63 day exits above (20-40%+) are not reliable (with m21 IV they
even go to 60-100%: the IV path, not the stock, drives them).

Portfolio on real quotes (2020-03 to now, 1.1x, daily marks at the mid; CAGR / max DD):

| bands | exit | 5% / cap 25% | 8% / cap 40% |
|---|---|---|---|
| -50, -40 (73 trades) | TP +100% | **17.0 / -14.7** | 27.2 / -23.8 |
| -50, -40 | RSI > 70 or 63d | 14.8 / -15.1 | 23.8 / -23.7 |
| -50, -40 | RSI > 70 or 42d | 8.0 / -21.0 | 12.8 / -32.3 |
| -50, -40 | RSI > 70, no time stop | 9.3 / -19.9 | 13.8 / -32.2 |
| -50..-25 (279 trades) | TP +100% | -3.1 / -52.4 | -8.9 / -73.4 |
| -50..-25 | RSI > 70 or 42d | 13.3 / -30.3 | 19.6 / -44.8 |
| -50..-25 | RSI > 70 or 63d | 9.2 / -37.5 | 12.5 / -55.8 |

On real quotes the deep bands (-50/-40) work with plain TP +100% (17 / -15) and the time stop doesn't add; on the shallow
bands TP +100% loses money and only the RSI > 70 or 42d exit makes them pay. Only 2020+ (mostly a bull market);
script: engine/experiments/leaps_bounce_pf_real.py (cache hits only).

Size cut after losses, same real-quote portfolio (CAGR / max DD; "2 of 3 lost" = half size while 2 of the last 3 closed
trades lost; "10% DD" = half size while equity, open calls at cost, is 10%+ below its peak):

| bands | exit | w / cap | flat | half after 2 of 3 lost | half in 10% DD |
|---|---|---|---|---|---|
| -50, -40 | TP +100% | 5% / 25% | 17.0 / -14.7 | 17.0 / -14.7 | 17.0 / -14.7 |
| -50, -40 | RSI > 70 or 63d | 5% / 25% | 14.8 / -15.1 | 14.0 / -15.1 | 14.8 / -15.1 |
| -50..-25 | RSI > 70 or 42d | 5% / 25% | 13.3 / -30.3 | 15.8 / -22.1 | **16.3 / -22.3** |
| -50..-25 | RSI > 70 or 42d | 8% / 40% | 19.6 / -44.8 | 24.4 / -33.6 | 23.2 / -31.3 |
| -50..-25 | TP +100% | 5% / 25% | -3.1 / -52.4 | -2.2 / -51.5 | 2.8 / -39.6 |

No effect on the -50/-40 sleeve (it rarely hits a losing streak). On the all-band book, halving size in a 10% drawdown
adds ~3 points CAGR and cuts the DD by a quarter with the 42d exit; it doesn't rescue TP +100% there. Best real
results: -50/-40 TP +100% (17 / -15) or all bands RSI > 70 or 42d with the 10% DD size cut (16 / -22).

Roll-up on real quotes (at +100% sell, keep the profit, put the original cost in a fresh 1.2x 365d call held to expiry;
open calls at the last mid), mean (median) return per trade %:

| band | n | TP +100% | roll-up at +100% | hold to expiry |
|---|---|---|---|---|
| -50 | 17 | 78 (100) | 563 (294) | 444 (108) |
| -40 | 56 | 41 (100) | 149 (6) | 121 (12) |
| -30 | 108 | 25 (100) | 87 (0) | 53 (-27) |
| -25 | 98 | 32 (100) | 157 (0) | 88 (2) |

Per trade the roll-up beats TP +100% and hold on every band, but it ties the money up ~2 years and the median shows it
rides a few huge winners of the 2020-24 bull; not sized as a portfolio (needs the second leg's daily marks).

Per-band mixed exit and by-band sizing, real quotes (mix = TP +100% on -50/-40, RSI > 70 or 42d on -30/-25; deep 2x =
double size on -50/-40; CAGR / max DD):

| book | w / cap | flat | half after 2 of 3 lost | half in 10% DD | deep 2x | deep 2x, half in 10% DD |
|---|---|---|---|---|---|---|
| -50/-40 TP +100% | 5% / 25% | **17.0 / -14.7** | 17.0 / -14.7 | 17.0 / -14.7 | 19.0 / -25.2 | 19.0 / -25.2 |
| -50/-40 TP +100% | 8% / 40% | **27.2 / -23.8** | 27.3 / -23.8 | 27.2 / -23.8 | 32.1 / -36.4 | 32.1 / -36.4 |
| all bands, mix | 5% / 25% | 16.8 / -22.4 | 17.4 / -22.1 | 16.1 / -22.3 | 17.7 / -24.4 | 17.8 / -24.4 |
| all bands, mix | 8% / 40% | 27.5 / -33.9 | 28.5 / -33.6 | 23.6 / -32.2 | 29.7 / -36.9 | 28.9 / -33.2 |
| all bands, RSI > 70 or 42d | 5% / 25% | 13.3 / -30.3 | 15.8 / -22.1 | 16.3 / -22.3 | 9.5 / -32.2 | 12.6 / -24.4 |

The mix makes the shallow bands pay (all-band 16.8 vs 13.3 / -3.1) but adds no CAGR over the -50/-40 sleeve alone,
only ~8 points more DD; doubling the deep bands buys 2-5 points CAGR for 10-13 points DD. Best real risk/return stays
the plain -50/-40 TP +100% sleeve (17 / -15 at 5%, 27 / -24 at 8%).

Regime gates and a -50% stop on the real-quote book (gate read on the signal row; 5% / cap 25%, CAGR / max DD, trades;
`GATE=1 ... leaps_bounce_pf_real.py`):

| gate | -50/-40 TP +100% | -50/-40 TP +100% / -50% stop | all bands, mix |
|---|---|---|---|
| none | **17.0 / -14.7** (73) | 6.2 / -24.5 | 16.8 / -22.4 (279) |
| QQQ below 200d / not | 9.1 / -14.7 / 8.8 / -13.0 | 1.8 / -24.5 / 5.0 / -9.6 | 3.7 / -22.6 / 13.8 / -17.2 |
| VIX 15% off its 10d peak / not | 4.9 / -17.2 / 13.1 / -22.5 | 2.6 / -12.1 / 4.1 / -23.1 | 9.2 / -17.7 / 15.7 / -23.6 |
| QQQ RSI x SMA14 in 5d / not | 4.5 / -21.7 / 12.8 / -16.8 | 1.6 / -11.8 / 4.2 / -22.6 | 6.9 / -20.7 / **18.9 / -22.2** |
| SPY weekly RSI < 40 / not | 6.5 / -14.2 / 10.7 / -16.2 | 1.0 / -12.1 / 5.7 / -22.1 | 2.7 / -22.7 / 14.8 / -22.0 |
| QQQ <= -20% / not | 7.8 / -23.8 / 10.4 / -13.4 | -0.3 / -19.3 / 4.7 / -13.6 | 11.4 / -21.1 / 13.9 / -22.8 |
| stress (VIX > 30 or breadth <= 25%) / not | 6.9 / -14.5 / 10.5 / -17.6 | 2.0 / -15.6 / 5.0 / -18.8 | 2.9 / -29.9 / 16.0 / -20.1 |

As in the model: no gate beats taking every signal (each halves the trades and the CAGR with it; the one +2 points,
"not QQQ RSI x SMA14" on the mix, is within the ±1.5 ordering noise plus selection). The -50% stop costs 11 points
CAGR and adds DD: the calls that halve mostly come back. Keep: every signal, no stop.

Other take-profit levels, TP or time stop, trailing stops, real quotes (CAGR / max DD, flat size):

| exit | -50/-40 5% / 25% | -50/-40 8% / 40% | all bands 5% / 25% |
|---|---|---|---|
| TP +50% | 9.7 / -15.9 | 15.8 / -25.4 | 8.9 / -25.0 |
| TP +100% | 17.0 / -14.7 | 27.2 / -23.8 | -3.1 / -52.4 |
| TP +150% | 13.5 / -26.4 | 20.9 / -39.2 | -3.2 / -51.5 |
| TP +200% | 15.9 / -27.1 | 23.9 / -42.4 | -4.9 / -51.5 |
| TP +300% | **24.1 / -19.1** | **39.4 / -29.5** | -3.8 / -51.5 |
| TP +100% or 126 sessions (bid) | 11.3 / -16.8 | 18.1 / -26.4 | -0.9 / -47.3 |
| TP +100% or 189 sessions | 15.5 / -14.7 | 24.7 / -23.8 | -1.6 / -44.2 |
| trail 30% off peak, armed at +100% | 13.5 / -25.0 | 20.5 / -36.5 | -6.1 / -54.6 |
| trail 25% off peak, armed at +50% | 8.5 / -22.1 | 13.5 / -34.5 | -0.4 / -42.3 |

TP +300% on -50/-40 tops the table but the curve (+100 17, +150 13.5, +200 16, +300 24) isn't monotone: 73 trades,
a few 2020-21 calls that ran to +300% carry it, and open calls are marked at the mid. Treat as noise until more data;
TP +100% stays the robust pick. Trailing stops and time stops lose to plain TP on every book. On the shallow bands only
TP +50% or RSI > 70 or 42d makes money.

Is TP +300% on -50/-40 real? Mean return per trade % by entry year (real quotes; 2026 mostly still open):

| year | n | TP +50% | TP +100% | TP +200% | TP +300% |
|---|---|---|---|---|---|
| 2020 | 12 | 50 | 100 | 200 | 289 |
| 2022 | 30 | 34 | 40 | 71 | 78 |
| 2023 | 1 | 50 | -100 | -100 | -100 |
| 2024 | 5 | 50 | 100 | 123 | 183 |
| 2025 | 12 | 18 | 56 | 81 | 82 |
| 2026 | 13 | 8 | 13 | 5 | -9 |

Leaving out the best trades (per exit, deep and shallow bands apart), portfolio CAGR / DD:

| book | 5% / 25%: all | minus best 3 | minus best 6 |
|---|---|---|---|
| -50/-40 TP +100% | 17.0 / -14.7 | 16.2 / -14.7 | 14.8 / -14.7 |
| -50/-40 TP +300% | **24.1 / -19.1** | 22.4 / -19.1 | 22.0 / -19.1 |
| all bands, mix TP300 (TP +300% deep, RSI > 70 or 42d shallow) | 21.0 / -25.1 | 13.2 / -28.7 | 13.2 / -28.7 |
| all bands, mix (TP +100% deep) | 16.8 / -22.4 | 13.2 / -22.4 | 13.2 / -22.4 |
| all bands, mix TP50 (TP +100% deep, TP +50% shallow) | 2.1 / -38.4 | | |

TP +300% beats TP +100% in 4 of 6 entry years and survives dropping its 6 best trades (22 vs 15), so it isn't a
couple of outliers: deep-drop calls that do recover tend to run far. Cost: ~4 points more DD, the calls are held longer, and 2025-26 calls are partly still open. New real-quote best: -50/-40 only, 1.1x, TP +300%
(24 / -19 at 5%, 39 / -30 at 8%). TP +50% on the shallow bands inside the mix fails; the 2-of-3-losses cut does
nothing for TP +300% (22.4 / -19.9).

TP +300% follow-ups, real quotes (CAGR / max DD; on a -50/-40-only book "deep 2x" = 10% per trade, same cap):

| book | exit | 5% / 25% | 10% / 25% | 8% / 40% |
|---|---|---|---|---|
| -50/-40 | TP +100% | 17.0 / -14.7 | 19.0 / -25.2 | 27.2 / -23.8 |
| -50/-40 | TP +300% | 24.1 / -19.1 | 20.8 / -31.4 | 39.4 / -29.5 |
| -50/-40 | TP +400% | 17.2 / -34.7 | 21.2 / -32.3 | 24.0 / -53.9 |
| -50/-40 | TP +500% | 15.6 / -35.3 | 17.9 / -37.0 | 22.0 / -54.2 |
| -50/-40 | TP +300% or 189 sessions (bid) | 22.6 / -18.9 | 28.0 / -21.8 | 37.6 / -29.5 |
| -50/-40 | TP +300% or 252 sessions | **25.5 / -18.9** | **31.5 / -22.4** | 40.9 / -29.5 |
| -50 only (17) | TP +300% | 17.1 / -21.4 | 29.2 / -27.7 | 26.4 / -29.2 |
| -40 only (56) | TP +300% | 15.4 / -26.5 | 19.2 / -29.0 | 22.5 / -41.1 |
| -40 only | TP +300% or 252 sessions | 16.5 / -22.7 | 24.5 / -29.0 | 24.3 / -35.4 |

+300% is the peak: +400/500% give back most of the gain and double the DD. Selling at the bid after 252 sessions
(before the last-months decay) adds ~1 point and trims DD slightly; 189 sessions is about equal. Both bands carry it
(-50 and -40 alone each ~15-17%; together 24% since they rarely overlap in time). All bands with TP +300%: negative.
Best real so far: -50/-40, 1.1x, TP +300% or sell after 252 sessions, 5% per trade (25.5 / -18.9).

#### LEAPS bounce, real quotes: TP +300% time-stop lengths, roll-up portfolio, mixed book (2020+, 1.1x)
Roll-up portfolio: at +100% the first call is sold and its cost goes into a 1.2x 1-year call; that second call is marked linearly from 2x cost to its final real value (no daily real marks), so its drawdown is understated.

CAGR / max DD %, flat sizing unless noted:

| Bands | Exit | 5% / 25% | 5% / 25% deep 2x, half in 10% DD | 8% / 40% | 5% / 25% without best 3 |
|---|---|---|---|---|---|
| -50/-40 | TP +100% | 17.0 / -14.7 | 19.0 / -25.2 | 27.2 / -23.8 | 16.2 / -14.7 |
| -50/-40 | TP +300% or 189 sessions | 22.6 / -18.9 | 28.0 / -21.8 | 37.6 / -29.5 | |
| -50/-40 | TP +300% or 210 sessions | **27.8 / -18.9** | 34.4 / -21.5 | 43.1 / -29.5 | 26.1 / -18.9 |
| -50/-40 | TP +300% or 231 sessions | 27.2 / -18.9 | 31.4 / -21.6 | 42.1 / -29.5 | |
| -50/-40 | TP +300% or 252 sessions | 25.5 / -18.9 | 31.5 / -22.4 | 40.9 / -29.5 | 23.8 / -18.9 |
| -50/-40 | TP +300% or 273 sessions | 25.8 / -18.9 | 21.3 / -30.5 | 41.3 / -29.5 | |
| -50/-40 | roll-up at +100% | 31.9 / -18.6 | 14.9 / -20.1 | 45.7 / -27.5 | |
| all | roll-up at +100% | 9.4 / -43.8 | 10.4 / -39.6 | 13.3 / -63.3 | |
| all | mix: TP +300% or 252 sessions deep, RSI > 70 or 42d shallow | 22.7 / -22.4 | 20.4 / -24.4 | 35.9 / -33.9 | |

- The 10% DD size cut alone changes nothing on -50/-40 (no 10% realized-at-cost drawdown at an entry date).
- 210-231 sessions is the best time stop. 273 sessions and deep 2x lose a lot (sizes compound into the 2022 losers); the edge of the time stop is noisy.
- Roll-up looks best (31.9) but the linear mark hides the second call's path, and with deep 2x it drops to 14.9: path dependent, not robust.
- The mixed book adds nothing over -50/-40 alone.

Best real so far: -50/-40, 1.1x, TP +300% or sell at the bid after 210 sessions, 5% per trade (27.8 / -18.9; 26.1 without the best 3 trades).

#### LEAPS bounce, real quotes: TP +300% / 210d robustness, real roll-up, TP +250/350%, sizing, other bands (2020+, 1.1x)
Mean return per trade % by entry year, -50/-40 (n = trades):

| Year | n | TP +100% | TP +300% | TP +300% or 210 sessions |
|---|---|---|---|---|
| 2020 | 12 | 100 | 289 | 292 |
| 2022 | 30 | 40 | 78 | 75 |
| 2023 | 1 | -100 | -100 | 11 |
| 2024 | 5 | 100 | 183 | 150 |
| 2025 | 12 | 56 | 82 | 104 |
| 2026 | 13 | 13 | -9 | -11 |

CAGR / max DD %, flat sizing, -50/-40 unless noted:

| Exit | 5% / 25% | 6% / 30% | 8% / 40% | 10% / 40% | 5% / 25% without best 3 / best 6 |
|---|---|---|---|---|---|
| TP +100% | 17.0 / -14.7 | | 27.2 / -23.8 | | 16.2 / 14.8 |
| TP +300% or 210 sessions | **27.8 / -18.9** | 33.0 / -22.5 | 43.1 / -29.5 | 45.2 / -32.5 | 26.1 / 25.6 |
| TP +300% or 231 sessions | 27.2 / -18.9 | 32.2 / -22.5 | 42.1 / -29.5 | 44.4 / -32.5 | |
| TP +250% or 210 sessions | 20.0 / -19.7 | 23.3 / -24.4 | 29.4 / -33.8 | 31.6 / -32.5 | |
| TP +350% or 231 sessions | 22.3 / -18.9 | 26.0 / -22.5 | 32.9 / -31.9 | 34.0 / -32.5 | |
| roll-up at +100%, real marks of the 1.2x call | 30.6 / -29.5 | 35.4 / -32.8 | 44.3 / -39.1 | 40.6 / -43.1 | 13.9 / 13.9 |
| -30 only, TP +300% or 210 sessions | -11.5 / -65.8 | | -19.3 / -84.4 | | |
| -25 only, TP +300% or 210 sessions | 9.4 / -33.9 | | | | |
| -50/-40/-30, TP +300% or 210 sessions | negative or ~2, DD -50 | | | | |

- TP +300% or 210 sessions holds up: it beats TP +100% in 2020/2022/2024/2025, loses in 2026 (calls still open) and keeps 25.6 without its best 6 trades.
- Real roll-up: 30.6 but DD -29.5, and only 13.9 without its best 3 trades (a few huge second calls). Not robust.
- +300% is the sweet spot; +250% and +350% are both worse. -30 and -25 lose with this exit too: stay on -50/-40.
- 6% / 30% sizing: 33.0 / -22.5. DD rises about in step with CAGR.

#### LEAPS bounce: -20 and index bands, real vs model; stress gate on the TP +300% book (2020+, 1.1x)
Mean return per trade % (median) win %, real ThetaData quotes vs the BS model (m63) on the 2020+ trades:

| band | n real / model | TP +100% real / model | TP +300% real / model | RSI > 70 real / model | hold to expiry real / model |
|---|---|---|---|---|---|
| stocks -25 | 100 / 103 | 31 / 40 | 77 / 82 | 50 / 58 | 86 / 110 |
| stocks -20 | 221 / 226 | 28 (100) 63% / 35 (100) 67% | 60 (4) 51% / 74 (11) 53% | 32 / 49 | 91 / 97 |
| QQQ-type index -20 | 5 / 5 | 85 / 67 | 170 / 89 | 43 / – | 188 / 89 |
| index -15 | 5 / 5 | 3 / 6 | 83 / 75 | 35 / 70 | 97 / 61 |
| index -10 | 6 / 6 | -18 / -9 | 49 / 26 | 15 / 32 | -6 / 3 |
| index -30 | 1 / 1 | 100 / 100 | 114 / 109 | 17 / 47 | 114 / 109 |

The model again overstates stock bands by ~5-15 points per trade; index bands are too few trades (1-6) to judge.

Stress gate (VIX > 30 or breadth <= 25% at the signal), real portfolio, 5% / 25%, CAGR / max DD %:

| book | all signals | stress only | no stress |
|---|---|---|---|
| -50/-40, TP +300% or 210 sessions | **27.8 / -18.9** | 12.5 / -24.9 | 16.7 / -20.1 |
| -30/-25/-20, TP +300% or 210 sessions | 0.0 / -46.2 | 6.7 / -33.2 | 0.0 / -51.4 |
| -30/-25/-20, RSI > 70 or 42d | 13.2 / -19.3 | 9.6 / -25.7 | 8.3 / -22.6 |
| all stock bands, TP +300% or 210 sessions | 4.5 / -41.7 | 6.5 / -34.2 | 0.6 / -43.6 |

Splitting by stress cuts the deep book in half (the two halves overlap less in time, so neither fills the 25% cap). The
shallow bands keep RSI > 70 or 42d as their exit; TP +300% does not work there.

#### LEAPS bounce, real quotes: 1.3x vs 1.1x calls (2020+, -50/-40, same 73 signals)
Per trade, 1.3x (mean (median) win %): -50: TP +100% 76 (100) 88%, TP +300% 213 (300) 88%, RSI > 70 106 (89) 82%;
-40: TP +100% 35 (100) 71%, TP +300% 75 (14) 54%, RSI > 70 34 (20) 61%.

Portfolio CAGR / max DD %, flat sizing:

| Exit | 1.1x 5% / 25% | 1.3x 5% / 25% | 1.1x 8% / 40% | 1.3x 8% / 40% |
|---|---|---|---|---|
| RSI > 70 or 63d | 14.8 / -15.1 | 16.7 / -17.2 | 23.8 / -23.7 | 26.5 / -26.7 |
| TP +100% | 17.0 / -14.7 | 17.0 / -16.2 | 27.2 / -23.8 | 27.4 / -25.6 |
| TP +300% | 24.1 / -19.1 | 19.3 / -31.2 | 39.4 / -29.5 | 28.6 / -45.0 |
| TP +300% or 210 sessions | **27.8 / -18.9** | 22.4 / -25.6 | 43.1 / -29.5 | 32.8 / -38.5 |
| roll-up at +100% (real) | 30.6 / -29.5 | 29.7 / -29.5 | 44.3 / -39.1 | 42.9 / -38.1 |

The BS model's "1.3x best" does not hold on real quotes for the TP +300% exit: 1.3x has deeper drawdowns (more calls end
worthless). 1.3x only helps the short RSI > 70 or 63d exit by ~2 CAGR. Keep 1.1x with TP +300% or 210 sessions.

#### LEAPS bounce, real quotes: walk-forward of the TP level, deep / shallow capital sleeves (2020+, 1.1x)
Mean return per trade %, -50/-40, entries 2020-2022 (42 trades) vs 2023+ (31 trades, some still open):

| Exit | 2020-22 | 2023+ |
|---|---|---|
| TP +100% | 57 | 40 |
| TP +200% | 108 | 50 |
| TP +300% | 139 | 54 |
| TP +300% or 210 sessions | 137 | 60 |
| TP +350% or 210 sessions | 155 | 56 |
| TP +400% | 175 | 49 |
| TP +500% | 186 | 65 |

Picked on 2020-22 per trade, the highest level (+500%) would win; on 2023+ every level from +200% to +500% makes 50-65
vs 40 for TP +100%. So "TP well above +100%" holds out of sample, but the exact +300% / 210 sessions is not
separable from its neighbours on 31 trades (the portfolio prefers +300% because +400/500% have deeper drawdowns).

Capital sleeves: half the capital runs -50/-40, half runs -30/-25/-20, each sized w of its own sleeve, no rebalancing.
CAGR / max DD %:

| Sleeves | w 5% | w 8% |
|---|---|---|
| deep TP +300% or 210 sessions + shallow RSI > 70 or 42d | 21.7 / -15.0 | 34.3 / -24.0 |
| deep TP +300% or 210 sessions + shallow RSI > 70 or 63d | 21.5 / -23.8 | 33.6 / -35.7 |
| deep TP +100% + shallow RSI > 70 or 42d | 15.1 / -14.5 | 24.0 / -22.8 |
| (deep alone, TP +300% or 210 sessions: 5% / 25%, 6% / 30%) | 27.8 / -18.9 | 33.0 / -22.5 |

At equal risk (DD ~ -23), sleeves at 8% and the deep book alone at 6% / 30% end up about the same (34.3 vs 33.0
CAGR); the sleeve version trades ~6x as often, so its result rests on more trades.

#### Bounce triggers: RSI went to 30 then crossed its SMA14 (stock alone, + QQQ and SPY, 3rd cross in 15d), Pine DD
backend/bounce_gates.py, 68 large caps, 1999-2026, stock prices (no options). New triggers:
- "RSI 30 then x SMA14": RSI(14) <= 30 within the last 20 sessions, today RSI crosses above its SMA14.
- "... QQQ+SPY x SMA14 in 5d": also QQQ and SPY RSI(14) crossed above their own SMA14 in the last 5 sessions.
- "... QQQ+SPY too (30 + x)": also QQQ and SPY RSI(14) were <= 30 in the last 20 sessions (market washout too).
- "RSI 30 then 3rd x SMA14 in 15d": the cross is the 3rd one in 15 sessions (base building).

n, median best high % in 42 sessions, % hitting +10/20/30/40% before -20%, then the band's key hit % in 1999-2012 / 2013-2026
(key: -20/-25 = +10%, -30/-40 = +20%, -50 = +30%):

| band | trigger | n | best | +10 | +20 | +30 | +40 | 99-12 | 13-26 |
|---|---|---|---|---|---|---|---|---|---|
| -50 | RSI first < 25 (current) | 140 | 32.5 | 78 | 62 | 50 | 31 | 50 | 48 |
| -50 | RSI 30 then x SMA14 | 385 | 25.7 | 72 | 55 | 35 | 22 | 35 | 36 |
| -50 | + QQQ+SPY x SMA14 in 5d | 189 | 25.7 | 73 | 58 | 35 | 25 | 36 | 32 |
| -50 | + QQQ+SPY too (30 + x) | 70 | 20.0 | 69 | 44 | 24 | 14 | 18 | 40 |
| -50 | 3rd x SMA14 in 15d | 79 | 27.1 | 81 | 57 | 42 | 25 | 38 | 56 |
| -50 | Pine DD BUY | 386 | 20.4 | 70 | 47 | 33 | 20 | 32 | 37 |
| -40 | RSI first < 30 (current) | 326 | 18.7 | 72 | 42 | 22 | 10 | 43 | 42 |
| -40 | RSI 30 then x SMA14 | 404 | 17.0 | 64 | 39 | 18 | 8 | 40 | 38 |
| -40 | + QQQ+SPY x SMA14 in 5d | 190 | 16.4 | 64 | 37 | 20 | 8 | 36 | 39 |
| -40 | + QQQ+SPY too (30 + x) | 68 | 14.6 | 60 | 37 | 18 | 7 | 25 | 54 |
| -40 | 3rd x SMA14 in 15d | 90 | 14.0 | 59 | 34 | 13 | 6 | 35 | 32 |
| -40 | DD score > 0 | 917 | 15.2 | 64 | 35 | 20 | 10 | 35 | 35 |
| -30 | RSI first < 30 | 678 | 13.3 | 61 | 27 | 12 | 5 | 27 | 26 |
| -30 | RSI 30 then x SMA14 | 742 | 12.8 | 58 | 27 | 11 | 4 | 26 | 28 |
| -30 | + QQQ+SPY too (30 + x) | 143 | **15.3** | 69 | 34 | 15 | 3 | 21 | 45 |
| -30 | 3rd x SMA14 in 15d | 164 | 14.2 | 63 | 26 | 10 | 4 | 20 | 40 |
| -30 | DD score > 0 / Pine DD BUY | 1873 / 916 | 13.0 | 60 / 58 | 29 | 11 / 10 | 3 / 4 | 29 | 30 / 29 |
| -25 | RSI first < 30 | 463 | 12.1 | 57 | 25 | 9 | 2 | 54 | 60 |
| -25 | + QQQ+SPY too (30 + x) | 130 | **13.9** | 59 | 32 | 8 | 2 | 39 | 74 |
| -20 | RSI first < 25 | 259 | 10.9 | 53 | 15 | 4 | 2 | 58 | 49 |
| -20 | + QQQ+SPY too (30 + x) | 132 | **12.5** | 60 | 29 | 10 | 3 | 43 | 69 |

- -50/-40: the current "RSI first < 25/30" stays best. Waiting for the cross back up gives up ~2-7 points of best high.
  The 3rd cross in 15d on -50 is the only close one (+10% hit 81 vs 78, better in 2013-26: 56 vs 48), on fewer trades.
- QQQ and SPY confirming (all three went to RSI 30 and crossed back up) lifts the shallow bands -20/-25/-30: +20% hits
  29-34% vs 15-27%, best high +1.5-2 points. All of it comes from 2013-2026 (69-74 vs 39-43 key hits): it is the
  2020 and 2022 washouts, few distinct episodes.
- Pine DD (DD score > 0, Pine DD BUY) never beats the RSI triggers in any band.

#### LEAPS bounce, real quotes: entry on RSI crossing back above 30 vs first below 25/30 (2020+, -50/-40, 1.1x)
Real ThetaData quotes, same exits and portfolio rules. CAGR / max DD %, flat sizing:

| Exit | first < 25/30 (73 trades) 5% / 25% | RSI > 30 cross (81 trades) 5% / 25% | first < 25/30, 8% / 40% | RSI > 30 cross, 8% / 40% |
|---|---|---|---|---|
| TP +100% | 17.0 / -14.7 | 10.2 / -24.7 | 27.2 / -23.8 | 15.7 / -38.7 |
| TP +300% | 24.1 / -19.1 | 23.8 / -24.7 | 39.4 / -29.5 | 37.6 / -38.7 |
| TP +300% or 210 sessions | **27.8 / -18.9** | 21.5 / -25.9 | 43.1 / -29.5 | 35.3 / -38.7 |
| RSI > 70 or 63d | 14.8 / -15.1 | 15.8 / -16.3 | 23.8 / -23.7 | 24.3 / -25.4 |

Waiting for RSI to cross back above 30 does not help: same or lower CAGR with ~6-9 points deeper drawdown. Keep buying on the first close below 25 / 30.

### Stock instead of LEAPS, same -50/-40 signals (`STOCK=1 leaps_bounce_pf_real.py`)
Buy the stock at the entry close, 73 trades, 33% per trade, no leverage (cap 100%), flat sizing. CAGR / max DD %:
- TP+30%/126d 22.7 / -24.7; TP+30%/252d 22.3 / -25.7; TP+40%/126d 20.9 / -27.8; TP+20%/126d 19.9 / -20.5.
- RSI>70/63d 18.4 / -24.8; TP+10% any time stop under 10.
- A -20% close stop lowers every variant (TP+30%/126d: 15.0).
- 20% per trade: TP+30%/252d 19.2 / -25.4.
- Shallow -30/-25/-20 bands: best TP+40%/126d 11.2 / -37.8.
LEAPS (TP+300%/210d, 5%/25%: 27.8 / -18.9) beats the stock with less capital and a smaller drawdown.

### 21-session swing, stock (`H=21 bounce_gates.py`, 1999-2026, target hit on the high before a -20% close)
- -50 band, RSI first < 25 (140): median best high +24.2%; +10/20/30/40% hit 67/51/38/16%.
- -40 band, RSI first < 30 (326): median best high +12.3%; +10/20/30/40% hit 59/26/10/4%.
- -30 / -25 / -20 bands, RSI first < 30: median best +9.3 / +7.8 / +7.0%; +10% hit 46 / 39 / 30%, +20% 15 / 10 / 5%.
- Other triggers, 21 sessions, -50 band: RSI first < 30 +19.6% (68/43/23/13), RSI 30 then x SMA14 +16.3%, DD score > 0 +15.6%, Pine DD BUY +14.2%. -40 band: RSI first < 25 +13.6%, RSI first < 30 +12.3%, RSI > 30 cross back +11.0%, Pine DD BUY +11.0%.

### LEAPS sizing, -50/-40, TP+300%/210d (`S` env)
10%/40% 45.2 / -32.5; 10%/60% 53.5 / -45.2; 15%/75% 76.3 / -52.9; 20%/100% 97.0 / -68.3; 25%/100% 100.8 / -75.2.
- RSI 30 (or 35) then RSI x SMA14 within 3/5/10 sessions, 21 sessions: -50 band in 3d (209) median best +17.4%, +10/20/30/40% 70/44/22/11 vs RSI first < 25 +24.2%, 67/51/38/16. -40 band in 3d 49/23/6/2 vs RSI first < 30 59/26/10/4. -20/-25/-30: +10% 33-40%, same as the base triggers. The 35 level changes nothing.

### Real LEAPS quotes on the other triggers (5%/25%, flat; CAGR / max DD %)
- -30/-25/-20, RSI 30 then x SMA14 with QQQ+SPY too (30 + x), 136 trades: TP+300%/210d 8.0 / -31.3, TP+300% 7.5 / -33.4, RSI>70/42d 3.2 / -18.4, TP+100% 1.1 / -34.1.
- -50/-40, RSI 30 then 3rd x SMA14 in 15d, 29 trades: TP+300% 11.6 / -27.9, TP+300%/210d 9.6 / -28.8, RSI>70/63d 6.1 / -17.4.
Both far below the base entry (27.8 / -18.9).

### 30-day best high: Heikin-Ashi and the size of the day RSI crosses back over 30 (`H=21`, 1999-2026)
Median best high within 21 sessions; +10/20/30/40% before a -20% close.
- RSI 30 then 1st green HA (5d / 10d): -30 +8.2/+8.4% (41/14 on +10/20%); -40 +10.6/+10.9% (54/19); -50 +17.0/+16.8% (66/43/21/12). No better than RSI first < 30.
- RSI > 30 cross by that day's gain, 0-2 / 2-4 / 4-7 / 7%+:
  - -30: +7.2 / +8.4 / +12.1 / +9.0%; +10% 35/43/55/43, +20% 9/13/27/24.
  - -40: +10.2 / +10.3 / +11.1 / +14.4%; +10% 52/52/56/63, +20% 12/24/27/30.
  - -50: 0-2% under 10 signals / +14.3 / +19.1 / +19.4%; +20% 31/48/45.
  A cross on a 4%+ day is the better entry; on -30 a 4-7% day lifts +10% hits from 42% to 55%.

### Calls, best mid within 21 sessions, real quotes 2020+ (`leaps_bounce_best.py`), -50/-40 RSI first < 25/30
- 45 DTE at the money (68): median best +50%, day-21 mark -14%; +25/50/100/200% reached 65/50/24/12%.
- 365 DTE 1.1x (73): median best about +27%, day 21 about +10%; +25/50/100% reached about 60/37/10%.
The 45-day call doubles the upside of the swing but bleeds if you don't sell near the high: the median is -14% by day 21.

### Market regime gates, 30-day best high (`H=21 REG=1 bounce_gates.py`)
New QQQ gates: choppiness CI14 > 60 / < 40, sideways (100d range < 15%), 200d rising / falling, above 50d. +10% / +20% hit, gate on vs off:
- Sideways QQQ hurts: -30 RSI first < 30 29/8 vs 49/16; -40 37/10 vs 61/28. QQQ above its 50d also hurts (-40: 40/15 vs 62/28). Choppiness and the 200d slope change little.
- Stress (VIX > 30 or breadth <= 25%) helps the 30-day swing, in both halves:
  - -30 RSI first < 30: 53/17 vs 39/13 (+20%: 1999-2012 16 vs 16, 2013-26 17 vs 7).
  - -30 RSI > 30 on a 4%+ day: +20% 2013-26 40 vs 0.
  - -40 RSI first < 30: +20% 1999-2012 32 vs 22, 2013-26 36 vs 11.
  - -50 RSI first < 25: +20% 61/47 vs 36/39.
  - + QQQ RSI x SMA14 in 5d on -30: 59/27 (109 signals).
The same stress gate hurt the 210-session LEAPS hold: it helps the first 30 days only.
- 120 DTE 1.1x (74): median best +41%, day 21 -3%; +25/50/100/200% 61/43/19/11%.
- 120 DTE at the money (74): median best +36%; +25/50% 63/~34%.
- 365 DTE 1.2x (73): median best +30%, day 21 +4%; +25/50/100% 59/27/12%.
- RSI > 30 on a 4%+ day, 45 DTE at the money, -50/-40/-30 (78): median best +37%, day 21 -42%; +25/50/100% 59/45/23%. Worse than the RSI first < 25/30 entry.

## 120 DTE calls: strike-pick fix, 1.1x vs ATM, entry IV (2026-12-20)
- pick() took strikes far off target on sparse chains (10/74 at 120 DTE, mostly 2020-03: XOM 65 vs spot 34, MS 70 vs 34). Now dropped when strike/spot is >5% off 1+X. Earlier 120 DTE exit means (+20% stock +15%) were inflated by them.
- Clean, -50/-40 bands, per trade mean: 1.1x n 64 / ATM n 66 are about equal. Hold 21 at the bid +12/+11% (median -10/-5%), stock +15% +8/+8%, trail +8/+8%, call +25% +1/+4% (win 70%).
- Entry IV (terciles of ~21): IV < ~0.40 wins with every exit (hold 21 +36/+28%, stock +15% +27/+23%); IV > ~0.50 loses with nearly every exit (-12 to -20% for 1.1x). IV / 20d realized vol is not monotonic. Small samples.
- IV rank (30d ATM call IV on entry vs its prior 252 sessions, from cached EOD chains: 2020+ only, 40 of 64 trades, terciles of 13). Mean per trade, 1.1x / ATM: IVR > 0.52 loses with nearly every exit (hold 21 -27/-20%, stock +15% -21/-16%); IVR 0.30-0.52 is best (stock +15% +25/+21%, hold 21 +14/+12%); IVR < 0.30 is flat (+3 to +7%). Low IVR after a -40% crash often means the drop was slow, not a panic.

## Current playbook: 30-day swing after a crash (2026-12-20, small samples)
### Entry
1. Stock down 40% or more from its 52-week high.
   - At -40%: buy the first day RSI(14) closes below 30.
   - At -50% or deeper: first close below 25.
   Shallower drops (-20 to -30%) only give about +7-9% median best over 30 days, too small for a 10-40% target.
2. Market in stress: VIX above 30, or 25% or fewer stocks above their moving average. Raised the +20% hit rate a lot (-40 band, 2013-26: 36% vs 11%).
3. Skip it when:
   - QQQ is sideways (100-day range under 15%): +20% hits fall from 28% to 10%.
   - QQQ is above its 50-day average.
4. Optional: waiting for RSI to cross back above 30 on a 4%+ up day works on shares (-50 band: 69% reach +10%), but was worse for the bought 45-day calls (priced in the jump, fast decay).

### Purchase, by IV rank at entry (30d ATM IV vs its prior year)
| IV rank | Buy | Exit | Mean per trade |
|---|---|---|---|
| 0.30-0.52 | 120-day at-the-money call | stock +15%, else sell day 21 | +21% (1.1x strike +25%) |
| above 0.52 | shares, not calls (calls lose 16-27% here) | +10 to +20%, else sell day 21 | - |
| below 0.30 | shares, or a 1-year at-the-money call | same | calls only +3-7% |

- At the money vs 1.1x: equal returns, ATM had the better median.
- 1-year ATM: steadiest over 21 sessions (median +4%, worst -71% vs -92%), less upside.
- Options: about 5-8% of capital per trade; one in four call trades can lose more than half.
- Caveats: IV-rank cutoffs come from 13 trades per group; stress/sideways filters tested on shares only, not with the calls.

## 2nd dip with divergence (QQQ Nov 5/Nov 20 2026, MSFT Dec 4/Dec 16 2026 examples), H=21
Rule: RSI <= 30 again 5-30 sessions after an earlier dip <= 30, at a lower close but RSI not lower; then RSI crosses back above 30 on a 4%+ day within 10 sessions.
Stocks, 21 sessions, hits +10/20/30/40% before -20% close (n, best median, g1-g3):
| band | 2nd dip div + 4%+ day | RSI first < 30 | plain 4%+ day |
|---|---|---|---|
| -20 | 43, +11.5%, 53/9/2 | 594, +7.0%, 30/5/0 | 126, +8.4%, 43/6/1 |
| -25 | 62, +10.1%, 48/18/3 | 463, +7.8%, 39/10/1 | 130, +8.9%, 45/15/2 |
| -30 | 94, +12.1%, 52/28/7 | 677, +9.3%, 46/15/4 | 176, +10.8%, 50/26/6 |
| -40 | 80, +14.6%, 64/35/10 | 326, +12.3%, 59/26/10 | 149, +12.9%, 59/28/9 |
| -50 | 112, +18.1%, 71/43/19 | 311, +19.6%, 69/43/23 | RSI first < 25: 140, +24.2%, 67/51/38 |
- Best trigger in the -20 to -40 bands; at -50 the first dip < 25 stays best. 2nd dip without the 4%+ day adds nothing.
- SPY/QQQ -30 band: 2nd dip 11 trades, +13.5%, +5/10/15% hits 82/64/36 vs RSI first < 30 83/52/22.

## Avoiding the worst call trade (120 DTE ATM, -50/-40, 66 trades; `X=0 DTE=120 leaps_bounce_best.py`)
- Worst 12 (hold 21 at the bid -47 to -88%): 9 of 12 in 2022 (ADBE, INTC, TSLA x3, NFLX, NVDA), 2 in March 2020. Medians vs
  the rest: IV 0.58 vs 0.43, IV rank 0.59 vs 0.41, QQQ 24% vs 14% off its high, stock fell another 18% vs 5% within 21 days.
- Filters (kept trades: hold 21 mean / worst): IV <= .50 +16% / -88% (skipped +1%); QQQ off high > -20% +15% / -64%
  (skipped +6%); IV rank <= .52 +9% / -61% (skipped +13%). They raise the mean, but no filter removes the -60 to -90% trades.
- Stops (hold 21; mean / median / worst): none +11 / -5 / -88; call -40% +6 / -19 / -40; call -30% +7 / -30 / -30;
  stock -10% +4 / -15 / -74; stock -15% +6 / -7 / -77; call +25% target with -50% stop +3 / +25 / -50.
  A call stop caps the loss but halves the mean; a stock stop is worse (the call is already down more).
- Treat the premium as the stop: size each call so a total loss is an acceptable account loss, and skip high IV (> .50)
  entries in a deep QQQ drawdown, which held most of the losers.
- Did QQQ keep falling? Partly. QQQ over the same 21 sessions, worst 12 vs rest: median -4% vs +4%, low -9% vs -3%.
  Hold 21 by QQQ's 21d move: <= -5% n 9 mean -46% (all 9 lost); -5 to 0% n 9 +16%; 0 to +5% n 25 +17%; > +5% n 23 +25%.
  But 4 of the worst 12 lost with QQQ flat or up (GM, BAC March 2020 with QQQ +10/+17%; TSLA Oct/Nov 2022): the stock
  itself fell. Correlation of the call result with QQQ 21d 0.29, with the stock 21d 0.88. Hindsight, not a filter.

## Is the 4%+ day just beta? (H=21, stocks; n, best median, +10/20/30% hits)
- Relative to own vol (up day >= 2 sigma of the last 20 days) is worse in every band: -30 129, +7.9%, 37/15/4; -40 83, +10.5%, 53/23/7 (vs 4%+ day 176, +10.8%, 50/26/6 and 149, +12.9%, 59/28/9). Raw 4% favors high-vol stocks, which bounce further.
- Relative to the market (return - beta x QQQ return >= 4%): about equal to raw 4%, slightly better at -25/-30: -25 69, +9.8%, 49/17; -30 98, +11.6%, 51/31/6 (2013-26 +20% hit 41% vs 30%); -40 81, +12.8%, 59/30/9; -50 128, +19.4%, 69/45/23.
- 2nd dip divergence + raw 4%+ day stays best at -20 and -40; the beta-beat version of it is not better (-40: 58/32/10 vs 64/35/10).

## 2nd dip with lower VIX, then RSI crosses its SMA14 (H=21, stocks; n, best median, +10/20/30%)
VIX (market IV) at the 2nd dip below its peak during the 1st dip. No edge: worse at -20/-25/-30 (-30: 225, +8.0%, 39/11/2 vs VIX not lower 144, +9.3%, 44/18/4), equal at -40/-50. Adding it to the 2nd dip divergence + 4%+ day: -40 46, 65/33/11 vs 80, 64/35/10; -30 56/20 vs 52/28. VIX, not VXN or the stock's own IV (own IV only cached 2020+).

## Call debit spread vs plain ATM call (120 DTE, buy ATM, sell 1.15x / 1.2x same expiry, 21 sessions, mean per trade)
| exit | plain ATM (n 66) | spread 1.15x (59) | spread 1.2x (56) |
|---|---|---|---|
| call +25% | +4%, win 71% | +5%, 71% | +7%, 75% |
| stock +15% | +8% | +6% | +5% |
| hold 21 (bid) | +11%, median -5% | +2%, median +2% | +2%, median +2% |
| worst | -88% | -84% | -85% |
Spread: smaller mean, better median, no tail protection. Best by IV rank top tercile (call +25%: +9% / +16%, selling rich IV). With chains now filled (57 trades) the plain call's high-IVR tercile is no longer a loser (hold 21 +6% for all three terciles): the earlier "IVR > .52 loses" (40 trades) does not hold.

## VXN (QQQ implied vol) instead of VIX; 2nd dip at RSI 35 (H=21, stocks; n, best median, +10/20/30%)
- VXN lower at the 2nd dip: same as VIX, no edge (-30: 191, 36/11 vs VXN not lower 171, 47/16; -50: 138, 67/45/25 vs 78, 65/35/15). SPY/QQQ: 8 cases each side.
- 2nd dip < 35 divergence, then RSI > 35 on a 4%+ day: 2-3x the signals of the RSI 30 version, same or better at -20..-30: -20 137, 47/11; -25 132, 55/19 (RSI 30 version 61, 48/18); -30 222, 53/26 (94, 52/28). Worse at -40 (183, 51/22 vs 79, 63/34). SPY/QQQ -30: 22, 73/50/23.

## Per-stock RSI threshold (own 5th / 10th percentile of RSI over the prior 2 years) instead of 30/35
No better than the fixed levels. 2nd dip < own p10 divergence, then RSI back above p10 on a 4%+ day: -20 167, 49/12 (RSI 35 version 139, 47/12); -25 166, 52/17 (133, 55/19); -30 239, 51/26 (224, 53/26); -40 162, 52/25 (RSI 30 version 80, 64/35); -50 193, 70/44/22. Without the 2nd dip ("RSI > own p10 on a 4%+ day") about equal to "RSI > 30 on a 4%+ day" with ~1.5-2x the signals.

## Stock's own IV at the 2nd dip (30d ATM call IV vs its peak 5-45 sessions earlier; stocks 2020+, cached chains; engine/experiments/own_iv_2nd_dip.py)
Opposite of the idea: own IV NOT lower (as high or higher than at the 1st dip, i.e. capitulation) does better. n, best median, +10/20/30% in 21 sessions:
| signal | IV not lower | IV lower |
|---|---|---|
| 2nd dip < 30, divergence | 110, +11%, 52/27/7 | 191, +8%, 43/10/5 |
| 2nd dip < 35 divergence, then RSI > 35 on a 4%+ day | 44, +16%, 73/25/2 | 129, +12%, 57/22/9 |
| 2nd dip divergence, then RSI > 30 on a 4%+ day | 41, +18%, 73/41/12 | 55, +11%, 58/24/5 |
Holds in every band for the plain divergence (e.g. -40: 59/45/14 vs 45/16/8). Small, 2020-26 only.

## 4% on the close or on the intraday high? (H=21, stocks; n, +10/20%)
Close. High 4%+ above the prior close (any close) adds signals but is worse or equal: -20 187, 40/6 vs close 126, 43/6; 2nd dip version -20 64, 50/6 vs 43, 53/9; -25 88, 42/16 vs 62, 48/18. Faded days (high 4%+, close < 4%) are the weak part: -20 61, 34/5; -25 45, 36/11.

## Scanner (backend/swing_scanner.py)
Runs the playbook on the latest closes; Celery beat `swing-scanner-close` weekdays 21:40 UTC, Slack alert via FRESH_ALERT_WEBHOOK
(task `run_swing_scanner`). Stocks firing get their own-IV check (ThetaData EOD, through the prior session).
Backtest (backend/swing_backtest.py, yfinance full history, next open, 21 sessions; n, best median, +10/+20 before -20%, bracket mean / worst / win%):

| Rule (since 1999) | n | best | +10/+20 | trade | worst | win |
|---|---|---|---|---|---|---|
| 2nd dip < 35 + 4% day (-20..-40) | 498 | +10.8% | 52/20 | +2.4% | -35% | 68% |
| 2nd dip < 30 + 4% day (-40..-50) | 80 | +14.6% | 64/35 | +4.8% | -33% | 65% |
| RSI first < 25 (-50+) | 141 | +24.0% | 67/51 | +6.4% | -41% | 65% |
| SPY/QQQ 2nd dip < 30 (-30+) | 11 | +13.5% | 64/27 | -0.4% | -20% | 36% |

Matches the research counts (79 vs 80, 491 vs 498). All history (pre-1999 included) is weaker: 845 signals 47/16, 149 at 54/28.
Worst trades go past -20%: gap-downs through the stop.

## Late entry: buying k sessions after the RSI(2) < 5 signal (`late_entry.py`; weak spell, +15% or 42 sessions, per trade)
- All signals, k = 1..5: mean 3.6 / 3.3 / 3.3 / 3.1 / 3.1%, win 65-66%, vs QQQ +1.4 to +1.5 for every k. Waiting costs
  about 0.1% a day, nothing more.
- Only when the stock is still below the day-1 entry with RSI(2) < 5 (the LLY case): k 2..5 mean 4.3 / 4.8 / 4.7 / 4.4%,
  win 68-70%, +15% hit 37-42% (on time 35%). The same signals entered on time earned +2.3 / +1.4 / 0.0 / -2.5%: the late,
  lower price beats the on-time buy in 60-78% of pairs. vs QQQ about the same as on time (+1.4 to +2.0; 2013+ about 0).
- So a missed signal is still a buy while the stock stays down and RSI(2) < 5; it is not a bigger edge vs QQQ.

## How often RSI(2) < 5 fires, and rarer versions (`rsi2_freq.py`; weak spells 1999+, next open, +15% or 42 sessions)
- Per stock it fires once every 29 weak sessions, but across 68 stocks 61% of weak sessions have at least one signal.
- Lower RSI is not better: < 1 mean 2.5% (n 51), 1-2.5 3.1%, 2.5-5 3.8%.
- 5d return at the signal: <= -15% mean 5.8% / median 15% (n 356), -10 to -15% 3.8%, -5 to -10% 3.9%, > -5% 2.8%.
  vs QQQ since 2013: -1.3 / -0.1 / 0.0 / -1.4. Bigger drops pay more, but not more than QQQ.
- Signals the same day: 1 alone 1.5%, 2-3 2.5%, 4-9 3.5%, 10+ 5.1% (vs QQQ +0.2). Crowded days are market selloffs: the
  return is QQQ's bounce, not the stock's.
- So the trigger mostly times a weak market; no version beats QQQ since 2013 by more than noise.

## Exit grid on the scanner's BUY rules (backend/swing_exits.py, stocks since 1999; mean per trade, win, 1999-2012 / 2013+, worst, sessions held, mean per session)
| Rule | +10/+20 tgt, -20 stop, 21d (now) | +20 tgt, no stop, 21d | +20 tgt, no stop, 42d |
|---|---|---|---|
| 2nd dip < 35 + 4% day (497) | +2.5%, 68%, 0.7/5.1, -35%, 13d | +3.7%, 63%, 0.7/8.1, -41%, 19d | +5.6%, 67%, 2.2/10.8, -48%, 35d |
| 2nd dip < 30 + 4% day (80) | +4.8%, 65%, 3.7/6.9, -33%, 16d | +6.1%, 68%, 5.4/7.4, -24%, 18d | +6.9%, 70%, 5.9/8.9, -51%, 30d |
| RSI first < 25 (140) | +6.5%, 65%, 6.1/7.5, -41%, 12d | +9.5%, 72%, 9.8/8.3, -35%, 14d | +12.8%, 84%, 12.7/12.9, -44%, 21d |

- The -20% stop costs money in every rule and both halves; gaps fill it far below -20% anyway (worst -33 to -41% with it).
- +20% target, no stop, 21 sessions beats the current exits everywhere, at about the same return per session held (0.2-0.7%).
- 42 sessions adds mean but not per session; it only pays if capital is idle. Size for a -40/-50% worst trade (no stop).
- RSI 35 rule: almost nothing 1999-2012 (+0.7%), all of it 2013+.

## 2nd dip divergence + RSI > 30 on a 4%+ day, 120 DTE ATM calls (72 trades)
Call +25%: +3% mean, 71% win, worst -94%. +25% / -50%: +1%. +50%: +6%, 56% win. +100%: +16%, 53% win.
Median best +46%, day 21 +6%. Shares remain the better vehicle (no -94% tail).

## Portfolio (backend/swing_portfolio.py, stock BUY signals 1999-2026, 719 signals; N max positions of 1/N equity, one per ticker)
CAGR / max drawdown (first pass: closed-trade equity, understated; daily mark-to-market below); cost per round trip 0.2%. SPY buy & hold: 8.4% / -55%.

| Exit | N | trades taken | cash idle | idle cash in SPY |
|---|---|---|---|---|
| old: +10/+20, -20 stop | 3 | 318 | 6.1% / -45% | 13.1% / -47% |
| old | 5 | 399 | 4.4% / -29% | 11.5% / -43% |
| new: +20, no stop | 3 | 273 | 10.6% / -26% | 16.8% / -32% |
| new | 5 | 339 | 7.8% / -19% | 14.2% / -31% |
| new | 10 | 439 | 5.6% / -18% | 11.6% / -40% |

- New exit beats old at every N. Costs: 0.2% per trade costs about 0.5-0.7% a year.
- Signals are sparse: cash sits idle most of the time; the edge comes from parking it in SPY and swapping into signals.
- Fewer, bigger positions win (3-5); 10 dilutes.
- Survivorship bias: ST is today's large caps, so 1999-era losers that dropped out of the index are missing. Treat the CAGRs as upper bounds.

## Scanner vs simply holding QQQ when it is weak (`qqq_weak_hold.py`; CAGR / DD, 1999-2026 | 1999-2012 | 2013-2026)
| Strategy | 1999-2026 | 1999-2012 | 2013-2026 |
|---|---|---|---|
| SPY buy and hold | 8.3% / -55% | 2.5% / -55% | 14.1% / -34% |
| QQQ buy and hold | 10.4% / -83% | 2.2% / -83% | 19.0% / -35% |
| SPY, QQQ while weak + 42d (QQQ 54% of days) | 10.3% / -83% | 2.2% / -83% | 18.6% / -32% |
| SPY, QQQ only while weak (31% of days) | 8.0% / -80% | -0.6% / -80% | 17.0% / -30% |
| SPY, cash while weak | 5.8% / -25% | 1.7% / -25% | 9.8% / -19% |
| scanner all 68 RSI(2), no target | 14.2% / -48% | 16.8% / -48% | 11.4% / -36% |
| scanner all 68 RSI(2), +15% | 19.6% / -44% | 16.8% / -44% | 22.4% / -31% |
- Holding QQQ when it is weak is just QQQ buy and hold: it rides 2000-2002 down (-83%). The weak regime is not the edge.
- The scanner does better with its +15% target (sell into the bounce, money back to SPY). Without a target it trails SPY
  since 2013. +15% is the best target in the 9-20% robustness range, and the 68 are today's survivors: both inflate it.

Daily mark-to-market (same sim, equity at each close; ranked = strongest rule first when slots are full: RSI < 25, then < 30, then < 35):

| Exit | N | cash idle | ranked | idle in SPY | ranked |
|---|---|---|---|---|---|
| old | 3 | 7.0% / -33% | 7.5% / -38% | 12.9% / -52% | 13.6% / -52% |
| new | 3 | 9.0% / -35% | 10.7% / -34% | 14.7% / -58% | 16.4% / -57% |
| new | 5 | 5.8% / -36% | 6.7% / -35% | 11.9% / -57% | 12.8% / -56% |

Real drawdowns are -35% (cash) and as deep as SPY's -55% when parked in SPY. Ranking adds 1-2%/yr.

## Survivorship / membership (backend/swing_pit.py, signals 2017-2026, +20 target, no stop, 21d; DB candles incl. delisted)
Point-in-time universe: top 100 by prior-year dollar volume among $5B+ revenue companies (no ETFs).

| Rule | fixed ST list | PIT universe | PIT names not in ST |
|---|---|---|---|
| 2nd dip < 30 + 4% day | 25, +7.5%, 72% win | 55, +5.7%, 69% | 32, +4.4%, 66% |
| 2nd dip < 35 + 4% day | 175, +8.4%, 82% | 307, +6.7%, 73% | 150, +5.1%, 65% |
| RSI first < 25 | 32, +7.3%, 66% | 145, +5.7%, 66%, worst -62% | 114, +5.4%, 67% |

The fixed list (today's winners) adds about 2-3% per trade; the rules still earn +4-6% per trade on names picked without
hindsight. A wider PIT universe doubles the signals (less idle cash) at a lower mean. Dollar volume alone is unusable:
adjusted price x raw volume ranks reverse-split penny stocks at the top.

## Target picked per trade, 10-30% (`target_rules.py`; scanner all 68, RSI(2) < 5, 5 slots; CAGR / DD)
| Target | trades | 1999-2026 | 1999-2012 | 2013-2026 |
|---|---|---|---|---|
| fixed +10% | 493 | 15.7% / -49% | 18.2% / -49% | 13.1% / -31% |
| fixed +15% | 425 | 19.6% / -44% | 16.8% / -44% | 22.4% / -31% |
| fixed +20% | 392 | 11.9% / -43% | 12.7% / -43% | 10.8% / -32% |
| fixed +25% | 383 | 14.1% / -44% | 17.2% / -44% | 10.9% / -36% |
| fixed +30% | 377 | 13.6% / -51% | 15.8% / -51% | 11.3% / -35% |
| 1.0 x vol (63d std x sqrt 42) | 415 | 15.0% / -43% | 15.2% / -39% | 14.5% / -43% |
| 1.5 x vol | 394 | 14.6% / -50% | 19.2% / -50% | 10.0% / -37% |
| back to the 20d high | 424 | 15.6% / -46% | 16.3% / -46% | 14.7% / -28% |
| back to the 50d average | 452 | 18.4% / -45% | 20.6% / -45% | 16.1% / -30% |
- Not monotonic (+15% 19.6, +20% 11.9, +25% 14.1): with 5 slots, which trades get a slot shifts with the target. +15% is
  a lucky pick; any 10-30% target gives 12-20%, all above SPY 8.3%.
- Back to the 50d average (clipped 10-30%, median 10%) is the best rule and steady in both halves; the scanner uses it.
- Judgment per trade can't be backtested; the 12-20% spread is what the target choice is worth.

Portfolio 2017-2026 (swing_pit.py; ranked, 0.2% cost, daily mark-to-market, CAGR / max DD; SPY 13.9% / -34%):

| Universe | N | trades | cash idle | idle in SPY |
|---|---|---|---|---|
| fixed ST | 3 | 77 | 9.8% / -16% | 21.5% / -25% |
| fixed ST | 10 | 125 | 6.5% / -11% | 17.4% / -30% |
| PIT | 3 | 143 | 2.8% / -55% | 13.0% / -49% |
| PIT | 10 | 262 | 7.5% / -19% | 18.2% / -35% |
| PIT, no RSI first < 25 | 3 | 111 | 4.6% / -24% | 13.7% / -30% |
| PIT, no RSI first < 25 | 10 | 202 | 6.0% / -15% | 17.3% / -30% |

- Without hindsight, 3 positions is a bad idea (-55%: concentrated in names that kept crashing); spread to ~10.
- RSI first < 25 (-50% drops) carries the PIT drawdown; dropping it halves the drawdown at a similar return.
- Realistic expectation: ~17-18%/yr with idle cash in SPY vs SPY 13.9%, at about SPY's drawdown. The fixed-list 21.5% is
  inflated by hindsight.

## Own IV in the portfolio (engine/experiments/own_iv_portfolio.py, ST signals 2020-03+, cached chains)
Only 42 signals have cached IV; 8 IV-not-lower (+11.2% per trade, 75% win) vs 34 lower (+5.2%, 77%).
As a hard filter it leaves 6 trades (cash idle, 1.5-2.4%/yr); as a rank it changes nothing (9.0% vs 9.6% at N=3).
Too few signals to use; keep it as an alert note only.

Exits on the PIT universe (swing_pit.py, 2017+, 497 signals; per trade mean / win / worst; portfolio N=10 ranked, idle in SPY):

| Exit | all rules | portfolio | no RSI first < 25 | portfolio |
|---|---|---|---|---|
| +20, no stop, 21d | +6.7%, 72%, -62% | 19.0% / -35% | +7.0%, 74%, -29% | 18.1% / -30% |
| no target, 21d | +7.6%, 70%, -62% | 19.2% / -34% | +6.8%, 72%, -29% | 16.1% / -30% |
| +20, -30 stop, 21d | +6.0%, 71%, -49% | 16.7% / -37% | +6.7%, 73%, -30% | 17.8% / -30% |
| +20, no stop, 42d | +8.3%, 73%, -60% | 17.3% / -35% | +8.1%, 72%, -57% | 16.9% / -30% |
| +30, no stop, 42d | +8.7%, 69%, -60% | 18.1% / -34% | +8.0%, 69%, -57% | 14.3% / -31% |

+20% / no stop / 21 sessions stays the pick: 42 sessions earns more per trade but less per year (slots tied up). A -30% stop
hurts. Scanner and alert now say ~10 positions of ~10%, idle cash in SPY.

## PIT sizing, ranking, RSI < 25 (2017+, +20% / no stop / 21d, idle cash in SPY, 0.2% cost)
CAGR / max DD (SPY 13.9% / -34%):

| | N=5 | N=7 | N=10 | N=15 | N=20 |
|---|---|---|---|---|---|
| all rules, ranked by rule | 16.6 / -41 | 18.2 / -37 | 19.0 / -35 | 17.9 / -35 | 16.5 / -35 |
| no RSI < 25, ranked by rule | 17.7 / -29 | 18.8 / -30 | 18.1 / -30 | 16.8 / -30 | 15.8 / -32 |

- Ranking (rule, deepest/shallowest drop, lowest RSI, biggest day, none) moves CAGR by at most ~1 pt in any cell: noise.
- An RSI < 25 stop of its own makes it worse (N=10: -20% 16.3 / -36, -30% 16.8 / -36, -40% 18.7 / -36).
- Decision: the scanner lists RSI first < 25 as SKIP; size ~7 positions of ~14%, idle cash in SPY.

## PIT vol-scaled size, sector cap (no RSI < 25, ranked by rule, idle in SPY)
| | N=5 | N=7 | N=10 |
|---|---|---|---|
| equal | 17.7 / -29 | 18.8 / -30 | 18.1 / -30 |
| vol-scaled (median 20d vol / own), 0.5-2x | 16.5 / -29 | 18.2 / -29 | 18.7 / -30 |
| vol-scaled, 0.5-1x | 18.3 / -29 | 19.1 / -30 | 17.9 / -30 |
| sector cap 2 | 19.5 / -29 | 19.1 / -30 | 17.9 / -30 |
| sector cap 3 | 18.1 / -29 | 18.9 / -30 | 18.3 / -30 |

Sectors from yfinance today (334/356 trades; delisted names uncapped). Nothing moves the drawdown; return moves within ~1 pt
in no consistent direction (cap 2 helps only at N=5). Kept equal size, no cap.
The scanner now scans ST + this year's point-in-time top 100 (`swing_scanner.pit_top`), the universe the portfolio numbers come from.

## PIT exits and entry filters (no RSI < 25, ranked by rule, idle in SPY; CAGR / max DD)
Exits (trade mean; N=7; N=10): +20% fixed 7.0%; 18.8 / -30; 18.1 / -30. Per-rule targets (< 35 at +10/15/20%, < 30 at +20/30%)
land within 18.0-18.7 at N=7; trailing stops (sell after a +10-20% high gives back 5-10%, 21-42d) 14.8-18.4. Kept +20% fixed.

| entry filter | n | trade mean | N=7 | N=10 |
|---|---|---|---|---|
| all | 356 | 7.0 | 18.8 / -30 | 18.1 / -30 |
| SPY above its 200d | 110 | 1.9 | 16.2 / -33 | 15.1 / -33 |
| SPY below its 200d | 246 | 9.3 | 16.6 / -31 | 16.6 / -30 |
| next open < +2% gap | 304 | 7.2 | 17.2 / -30 | 17.2 / -30 |
| next open below signal close | 196 | 8.7 | 16.0 / -30 | 16.4 / -30 |

Signals in a market downtrend pay ~5x more per trade, but filtering either way leaves more cash in SPY and lowers CAGR.
(200d MA from 2017 data only, so 2017 counts as "below".) Kept no filter.
Pre-2017 PIT is not possible: DB candles start 2015-11 and the list needs a prior year of dollar volume.

## Shorter holds, trend-scaled size, RSI < 25 at part size, ST since 1999 (CAGR / max DD)
200d MA now from full SPY history (2017 no longer all "below"): SPY above 112 signals, 1.7%/trade; below 244, 9.4%. Filters still lose.

- PIT shorter holds (no RSI < 25; N=7): +20 or 5d 15.2 / -32, 10d 13.5 / -30, 15d 16.6 / -30, 21d 18.8 / -30; +10% target the same or worse. 21d stays.
- PIT size x0.5-1 when SPY is above its 200d, x1-2 below: 16.8-18.4 at N=7 vs 18.8 equal. Equal size stays.
- PIT RSI < 25 at 1/3, 1/2, full slot, N=7: 17.6 / -32, 17.8 / -34, 18.2 / -37 vs skipped 18.8 / -30. Skip stays.
- ST list since 1999, current playbook, idle in SPY (SPY 8.4% | 5.3% to 2016):

| | N=5 | N=7 | N=10 |
|---|---|---|---|
| all rules, whole / 1999-2016 | 12.8 / -56 \| 9.4 / -56 | 12.6 / -50 \| 9.2 / -50 | 11.4 / -50 \| 8.0 / -50 |
| no RSI < 25 | 11.6 / -50 \| 7.7 / -50 | 11.8 / -49 \| 7.9 / -49 | 10.5 / -52 \| 6.7 / -52 |
| all rules, cash idle | 6.7 / -35 | 6.6 / -29 | 5.5 / -27 |
| no RSI < 25, cash idle | 4.8 / -30 | 5.0 / -29 | 3.7 / -26 |

On ST since 1999 RSI < 25 adds ~1-1.5%/yr at no extra drawdown, but ST is today's survivors: a -50% crash that ended in delisting
is exactly the trade it can't contain (PIT 2017+, delisted names included, shows the -62% trades). Skip kept; the -50% drawdowns
pre-2017 are the parked SPY in 2008 (cash idle: -29%).

## Idle cash in SPY only above its 200d (no RSI < 25, ranked; CAGR / max DD)
| | N=5 | N=7 | N=10 |
|---|---|---|---|
| ST since 1999: always SPY | 11.6 / -50 | 11.8 / -49 | 10.5 / -52 |
| ST since 1999: SPY above 200d, else cash | 10.8 / -32 | 11.0 / -33 | 9.8 / -33 |
| PIT 2017+: always SPY | 17.7 / -29 | 18.8 / -30 | 18.1 / -30 |
| PIT 2017+: SPY above 200d, else cash | 15.7 / -30 | 17.0 / -29 | 17.2 / -25 |
| PIT 2017+: cash idle | 7.5 / -22 | 7.6 / -18 | 7.1 / -15 |

Adopted: ~1-2%/yr less for -33% instead of -49% through 2008 (2017+ crashes were too fast for the 200d to help much).
The scanner prints SPY vs its 200d and where idle cash goes.

## Cash switch: 100/150/200d average, position count (no RSI < 25, ranked; CAGR / max DD)
Average now from full SPY history (1999 no longer starts in cash). ST since 1999 (whole | 1999-2016):

| | N=5 | N=7 | N=10 | N=15 |
|---|---|---|---|---|
| 100d | 10.1 / -34 \| 6.8 | 10.3 / -34 \| 6.7 | 9.0 / -42 \| 5.1 | 8.1 / -40 \| 4.3 |
| 150d | 10.5 / -36 \| 7.7 | 10.8 / -36 \| 7.6 | 9.5 / -36 \| 6.1 | 8.7 / -33 \| 5.4 |
| 200d | 11.0 / -32 \| 8.2 | 11.2 / -33 \| 8.1 | 10.0 / -33 \| 6.6 | 9.2 / -29 \| 5.9 |

PIT 2017+: 100d 15.8 / -22, 17.0 / -20, 17.0 / -18, 16.3 / -15; 150d 15.4 / -30, 16.5 / -29, 16.6 / -25, 16.1 / -24;
200d 15.7 / -30, 17.0 / -29, 17.2 / -25, 16.5 / -24; always SPY 17.7 / -29, 18.8 / -30, 18.1 / -30, 16.8 / -30.
100d wins only on 2017+ (fast 2020/2022 drops) and loses ~1%/yr since 1999: kept 200d (longer sample, less fitted).
N=7 earns most in both samples; N=10 trims the 2017+ drawdown (-25 vs -29) for ~1%/yr less since 1999. Kept ~7.

## List size and the up-day threshold (no RSI < 25, idle in SPY above its 200d else cash; CAGR / max DD)
PIT list size, 2017+ (`PIT_N=` on swing_pit.py; trade mean, N=7, N=10):

| top | signals | trade mean | N=7 | N=10 |
|---|---|---|---|---|
| 50 | 175 | 6.2 | 15.0 / -27 | 14.5 / -25 |
| 100 | 356 | 7.0 | 17.0 / -29 | 17.2 / -25 |
| 200 | 724 | 6.3 | 17.2 / -33 | 15.6 / -33 |
| 300 | 1028 | 6.4 | 14.1 / -38 | 14.8 / -36 |

Up-day threshold (`DAY=` on swing_pit.py / swing_portfolio.py), N=7:

| day | PIT 2017+ | ST since 1999 |
|---|---|---|
| 2% | 14.9 / -31 | |
| 3% | 15.7 / -29 | 9.9 / -41 |
| 4% | 17.0 / -29 | 11.2 / -33 |
| 5% | 15.1 / -29 | |
| 6% | 16.6 / -22 | 7.3 / -37 |

Top 100 and 4% stay: both are the best or tied in each sample, and 4% wins clearly since 1999.

## Per-rule up-day and RSI levels (no RSI < 25, +20 / 21d, idle in SPY above its 200d else cash; CAGR / max DD)
`GRID=1` on swing_pit.py prints only this portfolio (~10 s); knobs `DAY` (both rules, or the < 35 rule when `DAY30` is set), `DAY30`, `L35`, `L30`.

| variant | PIT n | trade mean | PIT N=7 | PIT N=10 | ST since 1999 N=7 |
|---|---|---|---|---|---|
| playbook: 4% day, RSI 35 / 30 | 356 | 7.0 | 17.0 / -29 | 17.2 / -25 | 11.2 / -33 |
| < 35 at 3%, < 30 at 5% | 515 | 5.5 | 15.6 / -29 | 17.2 / -26 | 9.6 / -42 |
| < 35 at 5%, < 30 at 3% | 290 | 7.1 | 15.6 / -29 | 16.0 / -25 | 9.2 / -31 |
| < 35 at 4%, < 30 at 6% | 329 | 7.3 | 16.5 / -29 | 16.7 / -26 | 10.8 / -34 |
| < 35 at 3%, < 30 at 6% | 502 | 5.6 | 16.0 / -29 | 17.4 / -26 | 9.6 / -43 |
| < 35 at 3%, < 30 at 4% | 529 | 5.5 | 16.2 / -29 | 17.4 / -25 | 9.9 / -41 |
| < 35 at 5%, < 30 at 4% | 272 | 7.7 | 16.1 / -29 | 16.5 / -25 | 9.4 / -33 |
| RSI 33 instead of 35 | 310 | 6.9 | 13.1 / -44 | 13.5 / -40 | 8.7 / -41 |
| RSI 37 instead of 35 | 406 | 6.2 | 16.8 / -25 | 16.1 / -21 | 11.2 / -36 |
| RSI 40 instead of 35 | 478 | 5.1 | 14.6 / -24 | 15.0 / -21 | 10.8 / -35 |
| RSI 28 instead of 30 | 328 | 7.1 | 15.0 / -30 | 15.6 / -28 | 11.3 / -35 |
| RSI 32 instead of 30 | 377 | 6.6 | 16.8 / -30 | 16.7 / -27 | 10.5 / -35 |
| RSI 35 instead of 30 | 409 | 6.0 | 15.4 / -30 | 15.2 / -27 | 9.1 / -38 |
| 2% day | 837 | 4.2 | 14.9 / -31 | 14.8 / -29 | 10.1 / -44 |
| 5% day | 258 | 7.9 | 15.1 / -29 | 15.6 / -26 | 9.2 / -33 |

Nothing beats the playbook in both samples (4% day, RSI 35 / 30 stay). `GRID=1` on swing_portfolio.py prints the ST N=7 cell.

## RSI(2) < 5 vs RSI(14) < 25 (`rsi14_vs_rsi2.py`; scanner all 68, 5 slots; CAGR / DD)
- Not the same signal: 66% of RSI(14) < 25 signals have RSI(2) < 5 within 3 sessions, but only 11% of the 5243 RSI(2)
  signals have RSI(14) < 25 (28% have RSI(14) < 30). RSI(14) < 25 is a rarer subset (893): long slides, not short dips.
| Trigger | Target | trades | 1999-2026 | 1999-2012 | 2013-2026 |
|---|---|---|---|---|---|
| RSI(2) < 5 | 50d avg | 452 | 18.4% / -45% | 20.6% / -45% | 16.1% / -30% |
| RSI(2) < 5 | +15% | 425 | 19.6% / -44% | 16.8% / -44% | 22.4% / -31% |
| RSI(14) < 25 | 50d avg | 241 | 11.4% / -43% | 10.1% / -36% | 12.5% / -43% |
| RSI(14) < 25 | +15% | 246 | 10.2% / -43% | 7.5% / -43% | 12.7% / -42% |
| RSI(14) < 30 | 50d avg | 334 | 10.7% / -56% | 10.0% / -56% | 11.1% / -34% |
- RSI(14) has a higher mean per trade (3.7%) but fires too rarely to keep 5 slots busy; money waits in SPY. Below SPY
  since 2013 (14.1%). One run with a partial yfinance download gave RSI(2) 15.6% / -56%: results move with the data.

## Cutting the scanner's drawdown (`drawdown.py`; all 68, RSI(2) < 5, 5 slots, 50d-average target; CAGR / DD)
| Idle slots | Stock stop (close) | 1999-2026 | 1999-2012 | 2013-2026 | worst DD |
|---|---|---|---|---|---|
| SPY alone | | 8.3% / -55% | 2.5% / -55% | 14.1% / -34% | 2007-10 > 2009-03 |
| SPY | none | 18.4% / -45% | 20.6% / -45% | 16.1% / -30% | 2007-12 > 2008-11 |
| SPY | -10% | 16.6% / -40% | 17.9% / -40% | 15.1% / -26% | 2007-12 > 2008-11 |
| SPY | -15% | 18.9% / -37% | 19.8% / -37% | 17.9% / -33% | 2008-05 > 2008-10 |
| SPY | -20% | 18.4% / -37% | 19.0% / -37% | 17.6% / -26% | 2008-04 > 2008-11 |
| cash | none | 10.2% / -42% | 15.6% / -42% | 5.0% / -32% | 2007-12 > 2008-11 |
| cash | -10% | 10.6% / -34% | 15.3% / -34% | 5.9% / -21% | 2007-12 > 2008-11 |
| SPY > 200d else cash | none | 16.7% / -43% | 18.2% / -43% | 15.2% / -29% | 2007-07 > 2008-11 |
| SPY > 200d else cash | -10% | 16.1% / -35% | 17.2% / -35% | 14.9% / -26% | 2007-07 > 2008-11 |
- The worst drawdown is buying dips in the 2008 crash. A -15 to -20% stock stop at the close cuts it to -37% at no CAGR
  cost; the scanner now prints a -15% stop. Cash or trend-filtered SPY for idle slots costs CAGR for little drawdown.
- Not buying when QQQ is 25%+ off its high is worse (10.1% / -60%): the deep-bear dips are where the return comes from.
- To go lower, size it: run the system on part of the account, rest in T-bills (half size roughly halves both).

## Divergence windows; RSI < 25 under the cash switch (+20 / 21d, idle in SPY above its 200d else cash; CAGR / max DD)
Knobs `A`/`B` (earlier dip A-B sessions back, playbook 5-30) and `W` (4% day within W sessions, playbook 10); `ALL25=1` keeps RSI first < 25.

| variant | PIT n | PIT N=7 | PIT N=10 | ST since 1999 N=7 | ST N=10 |
|---|---|---|---|---|---|
| playbook | 356 | 17.0 / -29 | 17.2 / -25 | 11.2 / -33 | 10.0 / -33 |
| + RSI first < 25 | 497 | 17.1 / -37 | 18.2 / -32 | 12.9 / -31 | 11.8 / -30 |
| earlier dip 3-30 back | 376 | 15.2 / -29 | 15.9 / -25 | 9.7 / -37 | 9.1 / -37 |
| 8-30 | 314 | 16.9 / -28 | 16.5 / -25 | 10.8 / -34 | 9.3 / -32 |
| 5-20 | 324 | 17.0 / -29 | 17.4 / -25 | 11.0 / -32 | 9.7 / -33 |
| 5-40 | 384 | 16.6 / -29 | 17.8 / -25 | 10.9 / -35 | 10.0 / -33 |
| 5-60 | 403 | 16.5 / -29 | 17.6 / -25 | 10.6 / -34 | 9.7 / -36 |
| 4% day within 5 | 332 | 17.0 / -29 | 17.1 / -25 | 11.2 / -32 | 9.9 / -33 |
| within 15 | 365 | 16.7 / -29 | 17.1 / -25 | 11.0 / -34 | 9.8 / -36 |
| within 20 | 368 | 16.5 / -29 | 17.1 / -25 | 11.0 / -34 | 9.9 / -36 |

Windows are flat (within ~0.5 pt except 3-30, which is worse): the playbook's stay.
RSI first < 25: with the cash switch it adds ~1.7%/yr on ST since 1999 at no extra drawdown, but on the PIT list (delisted
names in) it adds ~0-1%/yr for -37% vs -29% (N=7). ST overstates it (survivors), so it stays SKIP; the case for it is not dead.

## RSI first < 25 at part size under the cash switch; decision (CAGR / max DD; `GRID=1 ALL25=1 W25=`)
| RSI < 25 size | PIT N=7 | PIT N=10 | ST since 1999 N=7 | ST N=10 |
|---|---|---|---|---|
| skipped | 17.0 / -29 | 17.2 / -25 | 11.2 / -33 | 10.0 / -33 |
| 1/3 slot | 15.9 / -29 | 16.6 / -27 | 11.2 / -27 | 10.4 / -26 |
| 1/2 slot | 16.2 / -31 | 17.1 / -28 | 11.7 / -27 | 10.8 / -27 |
| 3/4 slot | 16.7 / -34 | 17.8 / -30 | 12.3 / -29 | 11.3 / -28 |
| full slot | 17.1 / -37 | 18.4 / -33 | 12.9 / -31 | 11.8 / -30 |

Decision: RSI first < 25 back in as BUY, full size, ~10 positions, ranked first. Against skip-at-7 it earns +1.4%/yr on PIT
(18.4 vs 17.0, drawdown -33 vs -29) and +0.6%/yr on ST since 1999 (11.8 vs 11.2, drawdown -30 vs -33). Part size only dilutes.

## Exits and holds on the new playbook (RSI<25 in, cash switch, 2026-12-21)

CAGR / max DD, ranked, 0.2% cost, idle cash in SPY only above its 200d. Knobs `TP`, `H`, `SL` on the GRID paths.

| exit | PIT N=7 | PIT N=10 | ST N=7 | ST N=10 |
|---|---|---|---|---|
| **+20%, 21d, no stop (playbook)** | 17.1/−37 | **18.4/−33** | 12.9/−31 | **11.8/−30** |
| +15%, 21d | 17.9/−37 | 18.5/−33 | 12.4/−31 | 11.3/−30 |
| +25%, 21d | 15.6/−37 | 17.2/−32 | | |
| +30%, 21d | 15.3/−37 | 17.4/−32 | 12.4/−32 | 11.6/−31 |
| no target, 21d | 17.2/−37 | 18.6/−32 | 11.5/−37 | 10.8/−32 |
| +20%, 15d | 13.1/−37 | 14.3/−33 | 10.1/−29 | 9.8/−26 |
| +20%, 30d | 19.2/−37 | 18.7/−33 | 12.8/−41 | 12.0/−37 |
| +20%, 42d | 17.4/−37 | 17.9/−33 | 14.7/−43 | 13.8/−39 |
| +30%, 42d | 16.3/−37 | 18.1/−32 | 15.0/−45 | 14.4/−41 |
| +15%, 30d | 15.9/−37 | 17.7/−33 | | |
| +20%, 21d, −30% stop | 14.4/−41 | 16.2/−35 | 12.0/−31 | 11.1/−30 |
| +20%, 21d, −20% stop | 15.1/−41 | 15.8/−36 | | |

Playbook stays. Longer holds buy ST return with 7–11 pts deeper drawdown and don't help PIT at 10 positions; stops hurt both; targets are flat within noise.

## Entry filters on the new playbook (RSI<25 in, cash switch, 2026-12-21)

`FILT` = Python expression on the signal day `i` (o/h/l/c arrays, `dd` drop, `ret` day return; `ret` PIT only). CAGR / max DD, +20 / 21d.

| filter | PIT n | PIT N=7 | PIT N=10 | ST N=7 | ST N=10 |
|---|---|---|---|---|---|
| **none (playbook)** | 497 | 17.1/−37 | **18.4/−33** | 12.9/−31 | **11.8/−30** |
| next open > close | 235 | 22.2/−21 | 19.8/−20 | 10.4/−29 | 9.8/−25 |
| next open ≤ close | 262 | 14.8/−37 | 15.1/−32 | 11.8/−27 | 10.1/−29 |
| next open > close +0.5% | | | | 9.3/−31 | 8.7/−29 |
| next open > close −0.5% | | | | 11.0/−36 | 10.0/−29 |
| next open < close +2% | 419 | 15.5/−37 | 16.8/−32 | | |
| next open ≥ close +2% | 78 | 16.7/−18 | 15.1/−18 | | |
| close in top 30% of day range | 310 | 15.4/−29 | 16.2/−25 | | |
| close below top 30% | 187 | 18.7/−30 | 17.6/−27 | | |
| up-day < 8% | 373 | 16.9/−37 | 16.7/−36 | | |
| up-day ≥ 8% | 124 | 15.5/−19 | 14.6/−20 | | |
| drop shallower than −30% | 169 | 14.1/−30 | 13.7/−27 | | |
| drop −30% or deeper | 328 | 19.6/−30 | 18.6/−28 | 11.3/−28 | 10.5/−27 |
| 4% day after an up day | 89 | 15.5/−17 | 14.6/−17 | | |

Playbook stays. The next-open gap-up filter is the PIT winner (22.2/−21) but loses on ST since 1999 (10.4 vs 12.9): a 2017+ artifact. No filter wins on both.

## New entry-signal types (PIT 2017+, new playbook, 2026-12-21)

`NEW` = extra rule as a numpy expression in `scan` (c, rs, dd, ret, C); prio 0. CAGR / max DD, +20 / 21d, cash switch. Playbook: n 497, 17.1/−37 (N=7), 18.4/−33 (N=10).

| new rule | added: n, N=7, N=10 | alone: n, N=7, N=10 |
|---|---|---|
| −30%+ drop, first close back above the 20d average | 2471, 6.2/−54, 13.3/−40 | 1974, 3.8/−49, 8.1/−40 |
| −30%+ drop, RSI crosses back above 30 | 1433, 8.0/−48, 10.9/−41 | 936, 9.3/−45, 12.2/−38 |
| −25%+ drop, 6%+ up day | 2258, 12.5/−55, 11.2/−50 | 1761, 10.2/−51, 13.1/−41 |
| −20 to −40%, 4% day within 10 sessions of RSI < 30 (no divergence) | 1109, 13.2/−51, 14.3/−46 | 612, 12.2/−46, 12.6/−43 |

All lose alone and dilute the playbook when added; ST since 1999 not run. The 2nd-dip divergence is what carries the edge.

## Is the 4% day needed? (new playbook, 2026-12-21)

Up-day threshold for both 2nd-dip rules, RSI<25 in, cash switch. CAGR / max DD.

| up-day | PIT n | PIT N=7 | PIT N=10 | ST N=7 | ST N=10 |
|---|---|---|---|---|---|
| any (≥ 0%) | 1536 | 9.6/−43 | 12.1/−38 | 11.4/−45 | 11.0/−42 |
| 2% | 978 | 14.0/−38 | 14.5/−35 | 11.5/−41 | 12.7/−32 |
| **4% (playbook)** | 497 | 17.1/−37 | **18.4/−33** | 12.9/−31 | **11.8/−30** |

The 4% day is the filter: dropping it triples the trades, halves the mean trade (6.7% to 3.1%) and costs 6 pts a year on PIT with deeper drawdowns.

2% day with a 30-day hold (+20% target): PIT n 978, mean 5.0%, 18.1/−41 (N=7), 16.5/−38 (N=10); ST 12.3/−46, 12.4/−42. 4% day, 30 days: PIT 19.2/−37, 18.7/−33; ST 12.8/−41, 12.0/−37. Longer holds don't rescue the 2% day; drawdowns get deeper.

## Mag 7 alpha (backend/mag7.py, 2026-12-21)

2013–2026, daily, 0.1% cost per turnover. The 7 names are picked with hindsight, so the fair benchmark is holding all 7 equal weight (same bias). CAGR / max DD / Sharpe.

| strategy | 2013–2026 | 2013–2019 | 2020–2026 |
|---|---|---|---|
| QQQ | 19.0/−35/0.93 | 19.2/−23/1.17 | 18.8/−35/0.81 |
| equal weight (benchmark) | 35.9/−49/1.27 | 37.5/−28/1.61 | 34.4/−49/1.09 |
| momentum top 2, 63d | 50.5/−66/1.30 | 49.2/−42/1.51 | 51.8/−66/1.20 |
| momentum top 3, 63d | 40.9/−59/1.24 | 39.7/−31/1.47 | 42.2/−59/1.13 |
| momentum top 2, 126d | 57.1/−49/1.40 | 53.6/−31/1.59 | 60.6/−49/1.31 |
| momentum top 3, 126d | 45.3/−50/1.32 | 44.9/−29/1.60 | 45.7/−50/1.18 |
| momentum top 2, 252d | 55.7/−48/1.36 | 53.0/−40/1.54 | 58.4/−48/1.27 |
| momentum top 3, 252d | 45.3/−45/1.31 | 50.0/−34/1.70 | 40.6/−45/1.08 |
| momentum top 2, 126d, no NVDA | 42.7/−45/1.22 | 41.6/−31/1.40 | 43.8/−45/1.12 |
| momentum top 2, 126d, no TSLA | 44.2/−43/1.33 | 43.1/−33/1.53 | 45.3/−43/1.21 |
| **momentum top 2, 126d, QQQ > 200d else cash** | **53.4/−32/1.51** | 50.1/−26/1.62 | 56.9/−32/1.45 |
| each above its 200d, else cash | 24.9/−34/1.25 | 26.6/−20/1.55 | 23.1/−34/1.05 |
| equal weight + RSI(2)<10 dip tilt | 34.2/−50/1.21 | 36.3/−28/1.56 | 32.1/−50/1.02 |
| equal weight + RSI(2)<20 dip tilt | 32.4/−50/1.16 | 35.4/−29/1.52 | 29.4/−50/0.96 |
| equal weight, 2x names down 15%+ | 37.2/−51/1.27 | 37.3/−29/1.54 | 37.2/−51/1.12 |
| equal weight, 2x names down 25%+ | 37.5/−49/1.28 | 38.4/−29/1.59 | 36.6/−49/1.11 |

Momentum beats dip buying on the Mag 7: top 2 by 6-month return, monthly, holds up in both halves and without NVDA or TSLA. With the QQQ 200d cash switch: best Sharpe, drawdown −32 vs −49. Dip tilts add nothing. On 2026-12-18 QQQ is 1.2% below its 200d (switch says cash); top 2 by 126d: META +27%, MSFT +24%.

### Mag 7 momentum: robustness (2026-12-21)

Top K by L-day return, monthly, QQQ > 200d else cash. CAGR / DD / Sharpe, 2013–2026 | 2013–2019 | 2020–2026.

| L | K=1 | K=2 | K=3 |
|---|---|---|---|
| 21 | 36.9/−60/0.97 | 44.7/−45/1.38 | 37.7/−33/1.37 |
| 63 | 63.6/−54/1.35 | 48.5/−44/1.42 | 38.5/−36/1.35 |
| 126 | 60.7/−49/1.30 | **53.4/−32/1.51** | 41.9/−28/1.45 |
| 189 | 61.8/−57/1.31 | 54.5/−38/1.52 | 41.0/−35/1.41 |
| 252 | 51.1/−53/1.14 | 48.5/−36/1.40 | 39.8/−30/1.39 |

Every cell beats holding all 7 (35.9/−49/1.27) except K=1 on 21d. K=2 at 126–189d is the plateau.

| top 2, 126d, switch: variant | 2013–2026 | 2013–2019 | 2020–2026 |
|---|---|---|---|
| **monthly, 1st trading day** | 53.4/−32/1.51 | 50.1/−26/1.62 | 56.9/−32/1.45 |
| monthly, trading day 6 / 11 / 16 | 52.5/−31 · 54.3/−31 · 50.0/−34 | | |
| weekly | 51.8/−33/1.48 | 46.4/−29/1.54 | 57.3/−33/1.45 |
| quarterly | 44.9/−35/1.35 | 43.3/−30/1.45 | 46.4/−35/1.28 |
| skip the last month (126d to 21d ago) | 45.4/−37/1.35 | 38.8/−37/1.31 | 52.3/−31/1.39 |
| no switch | 57.1/−49/1.40 | 53.6/−31/1.59 | 60.6/−49/1.31 |
| QQQ > 50d / 100d / 150d | 40.4/−30 · 44.2/−33 · 54.6/−29/1.55 | | |
| + a pick with a negative 6-month return held as cash | 51.0/−31/1.47 | 49.0/−26/1.60 | 53.0/−31/1.39 |

Rebalance day doesn't matter (50–54%); 150d and 200d switches tie; skip-month hurts (the latest month carries the signal).

**No hindsight**: each year's top N by prior-year dollar volume ($5B+ revenue; `pit_top`, 2018+; delisted names that yfinance lacks drop out, GOOG and GOOGL both count):

| N | equal weight | top 2, no switch | top 2 + switch | top 3 + switch |
|---|---|---|---|---|
| 10 | 28.6/−48/0.97 | 39.2/−55/0.98 | **36.5/−38/1.04** | 30.8/−34/1.01 |
| 20 | 20.0/−45/0.78 | 42.4/−60/0.98 | 37.4/−43/0.97 | 26.2/−45/0.81 |
| 50 | 16.1/−37/0.76 | 31.8/−51/0.83 | 22.7/−53/0.70 | 21.6/−46/0.71 |

QQQ 2018+: 18.4/−35/0.82. Without hindsight the edge shrinks but holds on the top 10–20 (+8 pts over equal weight, Sharpe 1.04 vs 0.82 for QQQ); on 50 names the switch hurts. Mega caps only.

## Mix: crash-bounce swing trades + Mag 7 momentum as the idle-cash home (backend/mix.py, 2026-12-21)

Swing trades on the playbook rules (+20 / 21d / no stop, ranked, 0.2% cost) take ~1/N slots; idle cash sits in the momentum book (top 2 Mag 7 by 126d, monthly, QQQ > 200d else cash) instead of SPY. 2013–2026, CAGR / DD / Sharpe.

| book | swing trades | CAGR / DD | 2020+ |
|---|---|---|---|
| momentum top 2 + switch alone | 0 | 53.4/−32/1.51 | |
| swing ST list, N=5, idle in QQQ > 200d | 118 | 21.3/−28 | 23.5/−28/1.05 |
| swing ST list, N=5, idle in momentum | 118 | 58.0/−33 | 62.6/−33/1.52 |
| swing ST list, N=10, idle in QQQ > 200d | 152 | 20.7/−29 | 24.3/−29/1.15 |
| **swing ST list, N=10, idle in momentum** | 152 | **59.1/−34** | 65.3/−34/1.58 |
| 50/50 swing ST N=10 (idle QQQ) + momentum | | 37.1/−29/1.52 | |
| swing Mag 7 only, N=5, idle in momentum | 32 | 54.0/−32 | 58.5/−32/1.46 |
| swing Mag 7 only, N=10, idle in momentum | 32 | 53.7/−31 | 57.7/−31/1.46 |
| 50/50 swing Mag 7 only N=10 (idle QQQ) + momentum | | 34.0/−26/1.43 | |

Swing trades on the full list add ~6 pts a year on top of the momentum book at about the same drawdown; swing trades on the Mag 7 alone are too rare (32 in 14 years) to matter. Both the Mag 7 and the ST list are chosen with hindsight.

## Biotech (DNA and peers; backend/biotech.py, 2026-12-21)

50 biotech names picked today (survivors only, so optimistic), 2016+, vs XBI.

Crash-bounce trades (+20 / 21d / no stop): 2nd dip < 35: n 167, mean 3.0%, win 56%, worst −62%; 2nd dip < 30: n 47, −1.0%, worst −73%; RSI first < 25: n 232, 3.4%, worst −68%. DNA: 4 trades (−1%, +20%, −28%, −16%). Portfolio, idle in XBI above its 200d: N=10 all rules 6.9/−54, N=7 4.9/−58.

Momentum, monthly (CAGR / DD / Sharpe): XBI 7.9/−64/0.40; equal weight 25.6/−50/0.85 (survivor list); top 2 by 126d 21.1/−81; top 2 by 252d + XBI switch 39.7/−73; top 5 by 126d 50.2/−57/1.03, + switch 36.4/−52; top 5 by 252d 26.0/−59.

Neither technique works on biotech: crash-bounce trades average 3% with −60 to −70% worst cases (binary trial and financing risk; the mega-cap edge is 6.7%), and momentum flips from 21% to 50% with the lookback and holding count, with −50 to −80% drawdowns.

## Vol-scaled up-day (is 4% right for every stock's beta?)

Tested volatility rather than beta vs SPY: the confirming up-day must beat k x the stock's 60-day daily std (`VOLK=k`), alone or as a floor on top of 4%. ALL25=1, ranked, 0.2% cost.

| up-day rule | PIT n | PIT N=7 | PIT N=10 | ST N=7 | ST N=10 |
|---|---|---|---|---|---|
| 4% (old) | 497 | 17.1% / -37% | 18.4% / -33% | 12.9% / -31% | 11.8% / -30% |
| k x std only, k=2 | | | 20.6% / -33% | | 10.8% |
| max(4%, 1.5 x std) | 456 | 18.5% / -37% | 19.4% / -33% | 13.0% / -30% | 11.9% / -26% |
| max(4%, 2 x std) | | | 19.7% | | 10.3% |
| max(4%, 2.5 x std) | | | 18.7% | | 9.8% |

Pure k x std wins PIT only. max(4%, 1.5 x std) wins or ties on both samples (ST drawdown -30% to -26%): **adopted as the scan default**. A gain this modest may be noise.

## Rolling Beta Drift Monitor [Pineify] (backend/beta_drift.py, 2026-12-21)

Python port, default inputs (60-bar beta vs SPY, 80-bar drift history, Z 2.0/1.2, correlation floor 0.35, residual Z 1.5/0.7), daily, ST list 2010+. Bought at the next close, held 21 days.

State entries (n, mean, win, excess vs SPY): BETA UP 2178, 1.2%, 57%, 0.0%; BETA DOWN 2083, 1.0%, 59%, +0.1%; DECOUPLING 494, 0.8%, 55%, +0.3%; STABLE 4433, 1.4%, 58%, +0.2%; all days 1.5%, 59%, +0.3%. Excess after BETA UP / BETA DOWN / DECOUPLING entries is positive 2010-17 (0.2% / 0.5% / 1.0%) and negative 2018+ (−0.1% / −0.2% / −0.1%). Beta change over the hold after BETA UP: −0.016 (drift does not persist, slight reversion).

While in state, next-day excess vs SPY annualized: BETA UP −0.4%, BETA DOWN 4.2%, DECOUPLING 4.7%, STABLE 4.3%. DECOUPLING is sticky (494 entries, 45,905 days in state).

No edge: every state entry does as well as or worse than a random day. It describes the stock's relationship to SPY; it does not predict returns.

### Beta drift inside existing books (backend/beta_drift_combo.py)

Mag 7 momentum (top 2 by 126d + QQQ switch, 2013+, CAGR / DD / Sharpe): base 53.4/−32/1.51. Skip names at rebalance: DECOUPLING 39.5/−31/1.30, BETA DOWN 47.3/−36/1.39, both 33.1/−39/1.14, only BETA UP 24.7/−46/0.86. Drop a held name to cash on the day its state turns: DECOUPLING 35.6/−28, BETA DOWN 47.7/−32, both 30.6/−30. Every filter costs return; the small drawdown cuts come from sitting in cash.

Crash-bounce trades (ST list 2013+, +20 / 21d / no stop, n 256): base 8.0%; for trades still open at day 21: hold to 42d 11.5%, hold to 63d 13.6%; stay while BETA UP 8.4%, stay while not BETA DOWN/DECOUPLING (max 42d) 10.5%, (max 63d) 11.9%. The state exits lose to simply holding longer. By state on the signal day: STABLE 137, 8.7%; BETA DOWN 26, 9.4%; DECOUPLING 52, 6.8%; BETA UP 41, 6.4% (small samples).

No use as a hold or combined filter either. The finding is that open bounce trades do better held 42-63 days than 21.

## Where the drawdowns come from (`DDLOG=1 GRID=1 ALL25=1 python swing_portfolio.py`)

ST list, N=10, max(4%, 1.5 x std) up-day, idle in SPY above its 200d. Worst episodes vs SPY peak to trough:

| book DD | peak | trough | recovered | SPY |
|---|---|---|---|---|
| -26% | 2020-02-19 | 2020-03-23 | 2020-08-03 | -34% |
| -26% | 2002-01-04 | 2002-10-09 | 2003-05-30 | -33% |
| -23% | 2011-07-22 | 2011-12-28 | 2013-08-01 | -6% |
| -23% | 2007-07-19 | 2008-07-15 | 2008-09-19 | -20% |
| -19% | 2000-04-04 | 2000-10-17 | 2001-10-03 | -10% |
| -18% | 2010-04-23 | 2010-07-06 | 2011-02-14 | -15% |

Mostly market selloffs: buying crashed names while the market keeps falling. 2011 (SPY -6%, book -23%, two years to recover) and 2000 are stock-specific: crash buys that kept falling.

### Mix + beta drift + longer holds (backend/mix_beta.py)

4% day swing trades (ST list, +20% target, no stop, ranked, 0.2% cost) with idle cash in the Mag 7 momentum book, 2013+ (CAGR / DD / Sharpe). Momentum alone 53.4/−32/1.51.

| hold | entries | N=5 | N=10 |
|---|---|---|---|
| 21d | all | 58.1/−33/1.58 | 59.1/−34/1.62 |
| 21d | skip BETA UP + DECOUPLING | 58.2/−39/1.58 | 57.7/−36/1.58 |
| 21d | only STABLE | 57.2/−36/1.57 | 57.4/−34/1.58 |
| 42d | all | 62.8/−33/1.70 | 61.5/−34/1.68 |
| 42d | skip BETA UP + DECOUPLING | 62.2/−39/1.67 | 58.8/−36/1.62 |
| 42d | only STABLE | 59.5/−36/1.63 | 58.4/−34/1.61 |
| 63d | all | 58.0/−34/1.62 | 59.4/−34/1.65 |

Beta drift filters cut trades and deepen drawdowns; no gain. A 42-day hold beats 21 (62.8 vs 58.1 at N=5, same −33% drawdown) and 63 days; 2020+ 67.0/−33.

## 2021+ and a market filter (`START=2021 MKT=m GRID=1 ALL25=1`)

`START` keeps entries from that date on; `MKT` sizes entries made with SPY below its 200d (0 skips them). CAGR / max DD, ranked, 0.2% cost.

| window | MKT | PIT n | PIT N=7 | PIT N=10 | ST N=7 | ST N=10 |
|---|---|---|---|---|---|---|
| 1999+ | 1 (playbook) | 456 | 18.5% / -37% | 19.4% / -33% | 13.0% / -30% | 11.9% / -26% |
| 1999+ | 0.5 | 456 | 15.9% / -30% | 15.8% / -27% | 10.3% / -24% | 9.6% / -23% |
| 1999+ | 0 (skip) | 153 | 13.1% / -24% | 12.1% / -22% | 7.5% / -25% | 7.3% / -25% |
| 2021+ | 1 (playbook) | 259 | 22.3% / -21% | 21.6% / -16% | 17.7% / -17% | 16.4% / -16% |
| 2021+ | 0.5 | 259 | 19.0% / -17% | 17.5% / -16% | 15.1% / -15% | 14.2% / -15% |
| 2021+ | 0 (skip) | 117 | 15.6% / -21% | 13.3% / -22% | 12.5% / -21% | 11.9% / -20% |

SPY 2021+: 13.7% / -24%. 2021+ worst book drawdowns (ST N=10): -16% 2022 bear (SPY -20%), -10% April 2025 (SPY -16%), -9% August 2024. The market filter costs 3-8 points of CAGR for little drawdown relief, and skipping makes the 2021+ drawdown worse (the best entries come below the 200d): **no market filter**.

Momentum book without the QQQ 200d switch (always in the top 2), 21d swing trades, 2013+: momentum alone 57.3/−49/1.40 vs 53.4/−32/1.51; mix N=5 60.4/−49/1.52 vs 58.3/−33/1.59; 2022 −40% vs −17%. Always in adds ~2 pts a year for a 16 pt deeper drawdown.

### Cutting the mix's drawdown (backend/mix_dd.py)

21d swing trades, N=5, idle cash in the momentum book; 2013+ | 2013-19 | 2020+ (CAGR / DD).

| momentum switch | swing | 2013+ | 2013-19 | 2020+ |
|---|---|---|---|---|
| QQQ > 200d, top 2 (base) | no stop | 58.3/−33 | 52.9/−26 | 64.0/−33 |
| same | stop −25 / −15 / −10% | 57.4/−33, 55.9/−38, 57.0/−40 | 52.8, 52.6, 53.7 | 62.1, 59.4, 60.5 |
| QQQ > 200d, top 3 | no stop | 47.5/−32 | 43.6/−20 | 51.6/−32 |
| out at 3% below 200d | no stop | 57.7/−37 | 56.1/−26 | 59.4/−37 |
| out at 5% below 200d | no stop | 56.8/−40 | 53.9/−26 | 59.8/−40 |
| half invested below 200d | no stop | 59.7/−40 | 55.0/−26 | 64.6/−40 |
| always in | no stop | 60.4/−49 | 56.9/−26 | 64.1/−49 |

Nothing cuts the −33% without giving up return. Swing stops deepen the drawdown (sold near the low, back into the momentum book); top 3 trims 1 pt of drawdown for 11 pts of return; looser QQQ exits add drawdown. The base (QQQ > 200d, top 2, no stop) stays.

## Improving momentum without hindsight (`python mom_pit.py`)

Each year's top N by prior-year dollar volume (DB, 2018+), monthly, QQQ switch, 0.1% cost. CAGR / DD / Sharpe, 2018+ | 2021+.

| variant | N=10 | N=20 |
|---|---|---|
| top 2 by 126d, QQQ > 200d (base) | 36.5 / -38 / 1.04 \| 25.2 / -38 | 37.3 / -43 / 0.97 \| 19.6 / -43 |
| top 3 by 126d | 30.8 / -34 \| 26.2 / -33 | 26.2 / -45 \| 17.4 |
| top 2 by 63d | 44.8 / -43 \| 37.4 | 27.5 / -54 \| 20.8 |
| top 2 by 189d | 30.7 / -51 \| 18.8 | 34.1 / -56 \| 19.7 |
| top 2 by 252d | 40.1 / -37 \| 40.7 / -34 | 24.2 / -57 \| 14.7 |
| top 2 by blended 63/126/252d rank | 38.3 / -35 \| 32.4 | 31.0 / -51 \| 18.7 |
| inverse-vol weights | 30.2 / -35 \| 22.5 | 36.3 / -42 \| 22.8 |
| rank by 126d return / vol | 32.7 / -36 \| 22.2 | 24.6 / -47 \| 14.6 |
| only picks up over 126d | 34.9 / -38 \| 23.2 | 37.5 / -43 \| 19.9 |
| **QQQ > 150d switch** | **39.9 / -35 / 1.12 \| 30.3 / -35** | **37.4 / -40 / 0.98 \| 21.6 / -40** |
| QQQ 2018+ | 18.3 / -35 \| 14.4 / -35 | |

Lookback and weighting changes flip sign between N=10 and N=20: noise. The 150d switch is the only change that helps on the Mag 7 (54.6 / -29 vs 53.4 / -32), PIT N=10 and PIT N=20, and drawdown is lower in all three: **adopt QQQ > 150d as the momentum switch**.

### Only the rebounds that work: market gates vs stock confirmation (backend/mix_gate.py)

21d 4% day swing trades, mix N=5 with idle cash in the momentum book. Trades: n, mean, win, worst 2013-19 | 2020+; mix CAGR / DD 2013+ | 2013-19 | 2020+.

| gate on the signal day | trades 2013-19 | trades 2020+ | mix 2013+ | 2013-19 | 2020+ |
|---|---|---|---|---|---|
| none (base) | 47, 4.7%, 68% | 195, 8.4%, 79% | 58.3/−33 | 52.9/−26 | 64.0/−33 |
| QQQ > 10d avg | 17, 3.3% | 92, 7.4% | 57.0/−32 | 50.8 | 63.6 |
| QQQ > 20d avg | 7, 4.0% | 32, 4.9% | 52.8/−32 | 50.3 | 55.3 |
| QQQ 5d return > 0 | 18, 4.0% | 84, 6.7% | 55.0/−34 | 50.7 | 59.5 |
| QQQ > 200d | 13, 6.1% | 41, 4.6% | 54.9/−33 | 50.4 | 59.6 |
| VIX < 10d avg | 22, 5.0% | 89, 7.2% | 55.3/−33 | 51.1 | 59.6 |
| VIX 15% off 20d high | 33, 5.2% | 119, 8.7% | 56.5/−34 | 51.9 | 61.2 |
| wait ≤ 2d: close > signal close | 36, 5.6% | 112, 7.9% | 60.3/−33 | 56.1 | 64.7 |
| wait ≤ 3d: close > signal close | 38, 5.8%, 76% | 128, 7.5%, 80% | 60.6/−30 | 56.1/−26 | 65.3/−30 |
| wait ≤ 4d: close > signal close | 39, 5.6% | 131, 7.7% | 61.0/−30 | 56.2/−26 | 65.9/−30 |
| wait ≤ 3d: close > signal high | 35, 5.6% | 104, 6.9% | 59.7/−30 | 55.4 | 64.1 |
| wait ≤ 5d: close > signal high | 38, 5.2% | 119, 7.0% | 59.4/−30 | 54.6 | 64.3 |

Market gates all lose: the 4% day signal fires while the market is still weak, and waiting for QQQ or VIX to turn drops the best trades. Waiting for the stock itself to confirm wins in both periods, and every wait of 2-5 sessions beats the base (a plateau, not one lucky setting). Rule: after the 4% day, buy at the next open after the first close above the 4% day's close within 3 sessions; no confirmation, no trade. 60.6/−30 vs 58.3/−33.

### Buying during the 4% day at +2% / +3% (backend/mix_intraday.py)

Limit at prior close x 1.02 / 1.03 on a day after a WATCH (or the open if it gaps above); +20% / 21d / no stop; mix N=5, idle cash in the momentum book. Trades (4% day rules) n, mean, win 2013-19 | 2020+; mix CAGR / DD 2013+ | 2013-19 | 2020+.

| entry | trades 2013-19 | 2020+ | mix 2013+ | 2013-19 | 2020+ |
|---|---|---|---|---|---|
| next open after the 4% close (base) | 42, 4.9%, 71% | 166, 8.3%, 81% | 58.3/−33 | 52.9/−26 | 64.0/−33 |
| at the 4% day close (15:50) | 37, 6.3%, 74% | 145, 4.2%, 68% | 57.5/−33 | 53.8/−26 | 61.4/−33 |
| +2% intraday, hindsight: only days that closed 4% | 37, 6.8%, 81% | 142, 10.2%, 87% | 63.2/−31 | 57.2/−26 | 69.4/−31 |
| +3% intraday, hindsight | 37, 6.2%, 78% | 142, 9.9%, 84% | 62.0/−31 | 56.4/−26 | 67.8/−31 |
| +2% intraday, every WATCH day, held 21d | 456, 4.0% | 1002, 4.1%, worst −56% | 48.3/−51 | 50.2/−25 | 46.4/−51 |
| +3% intraday, every WATCH day, held 21d | 251, 4.5% | 622, 5.0%, worst −47% | 50.3/−47 | 51.2/−26 | 49.4/−47 |
| +2%, sold at the close if no 4% signal | | | 51.7/−32 | 47.9/−27 | 55.6/−32 |
| +3%, sold at the close if no 4% signal | | | 54.1/−33 | 48.6/−28 | 59.8/−33 |

The +2-3% fill is worth ~5 pts a year on the days that do close +4%, but intraday you can't tell those from the false starts: +2% touches without a 4% signal are 92 a year (+3%: 50) vs ~13 real signals, mean −0.2% / −0.4% each sold the same close (−0.4% / −0.6% after cost), and held 21 days they are ordinary trades with deep losers. Net, buying at +2-3% loses to waiting for the close. Untested: an intraday rule that separates the two (time of day, volume by the hour; needs intraday bars).

## Intraday momentum check (backend/mix_momentum.py)

Can 5-min bars tell a real 4% day from a false start? WATCH days (2nd dip set up, 2017+, Polygon 5-min bars, 2,056 days touching +1%).
Buy at the first 5-min bar >= +x% that passes the check (above session VWAP, volume pace vs the 20d average, QQQ up, not before a time);
keep 21d (+20%, no stop) if the day closes >= +3%, else sell at the close. Mix N=5, idle cash in the momentum book, 0.2% cost.

| entry | buys/yr | kept | same-day mean | kept mean | mix 2017+ | 2017-19 | 2020+ |
|---|---|---|---|---|---|---|---|
| next open after the 4% close (base) | ~13 | all | | | 59.9/−33 | 50.7/−18 | 64.0/−33 |
| +1%, no check | 188 | 23% | −0.78% | 6.4% | 42.7/−44 | 40.1/−24 | 43.8/−44 |
| +1% VWAP + pace 1.5x | 118 | 32% | −1.04% | 6.2% | 47.0/−44 | 40.8/−26 | 49.7/−44 |
| +1% VWAP + pace 2x | 87 | 36% | −1.19% | 6.6% | 50.1/−37 | | |
| +1% VWAP + pace 1.5x from 10:00 | 81 | 40% | −1.22% | 5.8% | 49.7/−43 | | |
| +2% VWAP + pace 1.5x | 66 | 52% | −1.78% | 6.0% | 49.6/−46 | | |
| +2% VWAP + pace 1.5x from 10:00 | 55 | 55% | −1.77% | 5.6% | 50.3/−45 | 44.2/−25 | 53.0/−45 |
| +2% VWAP + pace 1.5x from 14:00 | 16 | 76% | −0.94% | 2.6% | 51.8/−48 | 42.0/−25 | 56.2/−48 |

No check works. Volume pace (and VWAP + pace) is the only one that raises the share of days that go on to close +3%
(23% -> 36-40% at +1%, 40% -> 57% at +2%), but the days it lets through and then fade cost more (−1 to −2% each), and they still
outnumber the real signals 3-5 to 1. QQQ up and above-VWAP add nothing. Waiting to 14:00 leaves too little of the move (kept mean 2.6%).
Every variant loses to the base in both periods, and drawdown is deeper (−37 to −48 vs −33). Keep buying at the next open after
the 4% close (or the ≤3-session confirm from mix_gate.py). Caveats: 2017+ only, hindsight ST list; the scalp's +2% exit
(mix_intraday.scalp) is optimistic on daily bars and also lost.

Same-day stop after the intraday buy (stopped = sold that day, no keep). Fills at the stop level are optimistic (no slippage).

| entry | stop | kept | same-day mean | mix 2017+ | 2017-19 | 2020+ |
|---|---|---|---|---|---|---|
| +1% VWAP + pace 2x | none | 36% | −1.19% | 50.1/−37 | | |
| +1% VWAP + pace 2x | −0.5% | 12% | −0.56% | 54.1/−36 | 44.3/−16 | 58.5/−36 |
| +1% VWAP + pace 2x | −1% | 21% | −0.81% | 52.1/−37 | 41.7/−24 | 56.9/−37 |
| +1% VWAP + pace 2x | −2% | 26% | −1.11% | 51.5/−37 | 40.5/−25 | 56.4/−37 |
| +1% VWAP + pace 2x | 5-min close < VWAP | 7% | −0.55% | 51.7/−36 | 38.2/−33 | 57.9 |
| +2% no check | 5-min close < VWAP | 14% | −0.66% | 49.8/−51 | 47.1/−24 | 51.0/−51 |

A tight stop halves the cost of a fade but also shakes out most of the real 4% days (kept 36% -> 12%). Best case (−0.5%) still
trails the next-open entry by ~5-6 pts in both periods.

## RSI < 35, then MACD green (backend/mix_macd.py)

RSI < 35, then MACD (12/26/9) crosses its signal within 5 sessions, with a +4% day in the last 4. Next open, +20% / 21d / no stop,
mix N=5 with idle cash in the momentum book, ST list 2013+.

| rule | trades/yr | mean | win | mix 2013+ | 2013-19 | 2020+ |
|---|---|---|---|---|---|---|
| 4% day playbook (base) | 17 | 7.7% | 77% | 58.3/−33 | 52.9/−26 | 64.0/−33 |
| RSI<35 + MACD green + 4% day, any drop | 32 | 3.4% | 61% | 54.6/−33 | 48.4/−26 | 61.1/−33 |
| same, drop −10% or more | 30 | 3.5% | 61% | 56.1/−33 | 49.2/−26 | 63.4/−33 |
| same, drop −20% or more | 23 | 4.2% | 62% | 55.8/−33 | 52.9/−27 | 58.7/−33 |
| same, RSI<30, drop −20% | 12 | 3.9% | 61% | 51.9/−34 | 50.5/−26 | 53.3/−34 |
| same without the 4% day, drop −20% | 71 | 3.0% | 62% | 47.5/−35 | 37.2/−31 | 58.7/−35 |

Loses to the playbook in both periods; per trade it earns about half (3-4% vs 7.7%, win 61% vs 77%). The 2nd-dip divergence is
what the MACD cross doesn't capture. The 4% day is doing the work: without it the rule fires 71 times a year at 3.0%.

6-session windows (MACD green within 6 sessions of RSI < 35, a +4% day in the last 6):

| windows (MACD / 4% day), drop −20% | trades/yr | mean | mix 2013+ | 2013-19 | 2020+ |
|---|---|---|---|---|---|
| 5 / 4 | 23 | 4.2% | 55.8/−33 | 52.9/−27 | 58.7/−33 |
| 6 / 6 | 27 | 4.1% | 60.0/−31 | 53.8/−27 | 66.5/−31 |
| 6 / 8 | 28 | 4.2% | 59.9/−31 | 53.9/−27 | 66.1/−31 |
| 8 / 6 | 29 | 4.4% | 60.2/−31 | 54.4/−27 | 66.3/−31 |
| 8 / 8 | 32 | 4.5% | 59.3/−33 | 54.6/−27 | 64.2/−33 |
| 6 / 6, any drop | 38 | 3.5% | 58.5/−30 | 48.9/−26 | 68.8/−30 |
| 6 / 6, drop −10% | 37 | 3.6% | 59.8/−30 | 49.2/−26 | 71.3/−30 |
| playbook + 6 / 6 −20%, N=5 | | | 57.6/−33 | 53.1/−26 | 62.4/−33 |

With windows of 6+ sessions and the −20% drop it edges the playbook in both periods (60/−31 vs 58.3/−33; 2013-19 +1 pt,
2020+ +2 pts), stable across 6-8 sessions. Small: within noise of one rule choice. Any drop / −10% win 2020+ only. Adding it
on top of the playbook doesn't help (the slots are already full).

Mix with the 150d switch (`python mix.py`): momentum alone 54.5 / -29 / 1.55 (was 53.4 / -32 / 1.51); swing ST N=10 with idle cash in momentum 59.2 / -34 / 1.60, 2020+ 65.1 / -34 (was 59.1 / -34 / 1.58). Same result for the mix; the swing trades are what set the -34%.

## Moving-average switches: EMA crossovers vs simple averages (`SW=ema50/100` etc.)

`SW` sets the market switch: `sma150` = close over its 150d simple average, `ema50/100` = 50d EMA over 100d EMA. Crash-bounce: switch on SPY for idle cash (default sma200). Momentum and mix: switch on QQQ (default sma150). CAGR / DD.

| switch | Mag 7 mom | mom PIT 10 | mom PIT 20 | mix ST N=10 | CB ST N=10 | CB PIT N=10 | CB PIT 2021+ N=10 |
|---|---|---|---|---|---|---|---|
| sma150 | **54.5 / -29** | **39.9 / -35** | 37.4 / -40 | **59.2 / -34** | 11.4 / -27 | 18.6 / -33 | 22.9 / -17 |
| sma200 | 53.4 / -32 | 36.5 / -38 | 37.3 / -43 | 58.5 / -34 | 11.9 / -26 | 19.4 / -33 | 21.6 / -16 |
| ema25/50 | 45.0 / -33 | 24.2 / -38 | 26.5 / -48 | 50.2 / -32 | 11.9 / -29 | 19.7 / -28 | 21.0 / -18 |
| ema50/100 | 47.4 / -48 | 29.1 / -48 | 30.1 / -51 | 54.2 / -38 | **13.1 / -27** | **19.6 / -34** | **23.6 / -15** |
| ema100/200 | 50.4 / -48 | 37.4 / -48 | 40.8 / -51 | 53.7 / -44 | 12.1 / -30 | 17.4 / -35 | 21.2 / -20 |
| ema50/200 | 51.7 / -48 | 37.2 / -48 | 43.3 / -51 | 56.4 / -38 | 12.7 / -30 | 17.3 / -35 | 20.7 / -17 |

Momentum and mix: every EMA cross is worse; the slow crosses flip late and hold through -48%. Keep sma150.
Crash-bounce idle cash: EMA 50/100 beats sma200 on all three samples (+1.2, +0.2, +2.0 CAGR, DD within 1 point). The switch only moves the idle SPY cash, so the gain is small and possibly noise. Candidate, not adopted.
Wheel (put gate): every switch loses, see engine/RESEARCH_LOG.md 2026-12-21.

### Buying the MACD rule at 15:50 instead of the next open

Signal day close as the 15:50 proxy: 58.5/−33 (2013-19 51.6/−26, 2020-23 91.5/−33, 2024+ 36.4/−30) vs next open 60.0/−31
(53.8/−27, 91.5/−31, 37.9/−31). Per trade 3.9% vs 4.1%: on these signals the next open is on average cheaper than the close.
(Playbook, earlier: 57.5/−33 at the 4% day close vs 58.3/−33 next open.)

## The mix without hindsight (`python mix_pit.py`, 2018+)

Swing signals on each year's point-in-time top 100 (DB candles, delisted names included), idle cash in a momentum book
(top 2 by 126d, monthly, QQQ > 150d) on each year's point-in-time top 10 / 20 / 50. CAGR / DD, 2018+ | 2018-19 | 2020-23 | 2024+.

Swing trades on the PIT 100: playbook 51/yr, q10/50/90 −9/8/20%, ≥ +20% 28%, ≤ −15% 5%;
MACD 6/6 −20% 88/yr, −14/4/20%, 22%, 8%.

| book | alone | + playbook N=5 | + playbook N=10 | + MACD N=10 |
|---|---|---|---|---|
| SPY / QQQ buy & hold | 13.6/−34, 18.5/−35 | | | |
| Mag 7 (hindsight) | 53.3/−29 (88.1 2020-23, 23.5 2024+) | 58.5/−47 | 62.4/−41 | 54.2/−36 |
| PIT top 10 | 39.9/−35 \| 23.9 \| 64.5 \| 22.0 | 47.1/−49 \| 35.8 \| 51.7 \| 49.0 | 49.0/−42 \| 33.4 \| 68.3 \| 36.3 | 40.0/−43 \| 30.7 \| 56.3 \| 26.4 |
| PIT top 20 | 37.4/−40 \| 26.5 \| 48.7 \| 30.5 | 44.6/−50 \| 38.0 \| 39.4 \| 56.9 | 47.7/−45 \| 37.4 \| 53.7 \| 46.8 | 37.8/−41 \| 36.9 \| 47.2 \| 26.8 |
| PIT top 50 | 21.9/−58 \| 20.5 \| 57.6 \| −13.1 | 29.3/−50 | 30.9/−46 \| 30.0 \| 58.4 \| 1.7 | 26.2/−48 |

The Mag 7 list adds ~14 pts a year to the book (53 vs 37-40 on PIT 10/20); top 50 is too diluted and lost 13% a year since 2024.
The 4% day playbook survives without hindsight: +7 to +10 pts on the PIT 10/20 book in every period except 2020-23 at N=5,
at the cost of a deeper DD (−42 to −50 vs −35 to −40). The MACD 6/6 −20% rule does not: on the PIT 100 it adds ~0 to the
book and loses to the playbook everywhere (fatter left tail: 8% of trades ≤ −15%); both rules together are worse than the
playbook alone. Realistic no-hindsight mix: PIT top 10 or 20 book + playbook N=10, ~48/−42 to −45 since 2018, vs QQQ 18.5/−35.
Momentum names come from yfinance (6 delisted tickers missing: FB_OLD, RAD, VIAC, CHK, AGN, X).

## Avoiding bad trades (bad_trades.py, bad_filter.py)

Playbook on the point-in-time top 100, 2017+ (464 trades). bad = ≤ −10%, big = ≥ +20% (target). Features at the signal close,
split into quintiles with edges from 2017-23, checked on 2024+ (bad%/big% per quintile, low → high):

| feature | 2017-23 | 2024+ |
|---|---|---|
| drop from 252d high | 15/42 18/25 7/33 4/29 3/16 | 0/72 9/23 22/11 8/12 6/6 |
| RSI | 19/33 14/38 6/32 3/23 5/19 | 5/50 20/33 7/13 5/9 12/15 |
| signal-day return z | 16/40 16/25 8/17 5/33 0/32 | 5/59 5/29 25/5 20/10 0/11 |
| ATR 20d | 10/11 8/11 8/29 14/37 7/58 | 13/9 7/11 4/24 8/58 17/50 |
| SPY drawdown | 1/58 5/37 7/23 17/13 16/14 | – 0/100 0/100 5/21 13/21 |
| SPY 5d return | 4/52 7/35 6/20 16/15 14/23 | 0/86 0/67 0/20 22/8 10/40 |
| signals the same day | 22/17 7/33 5/29 0/31 1/47 | 15/32 11/11 0/50 – 0/8 |

Stock features (drop, RSI, z, gaps, MA50, r21/r63, volume, CLV) flip between periods: the deep-drop bucket holds both the
biggest wins and the bad trades. Only market context is stable: bad trades come when SPY is calm/up (a lone stock crash),
not when the market sells off. By period, SPY 5d ≤ 0: bad 13→9% / 8→7% / 9→4% (2017-19 / 2020-23 / 2024+), big kept or up.

In the no-hindsight mix (playbook N=10, idle cash in the PIT book, 2018+ | 2018-19 | 2020-23 | 2024+):

| filter | trades 17-23 / 24+ | bad | PIT10 | PIT20 |
|---|---|---|---|---|
| none | 364 / 100 | 9% / 9% | 49.0/−42 \| 33.4 \| 68.3 \| 36.3/−35 | 47.7/−45 \| 37.4 \| 53.7 \| 46.8/−32 |
| SPY 5d ≤ −1.2% | 217 / 54 | 6% / 0% | 49.0/−42 \| 32.6 \| 68.1 \| 37.1/−34 | 47.6/−44 \| 34.2 \| 52.5 \| 50.5/−31 |
| SPY 5d ≤ −0.5% | 240 / 61 | 7% / 5% | 48.3/−42 | 47.1/−44 \| … \| 49.8/−31 |
| SPY 5d ≤ 0 | 248 / 71 | 7% / 4% | 48.1/−42 | 45.8/−44 |
| ≥ 2 signals that day | 245 / 53 | 3% / 4% | 51.3/−40 \| 33.8 \| 82.1 \| 28.1/−35 | 49.8/−43 \| 39.0 \| 65.7 \| 37.6/−32 |
| SPY 5d ≤ 0 and ≥ 2 signals | 181 / 49 | 3% / 4% | 48.7/−36 | 46.1/−39 |
| SPY below 200d | 259 / 37 | 6% / 3% | 49.6/−40 \| … \| 27.0/−36 | 46.9/−43 |
| SPY ≥ 10% off high | 222 / 4 | 5% / 0% | 48.5/−40 | 46.3/−43 |

Bad trades can be avoided: SPY 5d ≤ −1.2% (skip signals when the market is not down the past week) cuts bad trades 9% → 6% / 0%
and lifts 2024+ (+1 / +4 pts) with 40% fewer trades, same CAGR overall; 2018-19 loses 1-3 pts. "≥ 2 signals that day" cuts
bad trades most (3-4%) and wins 2020-23 big, but loses 8-9 pts in 2024+ (it is a crash-day filter: 2024+ has few). None
raises the mix overall: skipped slots go to the book, which earns about what an average trade does. Pick: SPY 5d ≤ −1.2%
when fewer, cleaner trades matter (less turnover, smaller 2024+ DD); unfiltered otherwise.
## Blending the books (2020-03 to 2026-12, `backend/blend_books.py`)

Daily equity of the final QQQ wheel (`engine/experiments/wheel_equity.py`), crash-bounce PIT N=10 (`EQ=` knob) and no-hindsight momentum PIT top 10 (QQQ 150d switch, `mom_pit.py EQ=`). Daily return correlation: wheel–crash-bounce 0.55, wheel–momentum 0.39, crash-bounce–momentum 0.35.

| book | CAGR | DD | Sharpe | worst month | worst year | 2020-23 CAGR/DD | 2024+ CAGR/DD |
|---|---|---|---|---|---|---|---|
| wheel | 31.3% | -10% | 1.83 | -5% | +13% | 33.2 / -9 | 28.9 / -10 |
| crash-bounce | 22.2% | -21% | 1.04 | -8% | +2% | 20.2 / -21 | 24.8 / -11 |
| momentum | 39.9% | -35% | 1.09 | -19% | -20% | 55.4 / -25 | 22.0 / -35 |
| QQQ | 19.0% | -35% | 0.82 | -14% | -33% | 18.9 / -35 | 19.2 / -23 |
| momentum, vol target 20% | 23.7% | -19% | 1.11 | -14% | -9% | 27.7 / -17 | 18.8 / -19 |
| momentum, own-curve filter 50d | 21.7% | -35% | 0.80 | -19% | -13% | 33.3 / -28 | 8.2 / -35 |
| 1/3 each, monthly | 32.6% | -18% | 1.53 | -7% | +3% | 37.1 / -15 | 26.9 / -18 |
| 50 wheel / 25 / 25, monthly | 32.4% | -15% | 1.68 | -6% | +8% | 36.3 / -12 | 27.6 / -15 |
| **60 wheel / 20 / 20, monthly** | **32.3%** | **-14%** | **1.75** | -6% | +12% | 35.7 / -11 | 27.9 / -14 |
| 50/25/25 momentum vol-targeted 20%, monthly | 27.7% | -12% | 1.75 | -5% | +11% | 29.1 / -12 | 25.9 / -11 |

Tails (no average verdict): CAGR with the 5 best months removed is wheel 20.5%, momentum 16.1%, 60/20/20 20.4%, 1/3 each 19.7%. 60/20/20 does not depend on a few big months more than the wheel alone does. Worst 3 months: momentum -19/-19/-15, 60/20/20 -6/-5/-5. Both halves (2020-23, 2024+) hold: 60/20/20 beats the wheel's CAGR in 2020-23 and trails it by 1 pt in 2024+, with -11/-14 DD against the momentum book's -25/-35.

Momentum's -35% (2024-12 to 2025-05, QQQ only -5% at the trough) came from the momentum names falling much more than the index, not from a market crash, so the QQQ switch could not catch it. The own-curve filter (cash when the book is below its 50d average) whipsaws and keeps the whole -35%: refuted. Vol targeting does cut it (-19%), but it costs 16 pts of CAGR on its own and 4.6 pts inside the blend.

**Pick: 60 wheel / 20 crash-bounce / 20 momentum, rebalanced monthly.** It keeps the wheel's CAGR, adds 1 pt, cuts drawdown from -35% (momentum) / -21% (crash-bounce) to -14%, and its worst year is +12%. Caveats: the wheel is short QQQ puts, so the wheel and both stock books lose together in a fast crash (2020-03 is the start of the window, so no full crash is tested). The blend is sized on one account: the wheel needs its own margin/cash, so check that at 60% of 600k CAD it still fits the contract count.

### Weight grid, picked on 2020-23, judged on 2024+ (`env WGRID=1 python blend_books.py`)

Wheel 40-95% in 5% steps, crash-bounce 0 up to the rest, momentum gets the remainder (raw, vol-targeted 20% or 25%), rebalanced monthly. IS score = CAGR / |DD| on 2020-23.

- The IS top 7 are all 80-95% wheel, with 0-5% crash-bounce. **Crash-bounce adds nothing on top of the wheel** (correlation 0.55, and its worst stretch overlaps the wheel's).
- Vol-targeted momentum has the best IS score (85 wheel / 15 mom vt25: IS 33.9/-8.2, OOS 28.2/-10.9). But it gives up CAGR (31.4% full window), so it does not beat 60/20/20 on return.
- Raw momentum at 10-15% beats 60/20/20 on both CAGR and DD over the full window, and in 2024+ OOS too:

| book | CAGR | DD | Sharpe | worst month | worst year | 2020-23 | 2024+ | 5 best months removed | worst 3 months |
|---|---|---|---|---|---|---|---|---|---|
| wheel | 31.3% | -10% | 1.83 | -5% | +13% | 33.2 / -9 | 28.9 / -10 | 20.5% | -5 -4 -4 |
| 60 wheel / 20 cb / 20 mom | 32.3% | -14% | 1.75 | -6% | +12% | 35.7 / -11 | 27.9 / -14 | 20.4% | -6 -5 -5 |
| **90 wheel / 10 momentum** | **32.7%** | **-12%** | **1.87** | -6% | **+20%** | 35.8 / -9 | 28.8 / -12 | 21.2% | -6 -5 -5 |
| 85 wheel / 15 momentum | 33.4% | -13% | 1.85 | -6% | +19% | 37.1 / -10 | 28.7 / -13 | 21.4% | -6 -5 -5 |

**New pick: 90% wheel / 10% momentum (PIT top 10, QQQ 150d switch), rebalanced monthly.** Against 60/20/20 it is +0.4 pt CAGR, 2 pts less drawdown, and its worst year is +20% instead of +12%. It holds in both halves. Against the wheel alone it is +1.4 pt CAGR for 2 pts more DD (Sharpe 1.87 vs 1.83). The gain does not come from a few months: with the 5 best months removed it still makes 21.2% (wheel 20.5%). 2024+ OOS: 28.8% vs the wheel's 28.9%, so out of sample the momentum sleeve is only a diversifier and adds no return. Caveats: 2020-03 start, so no full crash in the window. The wheel's 90% must still fit its contract count on 600k CAD.
## Swing signal vs the QQQ wheel (`engine/experiments/wheel_swing_switch.py`, 15:50 quotes, 2026-12-21)

Signals: the playbook BUY rules on the PIT top-100 universe (`backend/swing_dump.py`; next open, +20% / 21 sessions / no stop).
Switch = at the signal close sell the whole wheel (open option bought back at the ask, shares sold), buy that day's signals
equal weight, restart the wheel (fresh 0.20 put) at the last exit. CAGR / Sharpe / max DD, full 2020-03+ | IS 2020-23 | OOS 2024+.

| variant | full | IS | OOS |
|---|---|---|---|
| **wheel alone** | **27.24 / 1.62 / −10.75** | 33.48 / 1.90 / −10.16 | 19.59 / 1.24 / −10.75 |
| switch on 4% day signals (38 switches) | 12.32 / 0.53 / −23.29 | 7.75 / 0.40 / −23.29 | 18.52 / 0.68 / −23.16 |
| switch on all playbook signals incl. RSI<25 (46) | 7.14 / 0.37 / −76.17 | −17.66 / −0.24 / −76.17 | 50.67 / 1.10 / −34.98 |
| switch, 4% day winners only (hindsight ceiling, 31) | 54.03 / 1.59 / −23.00 | 48.66 / 1.54 / −17.72 | 61.26 / 1.66 / −23.00 |

- Per 4% signal (269): trade mean 7.21%, win 74%, worst −29.3%; the wheel over the same sessions makes 6.13% (worst −4.4%);
  the trade beats the wheel only 53% of the time. The wheel holds the same dip and earns its rebound.
- Where the switch loses (38 episodes spliced into one continuous wheel run): basket 1.65% vs wheel 1.54% per episode; losing
  baskets −103.4 log pts vs the wheel, winning +98.8, so the failures cancel the wins (splice CAGR 26.34). The real switch is
  12.32: ~14 pts is the cost of selling and restarting the wheel, not the failed trades.
- Even with perfect hindsight the switch only matches the wheel's Sharpe and doubles the drawdown: a winner can still dip hard
  before it finishes up, and the whole account sits in 1-3 names.

### Tails and entry-time splits, 4% day signals (per trade; cutoffs = IS 2017-23 terciles, checked OOS 2024+)

Per trade r quantiles: 5% −12.5, 25% −0.5, median 7.1, 75% 17.0, 95% 20.1. Big win = ≥ +15%, big loss = ≤ −10%.
Count / mean / big win / big loss.

| split | IS 2017-23 | OOS 2024+ |
|---|---|---|
| all | 249 / 7.83 / 35% / 6% | 70 / 3.22 / 14% / 10% |
| QQQ 3.6-8% below its 200d | 46 / 11.32 / 57% / 7% | 25 / 7.94 / 16% / 0% |
| QQQ more than 8% below its 200d | 123 / 9.90 / 40% / 2% | 0 |
| QQQ above or near its 200d (> −3.6%) | 78 / 2.89 / 15% / 10% | 45 / 0.60 / 13% / 16% |
| up day ≥ 8.6% | 83 / 13.21 / 61% / 2% | 28 / 5.43 / 14% / 11% |
| up day < 5.5% | 83 / 4.91 / 18% / 7% | 20 / 0.80 / 5% / 15% |
| QQQ RSI(14) < 41 | 84 / 12.12 / 55% / 4% | 6 / 0.23 / 17% / 17% |

Drop depth and the stock's own RSI: no split.

### Market-driven drop vs the stock's own drop

Drop from the 252d high to the signal, split into a market part (beta × QQQ move over the same dates, beta from the year before
the high) and the stock's own part (the rest).

| split | IS 2017-23 | OOS 2024+ |
|---|---|---|
| own part of the drop under 17.9% | 83 / 9.64 / 43% / 5% | 19 / 5.66 / 16% / 5% |
| own part 17.9-29% | 83 / 7.56 / 35% / 5% | 15 / 2.85 / 13% / 7% |
| own part over 29% (company problem) | 83 / 6.28 / 27% / 8% | 36 / 2.09 / 14% / 14% |
| market share of the drop, top third | 83 / 10.21 / 47% / 5% | 12 / 0.21 / 8% / 17% |
| worst single day in the drop ≤ −12.4% (news gap) | 83 / 10.94 / 52% / 7% | 29 / 2.49 / 10% / 21% |

- The signal works when the market drags the stock down; it fails when the stock falls for its own reasons (own part > 29%:
  OOS big losses 14%). Small own part holds in both periods; market share and the news-gap day flip out of sample.
- QQQ below its 200d is the simplest version of the same idea (OOS 25 trades, no big loss) and is when the wheel is weakest.
- Open: real switch (Sharpe / DD) on the filtered signals, sector factor and earnings dates in the drop.
  OOS buckets are 12-36 trades: 0 big losses in 25 has ~7% odds at the 10% base rate.

Late entry, 4% day signals entered K sessions after the signal (per trade mean / win / worst; mean dip while held, winners dip; real switch CAGR / Sharpe / DD full | IS | OOS):
- K=0: 7.21% / 74% / -29.3%; dip -6.0%, winners -3.9%, worst winner -27.4%; switch 12.32 / 0.53 / -23.29 | 7.75 / 0.40 | 18.52 / 0.68
- K=2: 7.78% / 76% / -31.4%; dip -6.1%, winners -4.5%, worst winner -16.9%; switch 21.08 / 0.78 / -25.04 | 14.79 / 0.62 | 29.74 / 0.97
- K=5: 8.25% / 74% / -36.0%; dip -4.6%, winners -2.1%, worst winner -15.8%; switch 7.60 / 0.40 / -57.81 | 4.86 / 0.32 | 11.27 / 0.51
- K=10: 5.47% / 69% / -41.8%; dip -4.9%, winners -2.3%, worst winner -18.6%; switch 11.26 / 0.50 / -61.93 | 3.04 / 0.26 | 22.89 / 0.80
Waiting 2 sessions helps (both periods) but stays far below the wheel (27.24 / 1.62); waiting longer adds tail losses.

## 2026-12-21 Avoiding the dip on 4% day swing signals (scripts in engine/experiments/swing_wheel/, data backend/swing_dump.py -> engine/.cache/swing_entry.csv)
Real switch with filters, next-open entry (CAGR / Sharpe / DD full | IS | OOS; wheel alone 27.24 / 1.62 / -10.75):
- QQQ below 200d (12 switches): 16.46 / 0.79 / -23.00 | 19.90 / 0.99 / -18.92 | 12.15 / 0.58 / -23.00; n 185 mean 9.48 big win 42% big loss 5% worst -21.6
- QQQ above 200d (30): 18.20 / 0.75 / -23.29 | 16.55 / 0.70 | 20.37 / 0.81; n 84 mean 2.21 big win 12% big loss 8% worst -29.3
- up day >= 8.6%: 17.61 / 0.68 / -31.36 | 26.47 / 0.89 | 7.04 / 0.38
Entry confirmations, per trade (IS 2017-23 n / mean / big win >= +15% / big loss <= -10% / mean dip / 10th pct dip | OOS 2024+ same):
- next open: 249 / 7.83 / 35% / 6% / -5.7 / -15.1 | 66 / 4.19 / 15% / 6% / -5.7 / -11.8
- 2 sessions late: 249 / 7.43 / 30% / 6% / -6.0 / -12.4 | 66 / 6.75 / 32% / 5% / -5.6 / -10.7
- breakout (close above the signal day high within 5 / 10): 168 / 5.84 / 21% / 7% | 34 / 2.02 / 15% / 9%; 193 / 5.58 | 47 / 3.71: worse
- pullback (close 3% below the signal close within 10): 136 / 10.14 / 48% / 7% / -5.7 / -14.2 | 44 / 11.89 / 50% / 2% / -3.7 / -8.3
- pullback + QQQ < 200d: 101 / 11.90 / 52% / 5% / -5.5 / -14.1 | 30 / 14.91 / 60% / 0% / -3.0 / -7.1
- pullback + own part of the drop under 17.9%: 47 / 12.68 / 60% / 6% | 14 / 16.48 / 64% / 0% / -2.2 / -6.5
- low holds 5 sessions + QQQ < 200d: 100 / 9.21 / 39% / 6% / -3.8 / -11.0 | 23 / 16.98 / 74% / 0% / -2.7 / -5.5
- k0 / k2 + both filters: IS 10.07 / 9.59 | OOS 8.80 / 12.85 (15 trades)
Pullback entry is the best dip avoider in both periods; breakout confirmation hurts. Real switch on pullback entries: running.

### 2026-12-21 Real switch on entry variants, 4% day signals (`swing_wheel/swing_entry_switch.py`, csv `engine/.cache/swing_entry.csv`)
full CAGR / Sharpe / DD | IS 2020-23 | OOS 2024+ (switches) | per trade n / mean % / worst %. Wheel alone 27.24 / 1.62 / -10.75.
- pullback10 all: 30.20 / 1.04 / -40.40 | 34.55 / 1.09 / -40.40 | 24.77 / 0.96 / -24.81 (27) | 162 / 11.85 / -35.6
- pullback10 QQQ<200d: 19.85 / 0.98 / -26.27 | 18.08 / 0.84 / -26.27 | 22.17 / 1.21 / -13.48 (10) | 124 / 13.45 / -17.4
- pullback10 both (QQQ<200d + own part > -17.9%): 20.25 / 1.03 / -29.77 | 20.88 / 0.96 / -29.77 | 19.43 / 1.20 / -10.65 (7) | 57 / 13.88 / -17.4
- k0 both: 17.66 / 0.95 / -36.61 | 17.72 / 0.86 / -36.61 | 17.58 / 1.16 / -10.66 (9) | 83 / 10.61 / -16.9
- hold_low5 QQQ<200d: 17.35 / 1.03 / -26.63 | 18.14 / 0.99 / -26.63 | 16.32 / 1.12 / -10.52 (8) | 101 / 11.65 / -22.1
- k2 both: 15.36 / 0.82 / -36.04 | 12.93 / 0.65 / -36.04 | 18.60 / 1.20 / -10.54 (9) | 85 / 10.92 / -16.7
Verdict: the all-in switch keeps a -26 to -40 DD in every variant; the dip comes from putting the whole account in 1-3 names, not from the entry.

### 2026-12-21 Swing sleeve beside the wheel (`swing_wheel/swing_sleeve.py`)
Wheel keeps (1-w) of the account; sleeve w split in S equal slots, one 4% day trade per slot (skipped when full, cash when idle).
shortcut: fixed weights rebalanced daily, no restart cost. Control = wheel (1-w) + cash w (same exposure cut, no swing).
| row | full | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| wheel alone | 27.24 / 1.62 / -10.75 | 33.48 / 1.90 / -10.16 | 19.59 / 1.24 / -10.75 |
| control wheel 90% + cash 10% | 24.35 / 1.62 / -9.70 | 29.83 / 1.90 / -9.16 | 17.60 / 1.24 / -9.70 |
| control wheel 80% + cash 20% | 21.50 / 1.62 / -8.65 | 26.25 / 1.90 / -8.15 | 15.61 / 1.24 / -8.65 |
| control wheel 70% + cash 30% | 18.68 / 1.62 / -7.60 | 22.73 / 1.90 / -7.14 | 13.62 / 1.24 / -7.60 |
| pullback10 QQQ<200d w10% S5 | 25.38 / 1.61 / -10.47 | 31.27 / 1.88 / -9.16 | 18.15 / 1.24 / -10.47 |
| pullback10 QQQ<200d w20% S5 | 23.51 / 1.58 / -10.19 | 29.05 / 1.83 / -8.15 | 16.70 / 1.24 / -10.19 |
| pullback10 QQQ<200d w30% S10 | 21.26 / 1.59 / -8.76 | 26.19 / 1.81 / -7.14 | 15.15 / 1.27 / -8.76 |
| pullback10 all w10% S5 | 26.17 / 1.64 / -10.47 | 32.21 / 1.91 / -9.20 | 18.76 / 1.27 / -10.47 |
| pullback10 all w20% S5 | 25.07 / 1.65 / -10.19 | 30.90 / 1.89 / -8.25 | 17.90 / 1.30 / -10.19 |
| pullback10 all w30% S10 | 22.51 / 1.65 / -8.76 | 27.74 / 1.87 / -6.99 | 16.04 / 1.33 / -8.76 |
| k0 all w10% S5 | 25.48 / 1.59 / -11.20 | 31.22 / 1.84 / -9.37 | 18.42 / 1.24 / -11.20 |
| k0 all w20% S5 | 23.70 / 1.54 / -11.70 | 28.95 / 1.76 / -8.59 | 17.22 / 1.22 / -11.70 |
| k0 all w30% S10 | 21.30 / 1.51 / -9.90 | 26.28 / 1.70 / -7.70 | 15.14 / 1.23 / -9.90 |
| hold_low5 QQQ<200d w10% S5 | 24.86 / 1.62 / -9.70 | 30.33 / 1.88 / -9.16 | 18.12 / 1.26 / -9.70 |
| hold_low5 QQQ<200d w20% S5 | 22.50 / 1.61 / -8.65 | 27.22 / 1.84 / -8.15 | 16.65 / 1.29 / -8.65 |
| hold_low5 QQQ<200d w30% S10 | 20.23 / 1.62 / -7.60 | 24.09 / 1.83 / -7.14 | 15.40 / 1.33 / -7.60 |
Read: sleeve DD -7.6 to -11.7 (all-in switch -26 to -40). Pullback10 all beats its control at every weight (w30%: +3.8 CAGR, Sharpe 1.65 vs 1.62, OOS 1.33 vs 1.24) but DD -8.76 vs -7.60. hold_low5 QQQ<200d w30% matches control DD with +1.5 CAGR. Next-open k0 is below control. None beats the full wheel's CAGR: idle sleeve cash.
Open: fund slots from wheel cash only while a trade is open (no idle sleeve); per-slot stop; per-trade tails inside the sleeve.

### 2026-12-21 Sleeve funded from the wheel only while a trade is open (`swing_wheel/swing_sleeve.py`, "funded" rows)
Each open trade takes w/S of the account out of the wheel; back to the wheel at its exit (no idle cash). shortcut: daily rebalance, fractional wheel size, no restart cost.
Wheel alone 27.24 / 1.62 / -10.75 | 33.48 / 1.90 / -10.16 | 19.59 / 1.24 / -10.75. Rows: full | IS 2020-23 | OOS 2024+ | time in trades.
| entry, filter | w10% S5 | w20% S5 | w30% S10 |
|---|---|---|---|
| pullback10 all | 28.40 / 1.66 / -10.88, IS 34.87 / 1.94, OOS 20.47 / 1.29 (16%) | **29.54 / 1.69 / -11.02, IS 36.24 / 1.95, OOS 21.35 / 1.33 (16%)** | 29.27 / 1.68 / -10.95, IS 36.13 / 1.95, OOS 20.89 / 1.31 (10%) |
| pullback10 QQQ<200d | 27.62 / 1.62 / -10.88, OOS 19.90 / 1.25 (8%) | 27.99 / 1.62 / -11.02, OOS 20.21 / 1.27 (8%) | 27.99 / 1.62 / -10.95, OOS 20.04 / 1.26 (6%) |
| k0 next open all | 27.75 / 1.62 / -11.41, OOS 20.21 / 1.27 (25%) | 28.24 / 1.62 / -12.11, OOS 20.81 / 1.29 (25%) | 27.94 / 1.60 / -11.76, OOS 20.51 / 1.28 (17%) |
| hold_low5 QQQ<200d | 27.17 / 1.61 / -10.75, OOS 19.53 / 1.23 (7%) | 27.10 / 1.60 / -10.75, OOS 19.46 / 1.23 (7%) | 27.26 / 1.61 / -10.75, OOS 19.72 / 1.24 (5%) |
Answer to "avoid the dip": pullback10 (buy the first close 3% below the 4% day close, within 10 sessions), 5 slots of 4% of the account taken from the wheel:
beats the wheel on CAGR (+2.3), Sharpe (1.69 vs 1.62) IS and OOS, DD -11.02 vs -10.75. Next-open entry adds CAGR but no Sharpe and a deeper DD.
Open: whole-contract wheel sizing (fewer QQQ puts while slots are open), per-trade tails inside the sleeve, a cash-funded backtest without the daily-rebalance shortcut.

### 2026-12-21 Live stack + pullback swing sleeve funded from the stack (`swing_wheel/stack_equity_dump.py` -> `engine/.cache/stack_equity.csv`, `swing_wheel/stack_sleeve.py`)
Stack = stack_iter_check.py all-in (wheel + held-shares put spread + weekly double calendar 3x + 2/8% put spread, re-strike +3%). shortcut: daily rebalance; stack close-based, swing paths 15:50; window cut to the 15:50 wheel sessions (stack OOS here 41.00/2.12 vs logged 42.57/2.20).
full | IS 2020-23 | OOS 2024+:
| row | base (mid) | take 4x, wait (live) |
|---|---|---|
| stack alone | 43.83 / 2.33 / -10.98 \| 46.06 / 2.50 / -5.99 \| 41.00 / 2.12 / -8.89 | 44.90 / 2.36 / -10.98 \| 46.77 / 2.53 / -7.27 \| 42.52 / 2.17 / -9.19 |
| + pullback10 w20% S5 | 45.97 / 2.41 / -10.98 \| 48.89 / 2.58 / -5.95 \| 42.27 / 2.21 / -8.89 | 46.98 / 2.44 / -10.98 \| 49.60 / 2.59 / -6.34 \| 43.65 / 2.25 / -9.19 |
| + pullback10 w30% S5 | 47.01 / 2.43 / -10.98 \| 50.27 / 2.58 / -6.49 \| 42.89 / 2.24 / -8.89 | **47.99 / 2.45 / -10.98 \| 50.99 / 2.59 / -6.98 \| 44.20 / 2.27 / -9.19** |
| + pullback10 w50% S10 | 47.02 / 2.42 / -10.98 \| 50.65 / 2.58 / -6.31 \| 42.45 / 2.22 / -8.89 | 48.00 / 2.45 / -10.98 \| 51.33 / 2.60 / -6.64 \| 43.79 / 2.25 / -9.19 |
| + k0 w20% S5 | 43.93 / 2.33 / -10.98 \| 46.53 / 2.48 / -6.29 \| 40.64 / 2.14 / -8.89 | 44.94 / 2.35 / -10.98 \| 47.22 / 2.50 / -6.99 \| 42.04 / 2.18 / -9.19 |
| + k0 w50% S10 | 43.63 / 2.26 / -10.98 \| 46.50 / 2.37 / -7.35 \| 40.00 / 2.11 / -8.89 | 44.56 / 2.28 / -10.98 \| 47.11 / 2.39 / -7.35 \| 41.31 / 2.15 / -9.19 |
Read: pullback sleeve 5 slots x 6% lifts the live stack 2.36 -> 2.45 Sharpe, +3.1 CAGR, same DD, IS and OOS. Next-open entry adds nothing.

### Baseline note (2026-12-21): "our wheel" = the full live stack
The user's wheel is the whole live stack, not the bare put/call wheel: QQQ 7d 0.20-delta puts with 0.50-delta calls on weak days
(down+intra), held-shares put spread, weekly double calendar 0.15 delta 3x (long ~30 DTE), monthly 2/8% OTM put spread re-bought
after a +3% rally with 4x take profit. Baseline for every comparison: stack_iter_check.py "A+3D take 4x, wait", 44.90 / 2.36 / -10.98
(IS 46.77 / 2.53, OOS 42.52 / 2.17) on the 15:50 window; dump with `engine/experiments/swing_wheel/stack_equity_dump.py`.
The bare-wheel rows above (27.24 / 1.62 / -10.75) understate the bar. Against the stack:
- all-in switch to swing trades (best: pullback10 30.20 / 1.04 / -40.40): far worse, refuted as a replacement.
- pullback10 sleeve 5 slots x 6% funded from the stack while open: 47.99 / 2.45 / -10.98, IS 50.99 / 2.59, OOS 44.20 / 2.27: the only swing use that beats it.

### 2026-12-21 Toward Sharpe 3: overlays, ETF wheels, shell short book (scripts in engine/experiments/swing_wheel/)
Base = live stack + pullback10 sleeve 5 x 6% (47.99 / 2.45 / -10.98 | IS 50.99 / 2.59 | OOS 44.20 / 2.27). full | IS 2020-23 | OOS 2024+.
Refuted (`stack_overlay.py`, no leverage, cash at 0): vol target 8/10/12/15% 2.16 / 2.24 / 2.27 / 2.35; QQQ<50d -> 50% 2.43, -> 0% 1.87;
QQQ<200d -> 50% 2.38, -> 0% 1.73; book DD<-5% -> 50% 2.37; beta hedge (book beta 0.33, corr 0.50) 25/50/75/100% 2.48 / 2.45 / 2.34 / 2.15.
Refuted (`etf_wheels.py`, same wheel, EOD chains, close-based; corr to stack): GLD 9.36 / 0.78 / -21.94 (0.04), TLT 1.56 / 0.22 (0.04),
XLE 14.40 / 0.72 (0.11), IWM 11.11 / 0.71 (0.26), SPY 16.26 / 0.91 (0.44); best blend stack 70 + GLD 30 33.65 / 2.45 / -8.12.
Where the stack's variance is (`stack_days.py`): daily vol 16.3%; top 10 days = 23% of variance; worst 2025-04-04 -6.7, 2026-06-05 -5.0,
2020-09-03 -4.3; Sharpe without the 10 worst days 2.92. Worst months 2024-04 -5.1, 2024-07 -3.8; 21 of 82 months negative.
Book search (subagent over RESEARCH_LOG): only non-QQQ stream above Sharpe 1.5 is the shell short book (auditor_scan.py, log ~L2130-2195).
**Shell short book** (`stack_shells.py`, `stack_sleeve_shells.py`; trades engine/.cache/shell_shorts.csv from auditor_scan.py shells,
$5+, SPY hedged, 2% a trade, 126 sessions): alone fee 0% 57.74 / 2.26 / -23.01 | 83.93 / 2.41 | 29.30 / 2.58, fee 20% 49.41 / 1.97 / -23.75; corr to the stack 0.04.
| stack + sleeve + shells w | fee 0% | fee 20% | fee 40% |
|---|---|---|---|
| 20% | 50.74 / 3.00 / -8.78, OOS 2.59 | 49.13 / 2.91 / -8.80, OOS 2.55 | 47.48 / 2.83 / -8.82, OOS 2.52 |
| 30% | 51.97 / 3.19 / -7.79, OOS 2.77 | **49.54 / 3.06 / -8.03, IS 58.23 / 3.31, OOS 38.99 / 2.71 / -7.85** | 47.06 / 2.92 / -8.48, OOS 2.65 |
| 40% | 53.11 / 3.28 / -9.52, OOS 2.96 | 49.85 / 3.09 / -9.98, IS 3.27, OOS 37.21 / 2.86 / -7.49 | 46.53 / 2.90 / -10.53, OOS 2.77 |
| 50% | 54.14 / 3.24 / -11.39, OOS 37.12 / 3.12 | 50.05 / 3.01 / -11.96 | 45.90 / 2.78 / -12.57, OOS 2.86 |
30% at fee 20% by year: 2020 53.9, 2021 39.2, 2022 68.8, 2023 60.2, 2024 15.9, 2025 45.7, 2026 56.7.
Read: Sharpe 3 full period with 30-40% in the shell short book at a 20% borrow fee; OOS 2024+ 2.7-2.9 (3.12 only at 0% fee, 50%).
Caveats: shell shorts need borrow (median fee ~15%, some names <=10k shares), paper forward test still running; book drawdown -23% alone;
shell CAGR 2020-23 84% (SPAC boom) vs 29% 2024+; daily rebalance shortcut; stack close-based vs sleeve 15:50.

### 2026-12-21 Stack stress guard + shell per-trade split (`swing_wheel/stack_tail_guard.py`)
Blend = (1-w) x guard x (stack + pullback10 sleeve 5 x 6%) + w x shell short book (fee 20%). Guard: stack weight cut next day when a signal
known at the prior close fires; cash otherwise idle. full | IS 2020-23 | OOS 2024+.
| guard | shells 30% | shells 40% |
|---|---|---|
| none | 49.54 / 3.06 / -8.03, OOS 38.99 / 2.71 | 49.85 / 3.09 / -9.98, OOS 37.21 / 2.86 |
| QQQ day<-2% -> 50% | 45.69 / 3.00 / -7.99, OOS 35.90 / 2.62 | |
| QQQ day<-3% -> 50% | 47.92 / 3.06 / -7.92, OOS 2.75 | 48.44 / 3.09 / -9.89, OOS 37.01 / 2.91 |
| QQQ 5d<-5% -> 50% | | 48.52 / 3.17 / -9.60, OOS 35.41 / 2.97 |
| QQQ 5d vol>35% -> 50% | 45.40 / 3.19 / -8.19, OOS 36.95 / 2.89 | **46.26 / 3.16 / -10.13, IS 55.18 / 3.28, OOS 35.46 / 3.04 / -7.49** |
| QQQ 5d vol>35% -> 0% | 41.21 / 3.08 / -8.36, OOS 2.88 | 42.62 / 3.05 / -10.27, OOS 33.64 / 3.04 |
| QQQ 5d vol>50% -> 50% | 47.63 / 3.18 / -8.03, OOS 2.80 | 48.18 / 3.17 / -9.98, OOS 36.10 / 2.95 |
Robustness, shells 40%, vol guard -> 50%, cost 0.2% of moved stack weight per switch (full | IS | OOS):
vol>25% 41.00 / 2.98 / -10.67 | 3.02 | 33.35 / 3.01 / -6.55 (176 switches); vol>30% 42.76 / 3.00 / -10.76 | 3.14 | 32.39 / 2.85;
vol>35% 44.91 / 3.08 / -10.50 | 53.29 / 3.19 | 34.72 / 2.98 (106); vol>40% 46.26 / 3.11 / -10.33 | 54.72 / 3.23 | 35.99 / 3.00 (65);
vol>45% 46.84 / 3.12 / -10.30 | 56.07 / 3.28 | 35.69 / 2.93 (35). No cost: vol>25/30/35/40/45 OOS 3.15 / 2.95 / 3.04 / 3.03 / 2.94.
Shell shorts per trade (excess_126 short-side vs SPY, n 345): mean 0.40, median 0.47 (median above mean: not carried by a few wins);
top 10 trades = 8% of the total, top 20 = 15%; SPAC 0.41 / non-SPAC 0.39; worst trade -1.79 (2024); by year mean 2024 0.36, 2025 0.47, 2026 0.44.
Read: OOS 2024+ Sharpe 3.0-3.15 at 20% borrow fee with 40% shells + a 5d-vol guard (25-40%), 2.85-2.98 at 30/35/45%: about 3, not robust above it.
Guard costs CAGR (49.85 -> 44.91-46.26 with cost). Threshold picked looking at OOS (IS also 3.0-3.3). Close-based stack, guard exit cost guessed.

### 2026-12-21 Name: Volatility-Guarded QQQ Options Stack with Swing Sleeve and Shell-Short Book ("Guarded Stack + Shells")
Research only, not live. Parts: QQQ options stack (our wheel) 60%, with the pullback10 swing sleeve 5 x 6% funded from it while a trade is open;
shell-short book 40% (auditor_scan.py shells, $5+, SPY hedged, 2% a trade, 126 sessions); guard: QQQ 5d realized vol > 40% -> stack 50% next day.
Result (fee 20%, 0.2% switch cost): 46.26 / 3.11 / -10.33 | IS 54.72 / 3.23 | OOS 35.99 / 3.00 / -7.49. Script: swing_wheel/stack_tail_guard.py.

### 2026-12-21 QQQ 5d-vol guard on each strategy (`swing_wheel/guard_each.py`)
Guard: QQQ 5d realized vol > th at prior close -> piece at 50% next day, 0.2% of moved weight per switch. full | IS 2020-23 | OOS 2024+.
| piece | no guard | vol>30% | vol>40% |
|---|---|---|---|
| wheel alone (close-based) | 31.12 / 1.82 / -9.56, OOS 1.71 | 23.84 / 1.76 / -12.90, OOS 1.65 | 27.13 / 1.85 / -9.11, OOS 26.64 / 1.82 |
| stack | 44.90 / 2.36 / -10.98, OOS 2.17 | 34.08 / 2.22 / -11.14, OOS 2.07 | 39.29 / 2.36 / -10.98, OOS 40.67 / 2.26 |
| sleeve (6% slots) | 4.67 / 0.99 / -6.34 | 1.80 / 0.53 | 3.25 / 0.87 |
| stack + sleeve | 47.99 / 2.45 / -10.98, OOS 2.27 | 36.72 / 2.35 / -11.14, OOS 2.19 | 42.29 / 2.50 / -10.98, OOS 42.17 / 2.38 |
| shell shorts (fee 20%) | 49.39 / 1.97 / -23.75, OOS 2.32 | 46.43 / 2.22 / -20.96, OOS 2.19 | 47.91 / 1.96 / -23.83, OOS 2.38 |
Blend, guard on stack+sleeve AND shells: 40% shells vol>30% 41.35 / 3.17 / -9.60, OOS 2.79; vol>40% 45.65 / 3.12 / -10.36, OOS 36.09 / 3.03;
50% vol>30% 42.36 / 3.14 / -11.41, OOS 2.91; 50% vol>40% 46.26 / 2.99 / -12.28, OOS 34.51 / 3.17; 60% vol>30% 43.31 / 3.00, OOS 2.95; 60% vol>40% 46.79 / 2.80 / -14.23, OOS 3.23.
Read: the guard only helps the QQQ stack at vol>40% (Sharpe flat full, OOS +0.09 to +0.11, CAGR -5); it hurts the sleeve (dip buys are the edge)
and is mixed on shells. Guarding shells too is no better than the stack-only guard (46.26 / 3.11, OOS 3.00). Not a general tool.

### 2026-12-21 Shell shorts with puts instead of stock? (data from rotation-udz-6bd5 engine/reports/auditor/shell_puts.csv, auditor_scan.py)
345 shell trades; 160 have a put quote at entry (dte 106-200, median 156). Put cost ask/spot median 0.33 (25-75% 0.26-0.46), bid-ask spread median 21% of mid.
Put return per trade (to 126 sessions): mean +10.9%, median +9.7%, 25% -55.5%, 75% +68.8%, worst -100%, best +345%;
same 160 trades as stock shorts: mean +32.8%, median +42.1%, worst -141.8%.
By year put mean / median: 2020 (19) -0.38 / -0.40; 2021 (99) 0.21 / 0.27; 2022 (25) 0.04 / 0.05; 2023 (3) 1.26 / 0.17; 2024 (2) -0.20; 2025 (7) -0.29 / -0.01; 2026 (5) 0.21 / 0.41.
Read: refuted. Under half the names have puts; the puts are priced at about a third of the stock (borrow already in the premium) and keep about
a quarter of the stock-short edge; 2024+ has only 14 put trades, mean below 0. Keep the shell book as stock shorts.

### 2026-12-21 Toward Sharpe 4: shell book holding period (`swing_wheel/shell_hold.py`), fee 20%, blend = (1-w) stack+sleeve with vol>40% guard + w shells
| hold | shells alone | blend 40% | blend 50% |
|---|---|---|---|
| 21 | 10.38 / 0.74 / -23.82, OOS 0.73 | 29.24 / 2.47 / -10.84, OOS 2.43 | 26.03 / 2.26, OOS 2.40 |
| 63 | 22.27 / 1.21 / -23.00, OOS 1.73 | 34.79 / 2.67 / -10.01, OOS 2.78 | 32.80 / 2.49, OOS 2.84 |
| 126 | 49.39 / 1.97 / -23.75, OOS 2.32 | 46.26 / 3.11 / -10.33, IS 3.23, OOS 3.00 | 47.03 / 2.99 / -12.24, OOS 3.12 |
| 189 | 55.81 / 1.99 / -26.08, OOS 2.44 / -14.96 | 48.91 / 3.10 / -10.77, IS 3.14, OOS 39.35 / 3.11 | 50.33 / 2.95, OOS 3.21 |
| 252 | 67.53 / 2.16 / -26.28, IS 2.01, OOS 52.93 / 3.30 / -17.84 | 53.43 / 3.20 / -11.20, IS 3.07, OOS 47.02 / 3.55 | 56.03 / 3.06 / -13.68, IS 2.86, OOS 48.13 / 3.77 |
Read: Sharpe 4 not reached. Longer holds raise OOS (drift keeps going to a year) but not IS; full-period best 3.20. Unchecked: gross short
exposure grows with the hold (more names open at 2% each), borrow cost over a year, 2025-26 entries not yet at 252 sessions.
Math: two streams at corr ~0 combine to about sqrt(S1^2 + S2^2); 2.5 and 2.2 -> 3.3. Sharpe 4 needs a third uncorrelated stream at ~2.4; none in the book (survey).

### 2026-12-21 Shell book gross short exposure (auditor_scan.book gross, fee 20%, 2020+)
hold 126: mean 0.32, p95 1.05, max 1.66; by year 2020 0.17, 2021 0.94, 2022 0.50, 2023 0.19, 2024 0.17, 2025 0.15, 2026 0.13.
hold 189: mean 0.42, p95 1.24, max 1.94; 2021 1.11. hold 252: mean 0.48, p95 1.33, max 2.15; 2021 1.22, 2022 0.79, 2024-26 0.23-0.26.
Read: in 2021-22 (SPAC boom) the shell book ran ~100-200% gross short on its own sleeve: the 2020-23 shell numbers carry leverage the user
does not want; 2024+ runs 13-26% gross. Longer holds add exposure, not just edge. User (2026-12-21): reach Sharpe 4 without the shell shorts.

### 2026-12-21 Long-only third stream for Sharpe 4 (`swing_wheel/long_only_streams.py`, `long_only_streams2.py`)
No shorts, no leverage. Weights set at the close t earn t+1's total return (dividends added on ex-dates). Idle cash earns DTB3, as the stack's cash does. 5 bp per side.
Blend = (1-w) stack + w stream, daily rebalance. Stack = 'A+3D take 4x, wait', 44.90 / 2.36 / -10.98 (IS 2.53, OOS 2.17).
**Control first:** st() Sharpe has no risk-free rate, so blending in plain T-bills (corr -0.02) lifts it on its own. The bills blend is 2.41 at w 0.2, 2.44 at 0.3 and 2.54 at 0.5 (IS 2.56 / 2.58 / 2.65, OOS 2.23 / 2.27 / 2.42).
Each stream below is judged against that bills blend at the same w ("vs bills"), not against 2.36.
| stream | standalone full \| IS \| OOS (CAGR / Sharpe / DD) | xs-bills Sharpe | corr | best blend Sharpe (w) vs bills | trades: median / mean, top-10 share |
|---|---|---|---|---|---|
| RSI2 MR 15 ETFs, 1/15 each (RSI2<10 & >SMA200, exit >SMA5) | 6.40/1.73/-3.40 \| 4.67/1.29/-3.31 \| 8.69/2.29/-3.40 | 0.92 (IS 0.76, OOS 1.12) | +0.16 (IS +0.07, OOS +0.25) | 2.60 (0.5): +0.05 (IS +0.06, OOS +0.06) | 829: +0.71% / +0.44%, 12% |
| RSI2 MR SPY/QQQ/XLU/XLP/XLV, 33% slots | 7.82/1.41/-4.51 \| 5.20/1.00/-4.51 \| 11.32/1.89/-3.96 | 0.87 (0.64, 1.15) | +0.12 | 2.60 (0.5): +0.05 (IS -0.02, OOS +0.14); 2.50 (0.3): +0.06 | 275: +0.66% / +0.40%, 27% |
| RSI2 MR same 5, 1/5 each | 6.03/1.67/-3.97 \| 4.00/1.11/-3.97 \| 8.72/2.41/-2.31 | 0.84 (0.59, 1.19) | +0.13 | 2.59 (0.5): +0.05 (IS -0.01, OOS +0.13) | 275: +0.66% / +0.40%, 27% |
| RSI2 MR 15 ETFs, 20% slots | 8.75/1.10/-6.91 \| 6.21/0.83 \| 12.13/1.43 | 0.73 | +0.16 | 2.46 (0.3): +0.02; w0.5 -0.09 | 829 (same trades) |
| RSI2 MR TLT/IEF/GLD/DBC/LQD/TIP/SLV | 2.58/0.83/-4.34 \| 1.35/0.49 \| 4.20/1.19 | - | +0.04 | 2.45 (0.5) = bills 2.54 -0.09 | 291: +0.24% / -0.03%, net loss |
| XA risk parity inv-vol 60d (7 non-equity ETFs) | 2.83/0.39/-18.74 \| 0.85/0.14 \| 5.45/0.92 | - | +0.10 | 2.36 (0.2) < bills | held continuously |
| XA trend (inv-vol, >SMA200 else bills) | 3.22/0.62/-10.59 \| 1.40/0.27 \| 5.63/1.14 | - | +0.04 | 2.41 (0.3) vs bills 2.44: -0.03 | 47: -2.34% / +5.37%, 147% |
| XA top-2 6m momentum | 16.82/0.79/-36.19 \| 7.80/0.49 \| 29.62/1.08 | - | +0.03 | 2.47 (0.2): +0.06; w0.3 -0.04 | 32: +0.13% / +8.47%, 122%; 2025 +81% (silver/gold) |
| XA RP vol-target 8% cap 1x | 2.83/0.42/-14.92 | - | +0.09 | 2.37 (0.2) < bills | - |
| TLT last 5 sessions of month | 3.25/0.49/-11.07 \| 0.02/0.04 \| 7.58/1.33 | - | -0.02 | 2.42 (0.3) -0.02 | 82: -0.07% / +0.09%, 384% |
| FOMC pre-drift (SPY close t-1 -> FOMC close) | 2.91/0.81/-4.26 \| 3.60/0.89 \| 2.03/0.70 | - | +0.06 | 2.45 (0.5) -0.09 | 53: -0.11% / +0.01%, 2648% |
| Buy & hold USMV / SPLV / XLU / XLP / XLV | Sharpe 0.59 / 0.43 / 0.43 / 0.58 / 0.68 | - | +0.34 / +0.28 / +0.23 / +0.20 / +0.27 | all below bills at every w (best XLP 2.32 at 0.2) | - |
| Buy & hold GLD / TLT | 12.61/0.72/-34.89 ; -6.28/-0.31/-48.35 | - | +0.10 / -0.03 | GLD 2.41 (0.2) = bills; TLT below | - |
| PEAD control, all reactions, 300 cached names, hold 20 | 11.96/0.59/-33.21 | 0.47 | +0.25 | 2.24 (0.2): -0.17 | 1440: +1.46% / +1.53%, 31%; vs SPY mean -0.05% median -0.34% |
| PEAD surprise>=5% & reaction up, hold 20 | 9.69/0.60/-31.43 \| 7.57/0.45 \| 12.49/0.92 | 0.44 | +0.21 | 2.31 (0.2): -0.10 | 955: +1.38% / +1.60%, 34%; vs SPY mean -0.00% median -0.46% |
| PEAD surprise>=5% & reaction >=+4%, hold 20 | 10.51/0.69/-20.36 \| 9.63/0.60 \| 11.66/0.86 | 0.51 | +0.18 | 2.36 (0.2): -0.05 | 761: +1.42% / +1.98%, 37%; vs SPY mean +0.12% median -0.35% |
| PEAD same, hold 40 | 10.51/0.55/-31.77 | 0.42 | +0.26 | 2.23 (0.2): -0.17 | 574: +2.06% / +3.32%, 37%; vs SPY mean +0.30% median -1.10% (IS +0.19, OOS +0.46) |
| PEAD placebo surprise<=-5% & down, hold 20 / 40 | 7.69/0.52 ; 4.78/0.31 | 0.35 / 0.20 | +0.15 / +0.24 | below bills | vs SPY mean +0.02% median -0.73% (h20); -0.66% / -1.62% (h40) |
| MIX 1/3 RSI2-5 + 1/3 XA trend + 1/3 TLT month-end (pre-chosen) | 4.25/1.20/-3.63 \| 1.91/0.52 \| 7.37/2.26 | 0.37 (IS 0.02, OOS 0.91) | +0.05 | 2.45 (0.3): +0.01 | - |
RSI2 MR 15 ETFs by year (trade-sum / stream): 2020 +52%/+4%, 2021 +101%/+7%, 2022 -19%/+1%, 2023 +25%/+6%, 2024 +49%/+8%, 2025 +66%/+8%, 2026 +89%/+10%.
PEAD per-trade excess vs SPY by hold-20 bucket, IS / OOS: control -0.44 / +0.56, surprise-up -0.18 / +0.29, surprise + reaction >=4% +0.03 / +0.26, placebo (miss + down) +0.05 / -0.02: the surprise sign adds nothing.
PEAD runs on the ~300 names with cached EODHD earnings, which are today's names (survivorship). Even so, no bucket beats SPY on the median, and every PEAD book blends below stack alone (corr 0.2-0.3).
Read:
- No long-only stream comes near what Sharpe 4 needs. Two streams at corr ~0 give about sqrt(2.36^2 + S^2), so Sharpe 4 needs S ~3.2 on an excess-of-bills basis.
- The best stream here is the Connors RSI(2) dip-buy on 15 ETFs: excess-of-bills Sharpe 0.92, corr +0.16, many small trades (median +0.71%, top-10 share 12%), positive IS and OOS. It adds only +0.03 to +0.06 over the bills control: about 2.60 at w 0.5, with CAGR falling from 45% to 25%.
- PEAD, dividends, IPO, TAA, trend and low-vol were refuted before. The cross-asset, calendar and defensive-equity streams are refuted here because they do no better than T-bills in the blend.
- Unchecked: overlap of the RSI2 ETF stream with the pullback swing sleeve (both buy dips; the sleeve takes the same slot).

### 2026-12-21 Direction 1 (Sharpe 4 without shorts): QQQ put hedge on stress signals (`swing_wheel/stack_put_hedge.py`)
Real 15:50 NBBO (chain_1550): buy put at ask (7-14 DTE, 3% or 6% OTM by strike/spot), mark mid, sell bid after 5 sessions; one open at a time;
premium budget 0.25% / 0.50% of the book per trade, added to stack + pullback sleeve (47.99 / 2.45 / -10.98 | IS 2.59 | OOS 44.20 / 2.27).
Best rows: vol5>30% 3% OTM 0.25% 46.15 / 2.43 / -10.98, OOS 42.39 / 2.28 (hedge P&L sum -0.089); QQQ day<-2% 3% OTM 0.25% 46.18 / 2.42, OOS 43.48 / 2.28;
vol5>30% 6% OTM 0.25% 44.89 / 2.39; vol5>30% 3% 0.50% 44.30 / 2.39. Always-on weekly roll 3% 0.25% 42.23 / 2.25, 0.50% 36.43 / 1.91;
QQQ<20d MA 6% 0.50% 37.04 / 1.98. Every hedge loses money in total (sum -0.09 to -0.89) and none lifts Sharpe or the max DD (-10.98 stays).
Read: refuted. The worst stack days come as gaps (2025-04-04 tariff) the short puts already price in; bought puts cost more than they save.
## Price action on the playbook (price_action.py, price_action2.py, price_action_exit.py)

No-hindsight playbook (PIT top 100, 2017+, 464 trades). Cell = n, bad% (≤ −10%) / big% (≥ +20%), median. Mix = PIT top 10 / 20
book + playbook N=10, 2018+ CAGR/maxDD, then 2018-19 | 2020-23 | 2024+.

Signal-bar patterns (true vs false, 2017-19 / 2020-23 / 2024+), none clean:
- Green signal candle: big 15/31/13% vs 19/37/52% when red; median 2024+ +4 vs +20.
- Close above the prior day's high: big 12/28/12 vs 21/41/48. Higher low: big 12/29/13 vs 23/41/40.
- Gap-down open on the signal day: big 27/39/40 vs 15/32/19, but bad 18/17/4 vs 12/7/11.
- Hammer, engulfing, inside/outside bar, NR7, double-bottom retest: under 25 trades in most periods, nothing stable.
- Down streak, lower lows, 7+ down days of 10, 52w low in the last 5 days, near the 20d low: bad and big move together.
- Washout score (red + no higher low + no reclaim + gap-down open, 0-4): 3-4 gives the biggest wins (41-56% big) and the most bad
  trades (15-19%). Higher variance, not better: as a filter (≥1/2/3) 48.6/47.7/48.2 vs base 49.0 on PIT10; as entry priority 49.3 (+0.3).

Entry-day action (only known after day 1, so only usable as an exit or a delayed entry):
- Day 1 closes green: bad 2/6/8%, big 28/47/45%; red day 1: bad 23/10/10%, big 7/18/10%. The strongest split found.
- Day 3 up 5%: big 56/68/63%, bad 0/2/0%.
- But early exits on it all lose in the mix: red trades recover. PIT10 2018+: d1 close below signal low 47.8, d1 down 3% 48.2,
  d3 below entry 44.1, d5 below entry 43.4, d5 down 5% 45.8, d10 below entry 43.5 (base 49.0).
- Enter at the day-1 close only if day 1 is green: 46.0/−42, 2024+ 25.9 vs 36.3 (skips too many winners).

Entry timing (all trades, same +20% / 21d bracket from the new entry):

| entry | PIT10 | PIT20 |
|---|---|---|
| day-1 open (base) | 49.0/−42 · 33.4 · 68.3 · 36.3 | 47.7/−45 · 37.4 · 53.7 · 46.8 |
| signal close | 48.1/−44 · 34.9 · 65.3 · 36.1 | 46.7/−47 · 38.6 · 50.9 · 46.7 |
| day-1 close | 51.3/−42 · 35.2 · 70.4 · 39.0 | 49.5/−44 · 39.8 · 55.3 · 48.5 |
| day-2 close | 51.2/−38 · 35.3 · 72.7 · 36.1 | 49.1/−40 · 39.7 · 58.3 · 43.8 |
| day-3 close | 51.7/−39 · 35.0 · 78.9 · 31.3 | 50.3/−42 · 40.5 · 64.7 · 39.1 |

Day-1 close is the only one ahead in every period, by ~2 pts; with a 20-day hold instead of 21 it is 50.4 / 48.4 and loses 2024+ on
PIT20 (45.1 vs 46.8). Fragile; the first day after the bounce is often a give-back, but not a rule to adopt yet.

Price-action exits on top of +20% / 21d (PIT10 2018+, day-1 open entry; top-10 trades' share of P&L):
trail 8% from best close 42.5 (28%); trail 12% 42.0; trail 8% once up 10% 47.7; close < prior 2-day low once up 5% 48.9;
first red close once up 10% 49.5 (2018-19 32.3 vs 33.4, 2024+ 38.0 vs 36.3); breakeven once up 10% 48.7. None beats the plain
bracket in every period; trailing stops cut the big wins. Same picture from the day-1 close entry.

Verdict: price action at the signal doesn't separate winners from losers out of sample; what it shows (washouts, day-1 colour)
moves bad and big trades together, and acting on it after entry costs the rebounds. The plain +20% / 21d bracket stays.

## Intraday price action and volume profile (intraday_pa.py, volume_profile.py)

Same no-hindsight setup: PIT top 100 playbook 2017+, mix = PIT top 10 / 20 book + playbook N=10, 2018+ CAGR/maxDD then
2018-19 | 2020-23 | 2024+. Cells n bad%/big% median, 2017-19 | 2020-23 | 2024+. Quintile edges from 2017-23.

Signal-day 5-min bars (Polygon, 451 of 464 days), features known by 15:50. None holds across periods:
- Time of the day's low (edges 9:30/9:35/10:10/13:55): low in the last ~2 hours big 29/40/53% but bad 6/15/6%; first 5 min 16/28/12.
- Bounce off the intraday low: top quintile (≥ +7.6%) big 61% in 2020-23, 11% in 2024+; flips.
- Last hour return: top quintile big 17/55/25; bottom quintile bad 11/12/21 and big 37/40/38.
- First 30 min return: worst quintile (≤ −1.9%) big 27/55/54%, bad 9/10/8: a weak open after the 4% day bounce rally but q2 doesn't follow.
- Close vs VWAP: lowest and highest quintiles both best (U-shape), differs by period.
- Volume share of the last hour / first 30 min, close location in the day's range: no monotonic or stable split.

Entry on day 1 instead of the open (then +20% / 21 sessions), mix PIT10 / PIT20 2018+ (2024+):
| entry | PIT10 | PIT20 |
|---|---|---|
| open (base, 5-min sample) | 49.2 (36.3) | 47.8 (46.8) |
| 10:00 | 49.6 (34.2) | 48.0 (44.3) |
| 30-min range breakout (fills 60%) | 48.0 (28.0) | 44.8 (34.5) |
| first 5-min close above VWAP | 49.9 (34.2) | 47.4 (41.8) |
| limit 2% below open (fills 55%) | 45.5 (32.8) | 44.4 (46.2) |
| 15:55 | 49.1 (34.2) | 47.1 (42.7) |
No intraday entry beats the open in 2024+. Confirmation entries (breakout, VWAP) miss the strongest gap-and-go trades; dip limits
fill the losers. The open stays.

Volume profile (60 sessions of daily bars, volume spread over each day's range, 50 bins): POC, 70% value area, supply over the close,
down-volume share, OBV over 20 sessions.
- Close vs POC is the one monotonic split: deepest quintile (≥ 30% under the POC) big 38/60/79%, bad 8/13/0%; top quintile
  (within ~9% of the POC or above it) big 22/20/13%, bad 13/12/10%.
- Outside the value area: big 19/39/39% vs inside 14/27/11%, bad 15/11/13 vs 11/6/6.
- Value-area position, supply above, down-volume share, OBV: flip between periods.
- POC rules in the mix (filter thresholds checked from 0% to 16%, not only the quintile edge):
| rule | trades | PIT10 2018+ | 2018-19 / 2020-23 / 2024+ | PIT20 2018+ | 2024+ |
|---|---|---|---|---|---|
| base | 464 | 49.0/−42 | 33.4 / 68.3 / 36.3 | 47.7/−45 | 46.8 |
| skip closes above the POC | 438 | 49.6/−42 | 32.6 / 67.4 / 39.5 | 48.1/−45 | 50.7 |
| only ≥ 3% under the POC | 423 | 51.2/−42 | 32.6 / 71.6 / 39.2 | 50.0/−45 | 51.7 |
| only ≥ 6% under | 392 | 51.4/−42 | 32.0 / 73.7 / 37.9 | 50.4/−44 | 50.5 |
| only ≥ 9% under | 360 | 51.4/−42 | 34.1 / 70.1 / 40.4 | 50.5/−44 | 54.1 |
| only ≥ 12% under | 328 | 50.4/−43 | 33.6 / 68.6 / 39.5 | 49.4/−45 | 53.4 |
| only ≥ 16% under | 270 | 50.0/−41 | 31.7 / 69.3 / 39.0 | 49.3/−43 | 53.6 |
| priority: deepest under POC first | 464 | 49.1/−44 | 34.1 / 67.6 / 36.9 | 47.8/−46 | 47.5 |

Verdict: the only price-action rule that survives every check here: skip playbook signals whose close is within ~3-12% of the
60-day POC (or above it). +1.4 to +2.8 pts 2018+ on both books, +1.6 to +7.3 pts out of sample 2024+, at every threshold; 2018-19 is
flat to −1.5, DD unchanged. It overlaps the drop-from-high split (a stock still near its heavy-volume price hasn't washed out),
but the drop quintiles flipped in 2024+ and the POC one didn't. Candidate: "≥ 9% under the 60d POC", worth a forward check.

## Toward Sharpe 2: overlays, diversification, regime switches (regime.py, regime2.py, regime3.py)

Goal: CAGR up, DD down, Sharpe ≥ 2 without hindsight. Core = PIT top 10 book + PIT 100 playbook N=10 filtered to ≥ 9% under the
60d POC: 51.6/−43 sh 1.30 (2018+); 2018-19 34.1/−20 sh 1.30 | 2020-23 70.7/−43 sh 1.48 | 2024+ 40.4/−36 sh 1.08.
Unfiltered 49.0/−42 sh 1.27. All overlays use yesterday's data; 0.1% per unit of exposure change; leverage paid at BIL.

Timing overlays on the core (best of each family, park asset in brackets):
| overlay | 2018+ | 2018-19 | 2020-23 | 2024+ |
|---|---|---|---|---|
| none | 51.6/−43 sh 1.30 | 34.1/−20 1.30 | 70.7/−43 1.48 | 40.4/−36 1.08 |
| vol target 20%, max 1x (GLD) | 37.9/−19 sh 1.48 | 23.4/−18 1.15 | 44.5/−19 1.67 | 39.5/−18 1.43 |
| vol target 30%, max 1.5x (GLD) | 50.5/−28 sh 1.40 | 30.1/−28 1.03 | 63.4/−24 1.64 | 48.5/−25 1.30 |
| vol target 40%, max 1.5x (GLD) | 59.4/−35 sh 1.35 | 33.2/−30 1.01 | 80.0/−31 1.63 | 52.7/−35 1.18 |
| mix equity > 20/50/100d avg | 24.6-38.1, sh 0.84-1.17 | | | |
| SPY > 200d / QQQ > 150d (BIL) | 37.2/−35 sh 1.13 / 36.9/−40 sh 1.10 | | | |
| VIX < 30 (BIL) | 44.9/−36 sh 1.26 | | | |
Vol targeting is smooth across 20-40% and 1x/1.5x and the only overlay that lifts Sharpe; trend filters on the mix's own equity,
SPY/QQQ and VIX all lose (whipsaw, late re-entry). Gold beats T-bills and TLT as the park asset at every setting.

Diversification (correlation of the core with GLD 0.11, TLT −0.07, IEF −0.06, managed futures DBMF/KMLM 0.19), monthly rebalance:
| blend | 2018+ | 2018-19 | 2020-23 | 2024+ |
|---|---|---|---|---|
| risk parity core + GLD | 26.1/−17 sh 1.45 | 12.5/−8 1.33 | 25.6/−17 1.43 | 36.9/−17 1.61 |
| same, levered to 20% vol (max 2x) | 33.8/−27 sh 1.48 | 23.2/−15 1.27 | 33.3/−27 1.40 | 42.1/−15 1.73 |
| risk parity core + GLD + MF | 17.2/−13 sh 1.51 | 11.1/−4 2.19 | 15.2/−13 1.31 | 24.4/−10 1.73 |
| fixed 50% core / 50% GLD | 32.6/−25 sh 1.42 | 20.9/−9 1.50 | 38.7/−25 1.52 | 32.9/−16 1.33 |
| risk parity core + GLD + TLT | 14.6/−21 sh 1.21 | | | |
| monthly switch to best 63d return/vol (1 or 2 streams) | 19.2/−33 sh 0.79, 16.8/−23 sh 0.94 | | | |
Split streams: PIT10 book alone 39.9/−35 sh 1.12; POC playbook alone (idle in BIL) 11.3/−18 sh 0.76 (N=10), 8.0/−14 sh 0.80 (N=20);
book/playbook correlation 0.06, but risk parity of the two is only 17.6/−19 sh 1.19 and levering it to a vol target makes it worse
(23.2-27.7/−36, sh 0.93-1.02: levered up in calm before the 2020 crash).

Verdict:
- Sharpe ≥ 2 is not reached without hindsight. The 2018+ ceiling is ~1.5 (vol targeting, risk parity with gold and managed
  futures); 2+ appears only in sub-periods (2018-19, 2024+), which is not a result.
- The core is the limit: the PIT book has Sharpe 1.1, the playbook 0.8, and the cheap diversifiers add ~0.2.
- Best CAGR + DD trade-off: vol target 40%, max 1.5x, park GLD: 59.4/−35 vs 51.6/−43 (sh 1.35 vs 1.30); better in 2020-23 and
  2024+, 2018-19 slightly worse (33.2/−30 vs 34.1/−20). Margin cost at BIL understates a broker's rate by ~1-2%/yr on the levered part.

### Sharpe 2 via new edges: options wheel + flagship small-cap book (2026-12-21)

Scripts: `backend/regime4.py` (wheel x mix), `regime5.py` (wheel + GLD/TLT/managed futures), `regime6.py` (+ flagship),
`regime7.py` (robustness). Streams, daily, 2020-03-02+ (wheel data starts there):
- wheel = QQQ wheel from `engine/experiments/wheel_flag_mix_daily.py` (pd 0.20, 7 DTE, mid fills, cap $208,623);
- mix = PIT10 momentum book + POC-filtered playbook (no hindsight);
- flag = survivorship-corrected US/CA small-cap flagship (daily book, `studies/flagship_history.json` with `exposure`).
Blends rebalance monthly with 0.1% turnover cost; leverage is fixed, borrowing at BIL. Columns: CAGR% / DD% / Sharpe.

Correlations (daily): wheel/mix 0.51, wheel/flag 0.39, mix/flag 0.31, GLD 0.13-0.29, MF 0.10-0.19.

| book | 2020-03+ | 2020-03..2023 | 2024+ | 2021+ |
|---|---|---|---|---|
| mix PIT10+POC | 52.7 / -35.7 / 1.27 | 62.9 / -29.7 / 1.40 | 40.4 / -35.7 / 1.08 | 42.4 / -35.7 / 1.17 |
| wheel | 31.4 / -10.5 / 1.85 | 33.4 / -10.5 / 1.93 | 28.9 / -9.3 / 1.74 | |
| flag | 83.2 / -28.3 / 1.67 | 75.8 / -28.3 / 1.56 | 93.2 / -26.5 / 1.83 | |
| wheel 90 / mix 10 | 34.1 / -11.5 / 1.88 | 36.9 / -9.4 / 1.98 | 30.6 / -11.5 / ~1.7 | |
| wheel 60/mix 10/GLD 20/MF 10, 25% vol target | 45.8 / -15.0 / 1.89 | 45.7 / -12.7 / 2.05 | 46.1 / -15.0 / 1.74 | |
| wheel 80 / flag 20 | 41.3 / -12.6 / 2.07 | 41.8 / -12.4 / 2.06 | 40.6 / -12.6 / 2.09 | |
| **wheel 70/mix 10/flag 20, 1.5x** | **68.3 / -22.0 / 2.03** | 71.3 / -18.9 / 2.05 | 64.5 / -22.0 / 2.01 | 52.6 / -22.0 / 1.89 |
| **wheel 45/mix 10/flag 15/GLD 15/MF 15, 1.5x** | **53.3 / -17.3 / 2.03** | 53.1 / -17.3 / 2.03 | 53.7 / -15.9 / 2.03 | 42.4 / -15.9 / 1.91 |
| wheel 70/mix 10/flag 20, 2x | 95.0 / -28.9 / 2.01 | 100.3 / -24.7 / 2.03 | 88.5 / -28.9 / 1.97 | |
| RP wheel+mix+flag+GLD | 38.9 / -17.3 / 2.06 | 34.8 / -17.3 / 1.82 | 44.3 / -8.9 / 2.40 | |

Other results (all saved in the scripts' output): wheel+mix vol-targeted 20/25% Sharpe 1.49-1.51; wheel+GLD(+MF)
risk parity 1.90-1.92 unlevered, lower once vol-targeted (vol targeting cuts Sharpe on every wheel blend); adding TLT
lowers Sharpe.

Robustness of the 1.5x blends:
- Weight grid (wheel/mix/flag, 1.5x): flag 0.20-0.30 with mix 0-0.1 gives Sharpe 2.00-2.03 (worst period
  1.98-2.03); flag 0.10 or mix 0.20 drops to 1.93-1.98. The plateau is narrow but not a single point.
- Tails, wheel 70/mix 10/flag 20: worst day -9.2%, worst month -8.0%, 24% negative months, best month +31.3%.
  Sharpe 2.03; 1.85 without the best 5 days, 1.71 without the best 10; 2.34 with the 10 best and 10 worst days cut.
  Years: 2020 +177% (Sh 2.90), 2021 +30 (1.45), 2022 +41 (1.46), 2023 +54 (2.86), 2024 +40 (1.60),
  2025 +83 (2.09), 2026 +70 (2.34). Rolling 252d Sharpe: min 0.03, median 2.20.
- Diversified (with GLD/MF): worst day -8.4%, worst month -7.2%, rolling 252d Sharpe min 0.34, median 2.23.

Verdict: against the mix on the same window, the wheel + flagship blend at 1.5x gives higher CAGR (68.3 vs 52.7),
lower DD (-22 vs -36) and Sharpe 2.03, with both periods >= 2.01. That is not certain. Without 2020 (the window
starts at the COVID low), Sharpe is 1.89-1.91. 3 of 7 years are below 1.65. The wheel and flagship settings were
picked in-sample by earlier studies. Treat the realistic Sharpe as about 1.9-2.0, not a safe 2+.
Before live use: 1.5x leverage on a cash-secured wheel needs margin, and wheel fills are mid quotes.

### Sharpe 2.5 on the live stack alone, no mixing (2026-12-21)

Goal (user): "reach sharpe 2.5 without mixing". Base = live stack "A+3D take 4x, wait" (wheel + held-shares put spread +
weekly double calendar 0.15 x3 + 2/8% put spread take 4x), daily equity `engine/.cache/stack_equity.csv` (copied from
the rotation-ckl-366d dump), 2020-03-02..2026-12-18. Columns: CAGR% / DD% / Sharpe; periods all | to 2023 | 2024+ | 2021+.

Stack variants already in the dump, Sharpe all | to 2023 | 2024+: wheel alone 1.82|1.91|1.71; A+3D base (mid) 2.33|2.50|2.12;
take 3x 2.23|2.28|2.18; **take 4x 2.36|2.53|2.17**; take 5x 2.33|2.49|2.15; take 6x 2.33|2.50|2.13; held spread x0.5
2.36|2.47|2.22; held spread x1.5 2.35|2.57|2.11. Plateau 2.23-2.36; 2024+ never above 2.22.

**Exposure guards** (`backend/stack_guard.py`; signal on the prior close, exposure cut to w, rest in BIL, 0.2% cost per unit
of exposure change; shortcut: splice on daily returns, a real cut means closing option legs):
- stack 44.9/-11.0/2.36 | 46.8/-7.3/2.53 | 42.5/-9.2/2.17 | 38.0/-11.0/2.24.
- Stack daily mean/std/Sharpe by prior-day quintile. QQQ 5d vol: 0.01-0.11 +5bp/1.02, 0.11-0.16 3.22, 0.16-0.21 3.98,
  0.21-0.29 0.35, 0.29+ 3.25. VIX: <15.5 0.54, 15.5-17.5 1.55, 17.5-20.6 2.87, 20.6-25.3 4.44, 25.3+ 2.69.
  VIX/VIX3M: <0.84 0.63, 0.84-0.87 2.67, 0.87-0.90 2.00, 0.90-0.95 2.87, 0.95+ 3.29. The stack earns most in stress.
- High-vol guards lose: QQQ 5d vol >0.25/0.30/0.35/0.40/0.50 to 0.5x: Sharpe 2.25/2.23/2.33/2.36/2.39; to 0x worse
  (1.65 at >0.25). VIX>25/30/35 also no gain.
- VIX/VIX3M >1.05 to 0.5x: 42.6/-11.0/2.47 | 44.7/-7.3/2.68 | 39.9/-9.2/2.23 | 36.7/-11.0/2.29 (to 0x: 2.43). >1.0 to 0x 2.11,
  >1.1 to 0.5x 2.39. Best of the grid, but one threshold, gain mostly pre-2024; not adopted.
- Own drawdown < -3/-5/-7% to 0.5x: 2.10/2.25/2.29. Refuted.

**VIX-level sizing** (`backend/stack_vix.py`, same splice, leverage borrowed at BIL). Stack by prior VIX, Sharpe to 2023 | 2024+:
VIX <14 1.28|0.73, 14-16 5.49|-0.77, 16-18 1.04|2.47, 18-20 1.72|3.60, 20-25 3.56|5.75, 25-30 1.26|4.86, 30+ 4.20|2.18.
Buckets flip between periods, so level rules are noise:
- VIX<14/15/16/17 to 0.5x: Sharpe 2.36/2.36/2.37/2.33 (DD improves to -7.5..-8.0, CAGR -1.8..-4.9 pts); to 0x 2.15-2.32.
- Cut calm + 1.5x above: VIX<15 0.5x, 15-35 1.5x: 60.8/-11.1/2.30 (2024+ 2.08); 2x everywhere above 15: 91.9/-14.9/2.25.
- w = VIX/20 clipped at 1.5 / 2.0: 2.14 / 2.03.
Verdict: no market-state rule takes the stack alone to 2.5; best 2.47 with 2024+ at 2.23.

**Leg-size grid, wheel with main's bug fixes** (`engine/experiments/stack_sharpe_grid.py`, read by `backend/stack_grid_read.py`,
full table `engine/reports/stack_leg_grid.md`). Main's wheel fixes (equity booked before next-session fills, old wing cashed
on roll) needed two re-anchored patches in `wheel_ideas_batch6.py`. Grid: calendar count c 2-6 x held spread a 1.0/1.5 x put
spread (take 4x) m 0/1/2. Rerun of the stack equals the old c3 a1.0 m1: base is now 45.8/-11.0/2.32 (was 2.36).
- The put spread is the Sharpe leg: m0 1.94-2.05, m1 2.26-2.35, m2 2.31-2.41 (all periods). More calendars add CAGR and DD,
  Sharpe flat (c2 to c6 at a1.5 m2: 2.34 to 2.41, DD -10.7 to -16.7).
- Pick on IS (to 2023): c4 a1.5 m2, IS 2.49, OOS (2024+) 2.29; all 51.8/-13.7/2.40, 2021+ 2.23.
- Best all-period 2.41 (c5/c6 a1.5 m2); best OOS 2.36 (c5 a1.0 m2). No cell reaches 2.5 in any period but IS.
Verdict: leg sizes plateau at 2.4; m is at the grid edge (m2 best), so m3/m4 is the next test.

**Grid edge test** (`engine/experiments/stack_sharpe_grid2.py`, c 3-5 x a 1.0/1.5/2.0 x m 2/3/4, table appended to
`engine/reports/stack_leg_grid.md`). m peaks at 2: m3 Sharpe 2.04-2.25, DD -16..-18; m4 1.64-1.79, DD -25..-29.
a2.0 lifts IS only: IS pick c4 a2.0 m2 IS 2.54, OOS 2.25, all 56.2/-15.2/2.41. Best all 2.42
(c5 a2.0 m2, OOS 2.29). Verdict: refuted; leg sizes cap at 2.4 all-period, 2.36 OOS.

**VIX/VIX3M guard on the leg-grid winners** (`backend/stack_ts.py`, prior-close signal, cut to w, rest in BIL, 0.2% per unit
change; thresholds 1.0/1.025/1.05/1.075/1.1 x w 0.5/0.25 on c3a1.0m1, c4a1.0m2, c5a1.0m2, c4a1.5m2, c5a1.5m2, c4a2.0m2; full
output `engine/reports/stack_ts_guard.txt`).
- Base c3 a1.0 m1: 2.32 to 2.33-2.39 (>1.05 0.5x: 43.0/-11.0/2.39, IS 2.50, OOS 2.24). DD unchanged at -11.0.
- Best all-period 2.45 (c5 a1.5 m2, >1.05 0.5x: 50.8/-15.2, IS 2.53, OOS 2.34, 2021+ 2.23). Best OOS 2.44 (c4 a1.0 m2, >1.075
  0.5x, all 2.42). >1.0 always loses; 0.25x below 0.5x.
- Gain over the unguarded cell +0.01..+0.07, mostly IS; neighbours (1.025-1.075) within 0.05.
Verdict: refuted for 2.5. Ceiling of the stack alone with its own levers + market-state rule: about 2.45 all-period, 2.3-2.4
in 2024+, 2.2-2.3 in 2021+ (2021+ below all-period in every cell).

**Market-state gates on leg entries** (`engine/experiments/stack_gate_grid.py`, VIX / VIX3M from FRED VIXCLS / VXVCLS on the
prior close; calendars opened only on gated weeks, put spread bought only on gated F3 days; c4a1.0 and c5a1.5, m2; table
`engine/reports/stack_gate.md`).
- **Calendars only when VIX > 15** is the one gate that helps: c5 a1.5 55.4/-11.2/**2.50** | IS 2.65 | OOS 2.31 | 2021+
  2.33 (ungated 2.41, DD -15.2); c4 a1.0 48.5/-10.7/2.45 (ungated 2.38). DD drops 2-4 pts in both. Matches the VIX buckets:
  the stack is weak below VIX 15.
- VIX 15-30 calendars: 2.45 / 2.40 (cutting high-VIX weeks hurts). VIX/VIX3M < 1.0 / 0.95 and VIX < 25 calendars: 2.29-2.36,
  worse.
- Put spread gates: VIX < 25 neutral to slight gain with cal VIX>15 (2.48, OOS 2.34); VIX < 20, VIX > 15, VIX/VIX3M < 1.0 all
  lose (2.04-2.33).
Status: 2.50 all-period is reached on one cell, OOS 2.31; threshold neighbours next.

**Calendar VIX-gate neighbours** (`engine/experiments/stack_gate_grid2.py`, calendars opened only when prior VIX > 13/14/15/
16/17/18/20; c4a1.0, c5a1.0, c5a1.5, c6a1.5; m2; put spread every F3 day or only VIX<25; table appended to
`engine/reports/stack_gate.md`; tails `backend/stack_pick.py`, output `engine/reports/stack_pick.txt`).
- Plateau, not a lucky threshold. c6 a1.5, Sharpe all | IS | OOS: VIX>13 2.52|2.60|2.42, >14 2.50|2.66|2.30, >15 2.52|2.67|2.33,
  >16 2.52|2.69|2.31, >17 2.48|2.59|2.33, >18 2.48|2.66|2.24, >20 2.34|2.56|2.02. c5 a1.0: 2.43-2.48 over VIX 13-18.
  Gating above 18 throws away good weeks (OOS 2.02 at 20).
- c6 a1.5, VIX>13: 58.4/-12.0/**2.53** | 59.8/-11.8/2.61 | 56.8/-12.0/2.42 | 2021+ 50.0/-12.0/2.35. Plus VIX/VIX3M>1.075 cut
  to 0.5x: 55.2/-12.0/**2.56** | 2.61 | **2.49** | 2.38. Plus >1.05: 2.57 all, OOS 2.44.
- With the VIX/VIX3M guard every plateau cell is 2.55-2.57 all-period (VIX>13/15/16, c6 a1.5, spread all or VIX<25).
- Tails (c6 a1.5 VIX>13): worst day -7.2%, best +10.1%; Sharpe without best 5 / 10 days 2.38 / 2.23; best+worst 10 cut 2.75;
  worst month -7.0%, 26% negative months; rolling 252d Sharpe min -0.22, median 2.25.
- Years: 2020 +104% (3.57), 2021 +3% (0.31), 2022 +111% (3.45), 2023 +36% (2.64), 2024 +3% (0.26), 2025 +81% (3.14),
  2026 +103% (3.42). Two flat years (2021, 2024); the Sharpe comes from 5 strong years.
- c6 is the top of the tested calendar counts again (c5 a1.5 VIX>15 2.50).
Verdict: Sharpe 2.5 is reached on the stack alone over 2020-03..2026 (2.50-2.53 gate only, 2.55-2.57 with the VIX/VIX3M cut),
on a plateau of thresholds. Not reached in any sub-period but IS: 2024+ 2.30-2.49, 2021+ 2.34-2.39, without the best 5 days
2.37. Treat it as 2.5 full-period, about 2.35-2.4 going forward. shortcut: the VIX/VIX3M cut is a splice on daily returns.

**Pre-live check of "calendars only when VIX > 13" (2026-12-22): the 2.5 does not survive main's bug fixes**
(`engine/experiments/stack_vix13_check.py`, raw table `engine/reports/stack_vix13_check.txt`, scored with
`backend/stack_grid_read.py engine/.cache/stack_vix13.csv`). User picked c6 a1.5 m2 VIX>13 (58.4/-12.0/2.53), asked to check
before going live: VIX>13 gate at the live sizes, and the gap / margin of the bigger legs.
- (Wrong, see next entry: the copied lines did not change.) Main's fix to `wheel_leads_combo.py` (called-away shares leave at d's close, expiry-day quotes from the raw chain, 3x size
  on a -1% open) added 2 lines; every stack script slices it by line (`L_[91:123]`) and crashed. Re-sliced to `L_[93:125]` in
  the 10 scripts. All stack grids from 2026-12-21 ran on the pre-fix file.
- Same reader, all-in 1x, all | IS | OOS | 2021+ Sharpe (CAGR / DD for all):

| variant | all CAGR / DD / Sharpe | IS | OOS | 2021+ |
|---|---|---|---|---|
| c3 a1 m1 cal all (live) | 36.4 / -11.2 / 2.01 | 2.24 | 1.73 | 1.81 |
| c3 a1 m1 cal VIX>13 | 37.3 / -10.1 / 2.07 | 2.31 | 1.76 | 1.89 |
| c4 a1 m2 cal VIX>13 | 39.1 / -19.4 / 2.08 | 2.26 | 1.83 | 1.85 |
| c5 a1.5 m2 cal VIX>13 | 44.0 / -20.7 / 2.13 | 2.34 | 1.85 | 1.88 |
| c6 a1.5 m2 cal VIX>13 | 46.4 / -22.1 / 2.16 | 2.35 | 1.91 | 1.90 |
| c6 a1.5 m2 cal all | 44.5 / -22.1 / 2.05 | 2.20 | 1.84 | 1.77 |
| pre-fix c6 a1.5 m2 VIX>13 (stack_gate2.csv) | 58.4 / -12.0 / 2.53 | 2.61 | 2.42 | 2.35 |

- The VIX>13 calendar gate still helps at every size (+0.06 to +0.11 Sharpe, DD same or better), live sizes included.
- The bigger legs no longer pay: m2 doubles the DD (-10 to -19/-22, IS) for +0.01 to +0.09 Sharpe. The whole stack lost
  ~0.3-0.4 Sharpe from the fix (live c3 a1 m1: 2.32 pre-fix, 2.01 now); which of the three fixes does it is not split out.
- Gap, 1.25x stack, worst day 2026-06-30: -20% gap costs -23.1% of equity at live sizes, -31.1% for c6 a1.5 m2;
  equity left 55.8% vs 28.1% maintenance (live), 44.3% vs 29.6% (c6 a1.5 m2). Peak need 1.16x vs 1.23x equity, days
  over the cash cap 16.4% vs 26.5%. shortcut: the gap charges 1% of equity per calendar.
Verdict: refuted for going live. Sharpe 2.5 from the stack alone is gone on fixed code (best 2.16). Keep the VIX>13 calendar
gate at the live sizes (2.01 to 2.07, DD -11.2 to -10.1); don't raise c / a / m.

**Why the stack lost ~0.35 Sharpe after main's fixes: expiry-day roll fills (2026-12-22)** (`engine/experiments/wheel_expiry_roll.py`,
output `engine/reports/wheel_expiry_roll.txt`). Correction to the entry above: the copied lines of `wheel_leads_combo.py` did not
change; the drop is in the wheel itself (wheel alone 31.5/-10.5/1.77 to 25.9/-10.5/1.55, OOS 1.68 to 1.29).
- Cause: `fquote` (eb7228d). A put rolled on a fall is bought back the next session; when that session is expiry day the old
  `quote` had no surface row, so the roll was skipped and the put settled. Now it is bought back at the raw chain's ask: 96 rolls
  instead of 64. Main's 9eaf76b changed `wheel_live.py` the same way (it used to skip it).
- Rule "don't roll a put that expires next session" (`roll_if`) on current code gives back the old wheel exactly: 31.50/-10.48/1.77,
  IS 1.83, OOS 1.68, 2021+ 1.69 (same as fquote reverted).
- Not a steady cost saving: daily return gap rule minus current sums to +30 pts, of which 2026 +21.2, 2021 +8.0, 2022 +1.8,
  2023-2025 -0.3/-0.3/-0.5. 906 days differ (paths diverge); top 5 days are 25% of it, one of them -2.35.
Verdict: the 2.53 stack rested on this rule, and the rule's gain is two years (2021, 2026) of path luck, flat 2022-2025. Not
adopted; the old 2.5 is not recoverable honestly this way. Next: re-run the leg and VIX-gate grids on the fixed wheel.

**Expiry-day roll rule adopted (user, 2026-12-22): the stack is back to Sharpe ~2.5** (supersedes "Not adopted" above).
User: "letts put expires and wait the next day to sell a new put is fine". A put whose roll buy-back would land on its
expiry day is left to expire: `engine/experiments/wheel.py` roll condition, `engine/live/wheel_live.py` (buy-back only when
`exp > today`; on expiry day it waits for settlement and sells the next session). Re-ran on the new wheel
(`wheel_expiry_roll.py`, `stack_sharpe_grid`, `stack_gate_grid2`, `stack_vix13_check.py`; reader `backend/stack_grid_read.py`):

| variant | all CAGR / DD / Sharpe | IS | OOS | 2021+ |
|---|---|---|---|---|
| wheel alone | 31.5 / -10.5 / 1.77 | 1.83 | 1.68 | 1.69 |
| c3 a1 m1 cal all (live) | 45.4 / -11.2 / 2.31 | | | |
| c3 a1 m1 cal VIX>13 | 46.3 / -9.2 / 2.37 | 2.48 | 2.23 | 2.25 |
| c5 a1.5 m2 cal VIX>13 | 55.2 / -11.2 / 2.49 | 2.60 | 2.35 | 2.32 |
| c6 a1.5 m2 cal VIX>13 | 57.8 / -12.0 / 2.51 | 2.61 | 2.39 | 2.33 |
| c6 a1.5 m2 cal all | 55.7 / -17.1 / 2.40 | | 2.32 | |
| c6 a1.5 cal VIX>15 (gate2) | 57.3 / -12.2 / 2.51 | 2.67 | 2.29 | 2.31 |
| c6 a1.5 cal VIX>16 (gate2) | 56.9 / -11.9 / 2.51 | 2.69 | 2.27 | 2.33 |
| c6 a1.5 cal VIX>18 (gate2) | 53.3 / -10.0 / 2.47 | 2.67 | 2.20 | 2.28 |

- The pre-fix 2.53 is reproduced (2.51); the VIX gate is a plateau 13-18, not a single lucky threshold.
- Gap (raw `engine/reports/stack_vix13_check.txt`), -20% gap at 1x / 1.25x: live sizes VIX>13 -23.3% / -33.6% of equity,
  equity left 58.0% vs 27.6% maintenance; c6 a1.5 m2 VIX>13 -31.4% / -41.9%, equity left 47.6% vs 29.0%.
- Caveats: the rule's gain is mostly 2021 (+8 pts) and 2026 (+21 pts), flat 2022-2025 (`wheel_expiry_roll.md`); backtest sells
  the new put at the expiry close, live the next session (not modeled); no unit test for the expiry-day branch.
- Cash need (`stack_vix13_check_raw.txt`, need peak / days over equity + 1 put): wheel alone 1.03x / 0.0%, the only row
  without borrowing. Every a1.0 row 1.16x / 24.9%, every a1.5 row 1.23x / 34.2%. Need moves only with a (held-shares put
  spread size; the wheel itself is 1x in every row); c and m don't change it (calendars and spreads use spread margin).
Verdict: adopted by user decision. Go live with c3 a1 m1 + calendars only when VIX > 13 (2.37, DD -9.2); c6 a1.5 m2 only
if margin allows a -31% (1x) to -42% (1.25x) hit on a -20% gap.

**Stack cash need with the debits counted (2026-12-22): the m2 / big-c rows were understated** (`engine/experiments/stack_cash_need.py`,
`engine/reports/stack_cash_need.txt`). stack_realism's need() counted wheel puts / shares + held-shares put spread widths
only; the monthly 2/8% put spread debit (m) and the calendar debits (c) are cash too. Added m × the open spread's logged
debit and c × 1% (calendar debit; shortcut: every day, upper bound).

| variant | peak need before | + debits | days over cap before | + debits |
|---|---|---|---|---|
| wheel alone | 1.03x | 1.03x | 0.0% | 0.0% |
| c3 a1 m1 (live, all / VIX>13) | 1.16x | 1.20x | 24.9% | 34.8% |
| c4 a1 m2 | 1.16x | 1.22x | 24.9% | 38.1% |
| c5 a1.5 m2 | 1.23x | 1.31x | 34.2% | 43.9% |
| c6 a1.5 m2 | 1.23x | 1.32x | 34.2% | 48.4% |

- Spread debit while open: 1.08% of equity per m. The VIX gate doesn't change need (calendars counted every day).
- Returns are unchanged: the all-in path already pays margin interest on calendar + spread debits on share-held days.
Verdict: confirmed understated. c6 a1.5 m2 borrows on about half the days (peak 1.32x); live sizes 1.20x, 35% of days.

**New stack + 4%-day swing sleeve + shell short book (2026-12-22): Sharpe 2.8-3.1, OOS 2.5-2.8** (`engine/experiments/swing_wheel/stack_mix_new.py`;
user: "we havent mixed our 4% technique and other tchnique in there"). Same blend as stack_sleeve_shells.py, on the new stack
(expiry-day roll rule, calendars only when VIX > 13, `engine/.cache/stack_vix13.csv`). Sleeve: 4%-day pullback10 trades, 5 x 6%,
funded from the stack while open. Shells: auditor_scan shell shorts, $5+, SPY hedged, 2% a trade (trades copied from
rotation-ckl-366d). shortcut: daily rebalance; bars pinned to the 2026-12-20 cache (EODHD 402). CAGR / Sharpe / DD, full | IS 2020-23 | OOS 2024+:

| row | c3 a1 m1 VIX>13 (live sizes) | c6 a1.5 m2 VIX>13 |
|---|---|---|
| stack alone | 46.4 / 2.37 / -9.2 \| 48.6 / 2.48 \| 43.6 / 2.23 | 57.9 / 2.51 / -12.0 \| 59.8 / 2.61 \| 55.4 / 2.39 |
| + sleeve | 49.5 / 2.47 / -9.8 \| 52.8 / 2.57 \| 45.3 / 2.33 | 60.7 / 2.66 / -12.0 \| 63.9 / 2.79 \| 56.7 / 2.50 |
| + sleeve + shells 20%, fee 0% | 48.5 / 2.85 / -7.6 \| 55.5 / 3.08 \| 40.0 / 2.53 | 57.5 / 3.02 / -8.8 \| 64.6 / 3.27 \| 48.9 / 2.68 |
| + sleeve + shells 30%, fee 0% | 47.9 / 2.96 / -8.0 \| 56.7 / 3.19 \| 37.4 / 2.64 | 55.8 / 3.13 / -9.5 \| 64.7 / 3.37 \| 45.0 / 2.79 |
| + sleeve + shells 20%, fee 20% | 46.9 / 2.76 / -7.6 \| 53.1 / 2.97 \| 39.2 / 2.49 | 55.8 / 2.94 / -9.4 \| 62.0 / 3.16 \| 48.0 / 2.65 |
| + sleeve + shells 30%, fee 20% | 45.4 / 2.82 / -8.4 \| 53.0 / 3.01 \| 36.2 / 2.56 | 53.1 / 3.00 / -10.4 \| 60.8 / 3.20 \| 43.7 / 2.72 |

- Correlation to the stack: sleeve 0.29 (live sizes) / 0.15 (c6), shells 0.04 / 0.03.
- 30% shells fee 20% by year, live sizes: 2020 51.6, 2021 39.8, 2022 70.4, 2023 41.2, 2024 9.5, 2025 45.2, 2026 56.6;
  c6 a1.5 m2: 60.9, 32.8, 101.4, 43.4, 7.0, 56.9, 74.1. Every year positive; 2024 weakest.
- The shells lift Sharpe and cut DD but cost CAGR OOS (-6 to -12 pts): the shell book is weaker in 2024+ than 2020-23.
- The sleeve adds +0.10 to +0.15 Sharpe and +3 CAGR, IS and OOS.
Verdict: the mix restores Sharpe ~3 on the new stack (c6 a1.5 m2 + sleeve + shells 30% fee 20%: 53.1 / 3.00 / -10.4, OOS 2.72);
live sizes 45.4 / 2.82 / -8.4 (OOS 2.56). Open risks: the shell book (fewer, weaker trades 2024+) and its borrow fee (0-20% tested).

### No blending: 100% in one book, switched monthly (`backend/switch_books.py`)

Same three books. Each month's first session puts all equity in one book, chosen from data through the prior day. Switch cost 0.2%. A switch joins the book's running equity (shortcut, see the docstring). IS 2020-03..2023, OOS 2024+. Rules tested:
- best trailing 1/2/3/6/12-month return or Sharpe, among wheel/momentum or all three;
- momentum (or wheel) while QQQ is above its 50/100/150/200d average, else wheel (or crash-bounce);
- momentum only while QQQ is above its 100/200d average AND the momentum book is above its own 50/100/200d average, else wheel.

| rule | 2020-23 CAGR/DD | 2024+ CAGR/DD | full CAGR/DD | 5 best months removed | worst year | worst month |
|---|---|---|---|---|---|---|
| **wheel only** | 33.2 / -9 | 28.9 / -10 | **31.3 / -10** | 20.5% | +12% | -5% |
| momentum only | 55.4 / -25 | 22.0 / -35 | 39.9 / -35 | 16.1% | -21% | -19% |
| crash-bounce only | 20.2 / -21 | 24.8 / -12 | 22.2 / -21 | 12.7% | +4% | -8% |
| mom if QQQ>200d else wheel | 69.4 / -25 | 16.8 / -40 | 44.1 / -40 | 21.7% | -19% | -19% |
| mom if QQQ>200d & mom curve>200d else wheel | 68.1 / -25 | 18.0 / -35 | 44.1 / -35 | 21.7% | -18% | -19% |
| best trailing 12m Sharpe, wheel/mom | 30.0 / -9 | 31.5 / -35 | 30.6 / -35 | 17.5% | +6% | -19% |
| best trailing 1m Sharpe, wheel/mom | 38.9 / -18 | 19.3 / -21 | 30.0 / -21 | 12.8% | +5% | -20% |
| wheel if QQQ>50d else crash-bounce | 32.1 / -21 | 21.7 / -14 | 27.5 / -21 | 17.5% | +18% | -8% |

Every switch that ever moves into momentum keeps its -19% months. Those came while QQQ was above every average and the momentum book was above its own curve (2024-12 to 2025-05, QQQ -5% at the trough), so no switch steps out in time. Switches into crash-bounce add its -21%. Momentum-on-trend switches post 44% CAGR on the full window, but that is 2020-23 only (69%): 2024+ OOS falls to 17-18% with -35 to -40% DD. Refuted.

**All-in verdict: wheel only, 31.3% / -10%, worst year +12%, worst month -5%.** Against the 60/20/20 blend it cuts DD by 4 pts but gives up 1 pt of CAGR. No all-in rule beats it on both. The CAGR edge of the blends (32.3-33.4%) needs holding several books at once.

## Momentum above QQQ's 200d, pullback buying below it (`backend/pullback.py`)

### The pullback sleeve alone (QQQ, 1999-2026, only on days QQQ closed below its 200d)
Signal at the close, entry at the close (MOC, ~15:50), 0.02% per side, flat once QQQ is back above its 200d. IS 1999-2012 (2000-02 and 2008 bear markets), OOS 2013+.
Holding QQQ while it is below its 200d: IS -23% total, DD -73%; OOS +63%, DD -28%. All 20 entry/exit pairs (RSI(2)<10/<5, 3 down closes, IBS<0.2, 10d low × exits close>SMA5, RSI(2)>70, first up close, IBS>0.8) are positive in both IS and OOS at 1x.

| rule (1x) | trades | win | top-5 trades' share of profit | IS total / DD | OOS total / DD | time in market |
|---|---|---|---|---|---|---|
| **3 down closes / close > SMA5** | 129 | 76% | 26% | +258% / -28% | +61% / -8% | 6% |
| RSI(2)<5 / close > SMA5 | 81 | 75% | 38% | +241% / -24% | +42% / -9% | 4% |
| RSI(2)<5 / first up close | 90 | 79% | 39% | +171% / -12% | +49% / -7% | 2% |
| 3 down closes / IBS>0.8 | 137 | 71% | 33% | +216% / -31% | +53% / -10% | 6% |

At 3x (TQQQ-like daily reset): 3 down / SMA5 is IS +1939% with DD **-65%** and OOS +262% with DD -23%. 3x carries real 2000/2008-style risk.

### The plan (2020-03 to 2026-12): momentum book (PIT top 10) while QQQ closed above its 200d yesterday, else the other sleeve, 0.2% per regime switch

| below-200d sleeve | CAGR | DD | 2020-23 | 2024+ | 5 best months removed | worst year | worst month |
|---|---|---|---|---|---|---|---|
| cash | 39.0% | -35% | 54.3 / -25 | 21.4 / -35 | 15.4% | -22% | -19% |
| wheel | 52.5% | -40% | 70.6 / -25 | 32.0 / -40 | 25.7% | -13% | -19% |
| pullback 1x | 47.0% | -35% | 66.5 / -25 | 25.1 / -35 | 22.0% | -17% | -19% |
| pullback 2x | 54.8% | -35% | 78.6 / -25 | 28.6 / -35 | 28.4% | -11% | -19% |
| **pullback 3x** | **62.0%** | **-35%** | 90.1 / -30 | 31.7 / -35 | **34.4%** | **-6%** | -19% |

From 2018-06 (adds the 2018 Q4 sell-off): pullback 3x 59.7% / -35%, 2x 52.6% / -35%, 1x 45.1% / -35%. The wheel's equity starts 2020-03, so it cannot be compared there.
Verdict: below the 200d, pullback 2x-3x beats the wheel on CAGR, DD and every tail measure, while 2024+ is a tie (3x 31.7% vs the wheel's 32.0%). The -35% is all the momentum book's (2024-12 to 2025-05); the pullback sleeve is in the market only 6% of days. Risk: 3x's long-history DD is -65% (1999-2012), so 2x (TQQQ at 2/3 size, or QLD) is the safer pick.

### Per-name take profit in the momentum book, +10..50% (user ask, `mom_pit.py tp()`)
A name is sold at the close once it is up k from its entry close and stays in cash until a later month re-picks it. Note: yfinance re-download on 2026-12-21 moved the momentum book to 37.2% / -38% (from 39.9% / -35%); the rows below are all on the new download.

| momentum variant | alone CAGR / DD | 2024+ | >200d else wheel | >200d else pullback 2x |
|---|---|---|---|---|
| hold to rebalance | 37.2 / -38 | 18.5 / -38 | 49.7 / -43 | 51.9 / -38 |
| TP 10% | 14.9 / -35 | 4.0 / -35 | 25.4 / -37 | 27.3 / -34 |
| TP 20% | 29.0 / -34 | 14.5 / -34 | 40.7 / -40 | 42.8 / -35 |
| TP 30% | 29.6 / -35 | 18.8 / -35 | 41.4 / -40 | 43.5 / -35 |
| TP 40% | 37.6 / -34 | 20.9 / -34 | 50.1 / -40 | 52.4 / -35 |
| TP 50% | 34.5 / -34 | 22.6 / -34 | 46.7 / -40 | 48.9 / -35 |

Take profit cuts DD by only 3-4 pts (-38 to -34/-35), and 10-30% gives up big CAGR (it sells the winners that make momentum work). 40% roughly ties holding, but the ranking is not monotonic (30% loses, 40% wins, 50% loses), so read it as noise. Refuted: momentum's -35% is a fall from peak on names still held, not unbanked profit.

## Cutting the plan's drawdown without losing CAGR (`backend/pullback.py`, momentum CSV re-downloaded 2026-12-21: momentum alone 37.2% / -38%)

Baseline plan: momentum (PIT top 10, top 2 by 126d) while QQQ closed above its 200d yesterday, else the 3-down-closes pullback at 2x. 2020-03..2026-12: **51.9% / -38%**, 2024+ 25.0% / -38%, worst year -15% (2025), worst month -19%. 2018-06+: 48.9% / -38%.
Its drawdowns: 2024-12..2025-03 -38% (QQQ -12%), 2026-10..11 -34% (QQQ -20%), 2022-01..02 -34% (QQQ -18%), 2020-02..03 -30%, 2018-09..2019-08 -26% (QQQ -2%). Two-stock concentration falls about 2x as hard as QQQ.

Refuted (all 2020-03+, plan with pullback 2x):
- **Per-name fixed stop** 5/10/15/20/25% from entry: 47.8/-40, 40.0/-45, 43.7/-42, ~/-40s, 48.7/-42. Sells dips that bounce; DD gets worse.
- **Per-name trailing stop** 5..25% from the high since entry: 28-47% CAGR, DD -34..-42. Cuts the winners.
- **Book-level stop** (momentum off once the book is x below its 63d high, 8-20%): 21-45% CAGR, DD -35..-56; whipsaw.
- **Faster momentum gate** (QQQ above 200d AND above SMA/EMA 20/50/100, pullback whenever off): CAGR 39.7-44%, DD -31..-36 on 2020+, but 2018+ DD up to -48.
- **Per-name take profit** 10-50%: see above.

**Works: volatility-scaled momentum** (Barroso & Santa-Clara style). Momentum sleeve exposure = 30% / its 20d realised vol (lagged a day), capped, borrowed part pays 6%/yr, 0.1% on exposure changes. Pullback 2x below 200d unchanged.

| momentum sleeve | 2020-03+ CAGR / DD | 2020-23 | 2024+ (OOS-like) | 2018-06+ | worst year | worst month | 5 best months removed | avg exposure |
|---|---|---|---|---|---|---|---|---|
| raw (baseline) | 51.9 / -38 | 76.6 / -34 | 25.0 / -38 | 48.9 / -38 | -15% | -19% | 25.6% | 1.00x |
| vol 30%, cap 1x | 45.9 / -31 | 63.3 / -27 | 26.1 / -31 | 44.3 / -31 | -1% | -15% | 24.9% | 0.78x |
| vol 30%, cap 1.25x | 49.2 / -31 | 66.9 / -27 | 29.0 / -31 | 48.0 / -33 | +1% | -15% | 26.1% | |
| **vol 30%, cap 1.5x** | **50.2 / -31** | 67.4 / -27 | **30.6 / -31** | **49.3 / -38** | **+1%** | **-15%** | 25.8% | 0.84x |
| vol 30%, cap 2x | 52.0 / -31 | 67.8 / -27 | 33.6 / -31 | 50.2 / -42 | +3% | -15% | 25.4% | 0.85x |
| vol 40-50%, cap 1.5-2x | up to 69% / -43 | | | 2018+ DD to -56 | | -24% | | 1.1-1.3x |

Yearly, baseline vs vol 30% cap 1.5x: 2018 +4 / +1, 2019 +25 / +32, 2020 +235 / +201, 2021 +42 / +41, 2022 +22 / +27, 2023 +106 / +94, 2024 +96 / +66, **2025 -15 / +1**, 2026 +17 / +31.
Drawdown episodes, vol 30% cap 1.5x: 2018-09..2019-08 **-38%** (QQQ -2%; baseline -26%: leverage after a calm stretch, then the momentum names fell), 2026-10..11 -31%, 2024-12..2025-03 -30% (baseline -38%), 2021-11..2022-02 -27%, 2021-01..05 -24%.

**Pick: vol-scaled momentum, 30% target, cap 1.5x.** CAGR holds (2018+ 49.3% vs 48.9%; 2024+ 30.6% vs 25.0%; 2020+ 50.2% vs 51.9%, -1.7 pt, giving back part of 2020/2023/2024's best runs). DD 2020+ goes -38 to -31. Worst year -15% to +1%, worst month -19% to -15%. Not a cure: the 2018-19 episode deepens to -38%, so the 2018+ max DD is unchanged. If that matters more than CAGR, cap 1.25x: 2018+ 48.0 / -33. Needs margin up to 1.5x on the momentum sleeve. Still no mixing: one sleeve at a time, the momentum sleeve's unused part sits in cash.

### Grid: vol target × window × cap × downside-vol × pullback leverage (`env VGRID=1 python pullback.py`)

320 settings: target 30-50%, window 20/40/60/120d, cap 1/1.25/1.5/2x, total or downside (semi-deviation ×√2) vol, pullback 2x/3x. Filter: CAGR ≥ baseline AND DD at least 3 pts better, in both 2020-03+ and 2018-06+. **7 of 320 pass, all with pullback 2x** (thin; selection risk noted).

| setting | 2020-03+ | 2018-06+ | 2018-06..2022 | 2023+ |
|---|---|---|---|---|
| baseline (raw momentum, pullback 2x) | 51.9 / -38 | 48.9 / -38 | 55.2 / -34 | 41.9 / -38 |
| **downside vol 30%, 20d, cap 1.5x** | **56.3 / -33** | **56.5 / -34** | 57.5 / -34 | 55.2 / -33 |
| downside vol 30%, 20d, cap 1.25x | 52.4 / -32 | 51.8 / -32 | 53.9 / -30 | 49.3 / -32 |
| downside vol 35%, 20d, cap 1.25x | 55.0 / -34 | 53.7 / -34 | 56.1 / -31 | 50.9 / -34 |
| total vol 35%, 20d/40d/60d, cap 1.25x | 52.5-53.3 / -34..-35 | 50.7-51.6 / -35 | 53.3-56.7 / -35 | 45.8-48.0 / -34..-35 |

Neighbours (downside vol, 20d, 30%): cap 1x 48.2/-30 (CAGR lost), 1.25x 52.4/-32, 1.5x 56.3/-33, 2x 62.1/-34 but 2018+ DD -40. 40d windows are worse (DD -36..-44). The edge needs the short 20d window and a cap ≤1.5x.

Pick, downside vol 30% / 20d / cap 1.5x, tails: yearly 2018-26 +4 +35 +243 +33 +26 +124 +90 **-0** +33 (baseline +4 +25 +235 +42 +22 +106 +96 **-15** +17). Worst year -15% becomes ~0%. Worst month -19% is unchanged. With the 5 best months removed: 25.1% vs 25.6% (2020+), 29.3% vs 27.6% (2018+). 2020-23 alone is lower (73.1% vs 76.6%); the gain comes from 2025-26. Exposure while momentum is on: average 1.04x, at the 1.5x cap 25% of days, below 0.5x 5% of days. Needs margin; borrow priced at 6%/yr.

**Plan: momentum (PIT top 10, top 2 by 126d) while QQQ > 200d, sized by 30% / downside vol (20d, lagged, cap 1.5x); else 3 down closes / close > SMA5 pullback at 2x.** CAGR is up and drawdown down in both full windows. Caveat: 7/320 pass, so treat cap 1.25x (52.4/-32, lower leverage) as the conservative fallback.

### 2026-12-21 No-short combo (`swing_wheel/no_short_combo.py`): guarded stack + pullback sleeve + RSI(2) 15-ETF dip-buy (long_only_streams2.mr)
Guard vol>40% -> stack 50%, 0.2% switch cost. Raw Sharpe | excess-of-bills Sharpe (DTB3 subtracted). full | IS 2020-23 | OOS 2024+.
RSI2 0%: 42.29 / 2.50 / -10.98 | 42.38 / 2.61 | 42.17 / 2.38 / -9.35; excess 2.30 (IS 2.47, OOS 2.10)
RSI2 20%: 34.48 / 2.57 / -8.95 | 2.67 | 34.97 / 2.47; excess 2.33 (2.50, 2.13)
RSI2 30%: 30.70 / 2.62 / -7.92 | 2.70 | 31.47 / 2.53; excess 2.34 (2.51, 2.15)
RSI2 50%: 23.37 / 2.74 / -5.83 | 22.39 / 2.78 / -5.15 | 24.65 / 2.69 / -4.53; excess 2.36 (2.53, 2.18)
Read: the no-short ceiling is about 2.7 raw / 2.36 excess of bills; the raw gain is mostly idle cash in the RSI2 stream. Sharpe 4 without shorts not found.
SPY/IWM wheel at 15:50 blocked: ThetaData AuthenticationError on 2026-12-21 (no numbers). data.py fred cache key is now daily: copied
engine/.cache/fred/*_202612.parquet to *_20261221 because FRED timed out.

## Sharpe 3 search (2026-12-21, backend/sharpe3.py)
Goal: Sharpe 3 (mean/std·√252, rf 0). Bases: bare wheel 1.83 (2020-03+); live stack 2.36 at 15:50 (2.07-2.19 on EOD chains).
Arithmetic: blending in an uncorrelated stream of Sharpe S2 gives √(S1²+S2²). From the stack that needs S2 ≈ 1.85 at corr 0; from the wheel S2 ≈ 2.4. A negative correlation lowers the bar.
- **ETF mean reversion sleeve** (20 ETFs; 3 down closes in, close>SMA5 out, MOC, 0.02%/side; each active name gets min(1/active, 1/K)):
  - K5 all: IS 2000-12 13.4%/-25% S0.90; OOS 2013+ 7.7%/-26% S0.69; 2020+ 13.6%/-22% S0.99.
  - K5 only above 200d: S0.95 / 0.70 / 1.04. K3 all: S1.01 / 0.79 / 1.11. K10 above 200d: S0.82 / 0.78 / 1.18.
  - Correlation with the wheel is 0.26-0.49, because both are long beta.
  - Best wheel blend: 0.70 wheel + 0.30 MR K5 above 200d, Sharpe 1.89 vs 1.83, CAGR 24.4% vs 31.3%. **Refuted** as a Sharpe lever.
- **Crisis payers:**
  - TSMOM on 8 ETFs (SPY EFA EEM TLT IEF GLD DBC UUP; 12-1 sign, inverse-vol, ~10% vol, monthly): Sharpe 0.34 in 2020+.
  - TLT+GLD only while SPY < 200d: Sharpe -0.04 in 2020+. Correlation with the wheel is -0.03 (2020-22) and 0.08 (2023+).
  - Both are too weak to lift the blend. **Refuted.**

- **Against the live stack** (15:50 equity `stack_equity.csv` "A+3D take 4x, wait", copied from rotation-ckl-366d as backend/_stack_equity.csv, uncommitted; 44.9% / -11% / S2.36; IS 2020-22 S2.57, OOS 2023+ S2.20):
  - Correlation with the stack, 2020-22 / 2023+: MR K5 above 200d 0.11 / 0.26; TSMOM 0.04 / 0.35; BTC 20d trend 0.04 / 0.01.
  - Blends (capital split):
    - 0.60 stack + 0.40 MR (IS pick): IS 2.71, OOS 2.22, CAGR 29.7%.
    - TSMOM: IS picks weight 0.
    - 0.50 stack + 0.50 TLT+GLD: S2.10.
  - Overlay (stack at 1.0, sleeves added on margin, weights grid-picked on 2020-22):
    - MR 0.6 + BTC 20d trend 0.15 + TSMOM 0: all S2.60, IS 2.89, OOS 2.38 (stack 2.20), CAGR 61.3%, DD -12%.
    - MR 0.5 / BTC 0.1 / TS 0.3: all S2.40, OOS 2.22.
    - BTC 20d trend alone (2020+): 28.8%, -51%, S0.93.
  - Tails:
    - Sharpe by year, stack → overlay: 2020 3.13→3.98, 2021 1.09→1.93, 2022 3.25→2.62, 2023 2.67→3.38, 2024 0.40→0.78, 2025 2.69→2.72, 2026 3.09→3.03.
    - Without the 10 best days: 2.05→2.31.
- **Verdict: Sharpe 3 is not reached out of sample.**
  - Best robust candidate: stack + 0.6 MR K5 above 200d + 0.15 BTC 20d trend (2.60 all / 2.38 OOS). It improves 5 of 7 years and survives removing the best days.
  - It needs margin: the sleeves add about 0.2-0.3x average gross exposure on top of the stack.
  - IS 2.89 is grid selection. Other sessions (momentum_sharpe3, crypto_momentum) reached the same ceiling of about 2.35-2.5 OOS.
  - Reaching 3 would need a sleeve with Sharpe ≥1.8 and near-zero correlation to the stack. None of the tested ETF, crypto or momentum streams gets there.
  - Both are too weak to lift the blend. **Refuted.**

### Sharpe 3 search, rounds 2-5 (2026-12-21, backend/sharpe3.py, engine/experiments/wheel_diversify.py)
Stack 2.36 all / IS 2020-22 2.57 / OOS 2023+ 2.20. Overlay weights are grid-picked on IS only.
- **Round 2: refuted.**
  - Beta-hedged MR sleeves: OOS Sharpe -0.3..+0.1.
  - Sector/country residual reversion vs SPY (L 3-10, z 1.5-2): OOS -0.2..+0.3. Stack + 0.3 hedged MR K3: 2.40 / OOS 2.23.
  - Vol-timing the stack (10/20/60d, target 15/25%, cap 2x): ≤2.30 all, OOS ≤2.22.
- **Measurement:** stack daily lag-1 autocorrelation is -0.14 (mid marks).
  - Stack: weekly Sharpe 2.51, monthly 2.42, quarterly 1.97.
  - Round-1 overlay (MR .6 + BTC .15): monthly 2.80 (OOS 2.47).
  - Daily is not understated.
- **Round 3: plain 'down' wheels** (0.25-delta puts, engine wheel(), EOD chains, 2020-03+). Columns: Sharpe; corr with the stack 2020-22 / 2023+.

  | Wheel | Sharpe | Corr with stack |
  |---|---|---|
  | GLD | 0.45 | 0.05 / 0.13 |
  | TLT | -0.02 (-36% DD) | 0.04 / 0.08 |
  | XLE | 1.05 (IS 1.06 / OOS 1.04) | 0.08 / 0.12 |
  | IWM | 0.67 | 0.30 / 0.28 |

  - The 'down+intra' rule is slightly worse.
  - Stack + 0.25 XLE (IS pick): 2.49 / OOS 2.33.
- **Round 4: equal-weight basket of 23 non-tech large-cap 'down' wheels** (sector choice, not performance):
  - Names: CVX KO MCD JNJ MRK ABBV LLY LIN JPM PG PEP WMT UNH XOM HD COST V MA BRK.B GS ABT DIS IBM. CAT has no full cache.
  - Average pairwise correlation 0.20.
  - Basket: S1.33 (IS 1.39 / OOS 1.29), 11.8% CAGR, -10% DD, corr with the stack 0.19 / 0.17.
  - Stack + 0.7 basket: 2.53 / OOS 2.38.
  - **Best overlay: stack + MR K5 above 200d 0.4 + BTC 20d trend 0.15 + XLE wheel 0.25 + basket 0.25.**
    - Daily Sharpe: 2.72 all, IS 2.96, OOS 2.54. CAGR 70.5%, DD -12%.
    - Monthly Sharpe: 2.94 (OOS 2.73).
    - By year: 2020 4.06, 2021 2.05, 2022 2.68, 2023 3.68, 2024 0.98, 2025 2.47, 2026 3.64.
    - Without the 10 best days: 2.46.
    - About +1.05x gross notional on margin.
  - Without LLY (the hindsight winner, 7x): basket S1.23, overlay monthly 2.92 (OOS 2.71). Robust to LLY.
- **Round 5: beta hedge.**
  - Stack corr with QQQ 0.42 / 0.45.
  - Short h × rolling beta of QQQ or SPY: IS picks h ≤ 0.25, OOS unchanged. A full hedge drops OOS to 1.73-2.13 (QQQ drift). Refuted.
- **Status:** monthly Sharpe 2.94 overall; daily OOS 2.54. Not 3 out of sample yet.
- **Round 6: wider baskets.**
  - 33 non-tech wheels S1.28 (IS 1.38 / OOS 1.22, corr 0.21); tech 16 S0.88 (IS 0.49, corr 0.29/0.37, IS picks weight 0); all 50 S1.24 (corr 0.28/0.34).
  - Stack + MR .4 + BTC .15 + XLE .25 + nt33 .25: 2.71 / IS 2.95 / OOS 2.52; monthly 2.92 (OOS 2.71). Equal-risk sleeves (no return fit) k0.25: 2.67 / OOS 2.47, DD -14%.
  - Wider basket adds nothing: wheels' positive corr with the stack caps the gain.
- **Round 7: upper bound, long-only tangency over 62 streams** (stack, MR, BTC, TSMOM, TLT+GLD, 50 wheels).
  - Full-sample fit (hindsight): S3.13 all, 2023+ 3.08, monthly 3.28, DD -5%; weights stack .34, KO .17, IBM .09, LLY .08, XLE .07, BTC .06. Sharpe 3 exists only in hindsight.
  - IS-fit (2020-22): IS 3.93, OOS 1.34; piles into XLI .44 / XLP .33. Overfit.
- **Round 8: walk-forward tangency** (refit yearly, expanding window), weight caps 1 / .3 / .2 / .1: 2023+ S1.86-2.04, below the stack alone (2.20; 2021+ 2.24). 2022 ≈ -0.1. Refuted.
- **Round 9: long-vol hedge.** VIXY S-0.47 corr -0.23 (break-even -0.55); TAIL S-0.49 corr -0.29 (break-even -0.69). Best stack + 0.05 TAIL 2.36 / OOS 2.19 = no gain; VIXY lowers Sharpe. Refuted.
- **Status after round 9:** best honest result stays stack + MR .4 + BTC .15 + XLE .25 + basket .25 = daily 2.72 / OOS 2.54, monthly 2.94 / OOS 2.73. Sharpe 3 reached only with hindsight weights (round 7); every out-of-sample fitting method lands at 1.3-2.5.
- **Round 10: alt-strategy / other-asset-class ETFs (yfinance) on top of the round-4 pick** (weights picked IS only).
  - Per ETF (S, corr with pick, IS k, OOS overlay): UUP 0.63 / -0.13 / 0.7 / 2.73; BTAL -0.25 / -0.32 / 0.2 / 2.61; PFIX 0.62 / -0.01 / 0.1 / 2.60; ARB 0.87 / 0.17 / 0.3 / 2.56; KMLM 0.48 / -0.05 / 0.4 / 2.50; DBMF 0.73 / 0.14 / 0.4 / 2.48; CTA 0.36 / -0.02 / 0.8 / 2.15. IS weight 0: MNA SVXY SHY TIP GDX FXY DBC USO UNG CPER BKLN HYG EMB SLV QAI. DBV delisted.
  - Artefacts: BIL (cash) S10.9; CAOS (tail fund) starts 2023-03, so it has no IS data and its k=1 is a tie, fixed weights only.
  - Joint IS pick UUP .4 / BTAL .1 / KMLM .4 / PFIX 0: daily 2.89 all / IS 3.18 / OOS 2.66; monthly 3.30 / OOS 2.98. + CAOS 1.0 (fixed): daily 3.06 / OOS 2.98, monthly OOS 3.23; years 2020 3.92, 2021 2.16, 2022 3.42, 2023 3.44, 2024 1.61, 2025 2.69, 2026 4.41; without top 10 days 2.82.
  - **Net of financing (charge weight x BIL, since these ETFs are bought on margin and their returns include T-bill yield): OOS 2.46-2.52, monthly OOS 2.73-2.74, no better than the pick (2.53).** The apparent Sharpe 3 was 2023+ cash yield earned on borrowed money. Refuted.
  - Caveat: the round-1..4 sleeves (MR, BTC, XLE, basket) also ignore financing, so p4's 2.53 is itself slightly optimistic.
- **Round 11: SPY option sleeves** (cached EOD chain; weekly, first session of the week, ATM, front 4-10 DTE, back 25-40 DTE; sell bid / buy ask; front settles at intrinsic). 315 trades.
  - Short straddle S0.23 (IS 0.59 / OOS -0.05), corr -0.08 with the stack; IS picks k 0.5: stack OOS 2.20 -> 2.11.
  - Long straddle S-0.31 (OOS -0.01), calendar (short front, long back) S-0.30 (OOS -0.34): IS weight 0. Refuted.
  - Weekly Sharpe of the round-4 pick: 3.01 all / IS 3.46 / OOS 2.69 (stack 2.49 / 2.91 / 2.20).
- **Status after round 11 (~95 streams):** best honest OOS stays daily ~2.5, weekly 2.69, monthly ~2.7 (ignoring sleeve financing). Every 3+ figure needed hindsight weights, unfunded cash yield, or the full-sample period. Reaching 3 OOS needs a new stream with Sharpe ~2 and ~0 corr to the stack; none of equities MR/trend, 50 single-name wheels, crypto trend, alt-strategy ETFs, long vol, or SPY straddles/calendars comes close (best standalone OOS ~1.2).
- **Round 11b: delta-hedged short SPY straddle** (weekly ATM 4-10 DTE, daily hedge at straddle delta 2N(d1)-1, sigma from the straddle mid, 1 bp per rebalance; 362 trades): S-0.46 (IS -0.74 / OOS -0.21), corr -0.12; IS weight 0. Selling at the bid kills the weekly variance premium. Refuted.
- Intraday streams already refuted by other sessions (market intraday momentum / last half-hour, tug of war, VWAP): not redone. New option data blocked: ThetaData auth fails inside the container (CAT attempt), key not passable per the security rule.
- **Round 12: no-return-fit weighting.** Rolling 60d inverse-vol risk parity over the round-4 sleeves (scaled to stack vol): S1.84 / OOS 1.90; it underweights the stack, the highest-Sharpe stream. Vol-targeting the round-4 pick (20d / 60d, cap 2x): OOS 2.30 / 2.34 vs 2.53 untargeted, DD -18/-19%. Refuted.
- **Round 13: pairs trading basket** (30 linked pairs: oil, gold, payments, banks, staples, utilities, index twins, telecom, rails...; 20d z of the log spread with lagged 60d beta, enter |z|>2, exit |z|<0.5, 2 bp per leg). Corr with stack 0.02, but basket S-0.17 (IS 0.04 / OOS -0.35); best pairs KO/PEP 0.62, WMT/COST 0.44, UPS/FDX 0.40; index twins (XLP/VDC -1.64, XLU/IDU -1.38) lose to costs. IS weight 0. Refuted.
- **Round 14: crypto 20d trend basket** (12 coins, same rule as the BTC sleeve, 10 bp per switch): S0.81 (IS 1.24 / OOS 0.37), DD -56%, corr stack 0.06, BTC trend 0.67. Replacing BTC .15 in the round-4 pick: OOS 2.37 / 2.30 / 2.19 at k .1 / .2 / .3 vs 2.53. Altcoins add 2020-21 beta, nothing after. Refuted.
- **Round 15 (blocked):** wheels on commodity / international / sector ETFs (SLV USO EEM FXI EWZ GDX EFA HYG XOP KRE SMH UNG EWJ FXE, rule down) need new chains; the container's THETADATA_API_KEY fails ThetaData auth (AuthenticationError on SLV). CAT 2020-2025 chains now cached by another session. Pending a valid key in .env.
- **Round 16: feasibility proxy for the blocked ETF wheel basket** (underlyings' daily returns, yfinance). Corr with the stack all / OOS: SLV .13/.09, USO .05/.01, EEM .35/.37, FXI .20/.18, EWZ .21/.16, GDX .13/.12, EFA .35/.34, XLE .16/.08; equal-risk basket of the 14: .33 / .32. Calibration: XLE wheel corr .10 vs underlying .16.
  - Math: to lift the round-4 pick (OOS 2.53) to 3, a stream at corr .2 needs Sharpe 2.09; at corr .05 (commodity subset USO/UNG/SLV/GDX/FXE) 1.74. Single wheels run S0.5-1.05 and the commodity names cluster (USO/XOP/XLE, SLV/GDX), so roughly 3 independent bets: a basket at ~1.4 at best. The ETF wheel basket is very unlikely to reach 3 even once the key works.
- **Round 17: real ETF wheel basket refuted** (14 ETFs, "down" rule, ThetaData chains, 2020-03+; `backend/_wheel_div6.csv`, `engine/reports/wheel_diversify_equity6.csv`). Per name S: SLV .44, USO .06, EEM .25, FXI .06, EWZ .34, GDX .35, EFA .41, HYG .64, XOP .82, KRE .30, SMH .66, UNG .08, EWJ .55, FXE .08. Equal-weight basket S0.70 (IS .64 / OOS .80), DD −15%, corr stack .30, **corr p4 .48 (OOS .50)**: the wheels share the short-vol bet, so they co-move with p4 far more than their underlyings did (round 16 proxy assumed ~.2 and S~1.4; real: S0.70 and corr .48). Adding it only lowers p4: k .1 OOS 2.50, .25 2.46, .5 2.38, 1 2.20, 1.5 2.04 (p4 alone 2.53). IS-picked k = 0. Tails: OOS minus 5 / 10 best days unchanged from p4 (2.31 / 2.10). Caveats: the last bars for HYG XOP KRE SMH UNG EWJ FXE come from caches ending 2026-12-14/15 (EODHD quota 402), and FRED/earnings caches were reused from the day before. Verdict: the last untested candidate fails; best honest OOS stays p4 ~2.5 daily / 2.7 weekly-monthly.
- **Round 18: own managed-futures trend (CTA) refuted** (30 yfinance continuous front-month futures: equity index, rates, metals, energy, grains, softs, livestock, FX; sign of 60d / 250d / both returns, 10% vol target per market, 2 bp turnover cost, scaled to 10% vol; rolls unadjusted, daily returns clipped ±20%). Standalone S 0.93-1.08 over 2020-03+, but **2020-2022 strong, 2023+ negative (S −0.23 to −0.35)**; corr stack −0.03 to −0.10. On p4: IS jumps to 3.08-3.27 while OOS falls monotonically (k .25 2.46-2.48, .5 2.37-2.41, 1 2.15-2.19, 2 1.66-1.69). IS-picked k 0.5-1 gives OOS 2.17-2.37, below p4's 2.53. Same trap as round 10 KMLM: CTA had its regime in 2020-22 inflation trends and none since. Verdict: refuted.
- **Round 19: calendar / overnight anomalies refuted** (SPY QQQ IWM, 2020-03+, each scaled to 10% vol; turn-of-month = last day + first 3 trading days, overnight = buy close sell open, 1 bp per side). Standalone S 0.12-0.83 (best IWM overnight .83, IS .92 / OOS .76), corr p4 .16-.37. On p4 the IS-picked weight is 0 for all six; at k .5 the OOS is 2.39-2.52 against p4 2.53. Too weak and/or too correlated with p4. Verdict: refuted.

## Sharpe-3 round 20 (2026-12-22): point-in-time equity factors, a small real gain, not 3
- Data: SEC EDGAR FinancialReport with avail_date = the real filing date (no look-ahead), and DB candles that include delisted names (3,704 tickers in 2020 vs 1,959 now). Universe: top 1000 by 60-day median dollar volume, price > $5. Monthly rebalance; long top quintile, short bottom quintile; 10 bp per side on turnover. Code: `backend/sharpe3_factors.py` → `_eq_factor.csv`; blend in `backend/sharpe3.py` round 20.
- Standalone, vol-scaled to 10% (Sharpe):

| factor | all | IS 2020-22 | OOS 2023+ | corr with p4 |
|---|---|---|---|---|
| earnings yield (TTM NI / mcap) | 0.37 | 0.51 | 0.25 | -0.15 |
| gross profitability (TTM GP / assets) | 0.35 | 0.43 | 0.28 | -0.04 |
| momentum 12-1 | -0.01 | -0.17 | 0.18 | -0.17 |
| composite (rank mean) | 0.47 | 0.67 | 0.26 | -0.10 |

- p4 + k·factor with k picked on IS, scored on OOS (p4 alone is 2.53): earnings yield (k .5) 2.62; gross profitability (k .25) 2.57; momentum (k .25) 2.56; composite (k .5) 2.61.
- Tail check for p4 + .5 earnings yield vs p4: OOS 2.62 vs 2.53; OOS minus its 10 best days 2.21 vs 2.10; weekly OOS 2.79 vs 2.69; IS 3.07 vs 2.95. The gain holds in the tails because the factor has a negative correlation with p4; it does not come from a few big days.
- Verdict: this is the first sleeve since round 4 to improve p4 out of sample, but only by about +0.09. Reaching 3 needs a stream with Sharpe ≥ 1.74 at zero correlation, and these factors are about 0.25 OOS. This is a candidate addition to p4, not a path to 3.

## Sharpe-3 round 21 (2026-12-22): short-term reversal and earnings drift refuted; round 20 look-ahead check passes
- Data check: FinancialReport eps_diluted is empty (0 non-null since 2016), so SUE uses net income. Filing lag (avail_date - period_end) has median 38 days, but 5% of rows are ≤ 0 days (min −30; restatements). Both factor scripts now clamp avail_date to at least period_end + 25 days. Round 20 results are unchanged by the clamp, so round 20 had no look-ahead.
- Same universe and costs as round 20 (top 1000 by dollar volume, price > $5, quintile long/short, 10 bp per side). Code: `backend/sharpe3_factors2.py` → `_eq_factor2.csv`; blend in `backend/sharpe3.py` round 21.
- Short-term reversal (rank of −5-day return, weekly rebalance), vol-scaled to 10%: Sharpe all 0.85, IS 1.05, OOS 0.68. By year: 2020 2.67, 2021 0.2, 2022 0.43, 2023 0.93, 2024 1.27, 2025 −0.1, 2026 1.01. Correlation with p4 is 0.29, so the IS-picked k is 0 (k .5 gives OOS 2.50). On top of p4 + .5 EY: + .5 REV OOS 2.61, + 1 REV 2.51 (vs 2.62). Refuted.
- Earnings drift (SUE = (TTM-quarter NI − NI 4 quarters ago) / 8-quarter std; live for 60 days after filing): gross Sharpe 0.05, and turnover is 0.76 per day because ranks churn as names enter and leave the live set. Net Sharpe is −1.6 OOS. Long leg and short leg both lag the universe (Sharpe −0.63 and −0.64 vs the universe mean). No edge. Refuted.
- Best result is unchanged: p4 + .5 earnings yield, OOS 2.62 (minus its 10 best days 2.20, weekly 2.79).

## Covered calls during the 4% day swing trade, timed on 1h bars (2026-12-22, `engine/experiments/swing_wheel/swing_cc_*.py`)
Question: while a 4% day pullback10 trade is open (+20% target, 21 sessions, no stop), when can a 0.20-delta call with
1-2 sessions to expiry be sold without cutting profit? Full report: `engine/reports/swing_cc_intraday.md`.

Setup: 156 trades 2020-03+ (IS 2020-23: 112, OOS 2024+: 44). Real ThetaData 5m NBBO, sold at the bid at a 1h bar close
(10:30..15:30). Without calls: share of trades >= +15% 52% IS / 50% OOS, worst trade -28.1 / -12.0.

Rule:
1. At a 1h bar close, sell the call expiring in 1-2 sessions at the higher of the 0.20-delta strike and the strike
   nearest spot +5% (updated 2026-12-22, see "hybrid strike" below; was the 0.20-delta strike) when
   - the last 2 1h bars closed green and the call's bid >= 0.8% of spot, or
   - the 1h RSI(14) > 78.
2. Skip it when an earnings date falls before expiry. One short call at a time.
3. Call ITM on expiry day: buy it back at 15:50 and keep the shares. Never let them be called away.

| | calls | profit change (sum of trade returns, pt) | trades >= +15% | worst change of one trade |
|---|---|---|---|---|
| IS 2020-23 | 46 | +34.9 | 52% -> 52% | -2.4 |
| OOS 2024+ | 6 | +2.1 | 50% -> 50% | -0.7 |

Live stack (stack_sleeve.py, call P&L added to the trade paths): CAGR +0.06..+0.16 pt full period (IS +0.08..+0.26,
OOS +0.02..+0.05), Sharpe equal or +0.01, max DD equal or smaller, in all 6 stack x sleeve rows. Small: a sleeved
trade is 4-6% of the account.

What failed:
- Selling on every bar or on most 1h/4h signals (RSI > 70, MACD fading, EMA + 2 ATR, Bollinger, shooting star, h4
  RSI/MACD, day >= +3%, trade up >= 10%): -0.2..-1.2% per call, cuts big wins (always 10:30: IS -138 pt, 52% -> 40%).
- A rich bid alone (any bar): mostly negative. The 2-green pattern and the rich bid work only together.
- Shares called away at the strike: IS -1.9 / OOS -5.3; the trade loses the rest of its run to +20%.
- Bid floor 0.6%: OOS negative (the cliff). 0.7%: IS +24.1 / OOS +2.7; 0.8% keeps a margin.

Checks that did not change the rule:
- Earnings: 14 of 60 calls (2-green leg, 0.7% floor) had one before expiry; skipping them improved both halves.
- Green bar size: no minimum. 2-bar move < 3%: every call expired worthless; > 3%: 77% worthless, still +8.1 IS.
- Early assignment: no ex-dividend date inside a call window with the call ITM.
- RSI > 78 leg timing: positive at every sale hour and trade day (19 calls); no timing filter.

Caveats:
- OOS has only 6 calls. 2020 makes most of the IS gain; 2026 alone is negative (measured on the 0.7% version).
- Earnings dates are EODHD's current history, not point-in-time.
- Not adopted: after a > 3% burst, require bid >= 1% (4 calls, none after 2023).
- EODHD caches (earnings, dividends, fred, bars) and stack_equity.csv were copied from other worktrees: the EODHD key
  is valid (paid) but its daily quota was used up on 2026-12-22 (100,000 / 100,000), hence the HTTP 402.

## Covered calls: can the rule do better? (2026-12-22)
Can the rule do better? (`swing_cc_better.py`, `swing_cc_better2.py`; buyback settlement, earnings skipped; sum of trade-return changes in pt, worst change of one trade)

Strike delta x bid floor (same 1h timing):

| variant | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| rule: 0.20, bid >= 0.8% | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| 0.10, bid >= 0.8% | 23 | +14.7 | 0 | 5 | +1.7 | 0 |
| 0.15, bid >= 0.8% | 24 | +17.0 | 0 | 5 | +0.9 | -0.7 |
| 0.25, bid >= 0.8% | 81 | +37.6 | -11.7 | 14 | -7.0 | -6.9 |
| 0.25, bid >= 1.0% | 54 | +40.6 | -11.7 | 6 | +1.1 | -1.3 |
| 0.30, bid >= 1.0% | 87 | +53.9 | -7.6 | 14 | -12.0 | -8.6 |
| 2-green leg 0.20, RSI leg 0.30 | 46 | +37.7 | -2.4 | 6 | -2.0 | -2.4 |

Higher delta wins IS, loses OOS and cuts single trades by up to 14 pt. 0.10 never hurt a trade (half the gain).

Extra sale legs on top of the rule: none adds. With a bid floor they almost never fire outside the rule`s own sales
(h1 RSI > 70, h4 RSI > 70/75, day >= +3%, EMA20 + 2 ATR, BB upper: IS +34.9..+35.4, OOS +2.1, same calls). Legs that do
add calls cut profit: 1 green + bid >= 1.0% IS +28.3; 3 green + bid >= 0.6% IS +15.3 / OOS +0.6; h4 2 green + bid >= 0.8%
IS +16.3 (worst change -11.5); day >= +5% any bid IS -21.5 (big share 52 -> 49%); any bar bid >= 1.5% IS +29.0.

Verdict: the 0.20-delta rule stays. It sells about every third trade; the other sale moments tested give the premium back.

## Covered calls: where the rule makes its money, and call spreads (2026-12-22)
Where the rule makes its money (`swing_cc_anatomy.py`, `swing_cc_anatomy.txt`; the 52 calls of the final rule, buyback
settlement, P&L in pt of the trade)

**The 2-green-bars leg is the rule: 33 calls, +32.3 pt, 94% expired worthless. The RSI > 78 leg adds only +4.7 on 19 calls.**

| leg | calls | sum | mean | worst | expired worthless |
|---|---|---|---|---|---|
| 2 green 1h bars + bid >= 0.8% | 33 | +32.3 | +0.98 | -2.40 | 94% |
| 1h RSI > 78 | 19 | +4.7 | +0.25 | -0.72 | 84% |

- The money comes from high-volatility stretches: the strike is > 6% above spot in 22 of the 52 calls (+17.6), mostly
  March 2020 and XPEV 2022. While the trade is still below its entry (12 calls, +14.2) no call lost.
- Calls sold when the trade was up 10-15% made least (11 calls, +1.2, worst -2.4).
- Sale hour: all positive; the 14:30 bar best (6 calls, +1.35 mean, none lost).
- 1 vs 2 sessions to expiry: both positive (11 calls +0.81 mean / 41 calls +0.68). Taking the 2-session expiry when both
  are listed: identical result.
- OOS 2024+ is thin because implied vol was low: 6 calls, +0.35 mean.
- So the 2-green leg is the signal to keep; the RSI leg can be dropped at small cost (RSI leg off, 0.7% floor: IS +19.6
  / OOS +2.5, settlement table above).

Call spread instead of a bare call (`swing_cc_spread.py`, `swing_cc_spread.txt`): buy a further call (delta 0.05 or 0.10)
at the ask with each sale.

| short / long delta, bid floor | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| bare 0.20, 0.8% (rule) | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| spread 0.20/0.05, 0.8% | 46 | +21.2 | -2.6 | 6 | +0.2 | -0.8 |
| spread 0.20/0.10, 0.8% | 46 | +9.1 | -4.5 | 6 | -5.2 | -2.8 |
| bare 0.25, 1.0% | 54 | +40.6 | -11.7 | 6 | +1.1 | -1.3 |
| spread 0.25/0.05, 1.0% | 54 | +21.7 | -12.4 | 6 | -0.7 | -1.4 |
| bare 0.35, 1.2% | 114 | -43.7 | -16.5 | 14 | -20.4 | -9.2 |
| spread 0.35/0.05, 1.2% | 114 | -81.4 | -16.8 | 14 | -25.7 | -9.5 |

The long call costs more than the tail it saves and does not let a higher delta through. Refuted.

## (96) 2026-12-22 calendar at real fills; stack without calendar / shells (`stack_cal_fill.py`, `swing_wheel/stack_nocal_sleeve.py`, report engine/reports/stack_cal_fill.md)
- **Calendar loses at natural fills**: c3 a1 m1 VIX>13 at natural 38.6 / -11.0 / 2.02 (OOS 1.74) < no calendar c0 a1 m1 39.3 / -9.3 / 2.15 (OOS 1.95). Mid 46.2 / 2.35; half-spread 42.4 / 2.18; break-even ~0.85 of the spread. c6 at natural 41.3 / -16.1 / 1.87.
- **Without calendar and shells**: c0 a1 m1 39.3 / 2.15 / -9.3 (IS 2.29, OOS 1.95); + 4% sleeve 42.6 / 2.26 / -9.9 (IS 2.40, OOS 2.06). Wheel + sleeve 35.0 / 1.87.
- Calendar only with patient limit orders near mid (<= quarter spread); otherwise drop it.
## Covered calls: one call at the target, and refinements of the rule (2026-12-22)

**One call per trade at the target** (`swing_cc_target.py`, `swing_cc_target_hold.py`): sell one call at the 15:50 bid on the entry day, strike nearest at or above entry x (1 + m), first expiry after 21 sessions. Bought back at the 15:55 ask on the exit day, or held to expiry. Sum of trade-return changes, pt:

| Strike | IS buy back | OOS buy back | IS hold | OOS hold |
|---|---|---|---|---|
| +10% | -347 | -138 | -329 | -128 |
| +15% | -228 | -76 | -207 | -67 |
| +20% | -137 | -31 | -119 | -11 |
| +25% | -82 | -13 | -96 | +23 |

The losses all come from trades that hit the +20% target (IS 47 trades, -372 pt at +10%). The other trades gain only +25 to +37 pt. A one-month call caps the winners that make the strategy. Refuted.

**Refinements of the rule** (`swing_cc_better3.py`, buyback settlement):

| Variant | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| rule (bid >= 0.8%) | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| skip when trade up >= 15% | 40 | +31.1 | -2.4 | 6 | +2.1 | -0.7 |
| skip when trade up >= 10% | 30 | +29.2 | 0.0 | 5 | +2.8 | 0.0 |
| skip when trade up >= 5% | 20 | +22.5 | 0.0 | 2 | +0.8 | 0.0 |
| trade below entry: bid >= 0.4% | 85 | +32.0 | -3.7 | 20 | +3.6 | -1.7 |
| trade below entry: bid >= 0.6% | 55 | +34.4 | -3.7 | 8 | +3.4 | -0.7 |
| skip up >= 10% + below entry 0.6% | 39 | +28.7 | -3.7 | 7 | +4.1 | 0.0 |

Nothing beats the rule in-sample. **Skip sales once the trade is up >= 10%** is the safe variant: no trade ever loses money to a call (worst change 0.0 IS and OOS), for -5.7 pt IS. A lower bid floor while the trade is below entry adds calls but not profit.

## Covered calls: early buyback when the stock rises but the call is still in profit (2026-12-22)

`swing_cc_defend.py`: for each call the rule sells, check every 5m bar after the sale until 15:50 on the expiry day (or the trade's exit day, if earlier). Buy the call back at the ask once the trigger fires and the ask is still below the sale bid. Real ThetaData 5m quotes for every session the call is open. Sum of trade-return changes, pt:

| Trigger | IS sum | OOS sum | Closed early | Worst change |
|---|---|---|---|---|
| rule (hold) | +34.9 | +2.1 | 0 | -2.4 |
| stock up >= 1% | +25.0 | +1.0 | 33 | -2.4 |
| stock up >= 2% | +25.9 | +1.1 | 24 | -2.4 |
| stock up >= 3% | +28.1 | +1.2 | 19 | -2.4 |
| stock up >= 4% | +30.9 | +0.9 | 13 | -2.4 |
| stock 33% of the way to the strike | +22.4 | +0.1 | 33 | -2.4 |
| stock 50% of the way | +24.5 | +0.7 | 30 | -2.4 |
| stock 75% of the way | +31.6 | +0.7 | 14 | -2.4 |

Every trigger lowers profit IS and OOS, and none improves the worst trade: the losing calls go ITM without a window where they are still in profit. Most calls that are closed early would have expired worthless anyway, so the buyback only pays the ask spread and the remaining time value. Refuted: hold to expiry.

## Covered calls: higher delta with the skip-when-up filter (2026-12-22)

`swing_cc_better4.py`, buyback settlement. Does skipping sales once the trade is up rescue the 0.25/0.30 deltas? Sum of trade-return changes, pt:

| Delta | Bid floor | Skip when up >= | IS sum | IS worst change | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| rule 0.20 | 0.8% | - | +34.9 | -2.4 | +2.1 | -0.7 |
| 0.25 | 0.8% | - / 10% / 5% | +37.6 / +33.5 / +29.5 | -11.7 | -7.0 / -4.5 / -2.3 | -6.9 / -6.9 / -2.6 |
| 0.25 | 1.0% | - / 10% / 5% | +40.6 / +31.5 / +23.9 | -11.7 | +1.1 / +1.8 / -0.2 | -1.3 |
| 0.30 | 0.8% | - / 10% / 5% | +26.0 / +16.4 / +31.2 | -13.9 | -25.4 / -23.8 / -6.4 | -10.3 / -10.3 / -3.0 |
| 0.30 | 1.0% | - / 10% / 5% | +53.9 / +42.6 / +43.6 | -7.6 / -7.6 / -5.2 | -12.0 / -8.2 / -3.8 | -8.6 / -8.6 / -4.5 |

No. The skip removes calls but not the big losers: the worst change stays -11.7 at 0.25 and -7.6/-5.2 at 0.30. Higher-delta losses come from calls sold early in the trade, not near the target. The extra in-sample profit at 0.30/1.0% does not survive OOS. The 0.20 rule stands.

## Covered calls: bid floor on the RSI leg, IV/RV gate, and the full check of skip-when-up-10% (2026-12-22)

**RSI-leg bid floor and IV/RV gate** (`swing_cc_better5.py`, buyback settlement):

| Variant | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| rule | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| RSI leg bid >= 0.4% | 39 | +33.9 | -2.4 | 3 | +2.4 | 0.0 |
| RSI leg bid >= 0.6..1.0% | 31 | +30.4 | -2.4 | 2 | +1.9 | 0.0 |
| green leg IV >= 0.8 x 1h RV | 41 | +26.5 | -3.8 | 6 | +2.1 | -0.7 |
| green leg IV >= 1.0 x RV | 30 | +21.8 | -0.2 | 5 | +1.4 | -0.7 |
| green leg IV >= 1.2 x RV | 21 | +12.5 | -0.2 | 5 | +1.4 | -0.7 |
| green leg IV >= 1.5 x RV | 18 | +10.7 | -0.9 | 5 | +1.4 | -0.7 |

Neither beats the rule. The IV gate removes winners: high-IV calls are the ones that pay.

**Skip sales once the trade is up >= X%: full check** (`swing_cc_skip10.py`). Per-trade change vs the trade without calls, pt. Helped/hurt = trades the calls improved or worsened (sum in brackets).

| Variant | IS sum | IS helped | IS hurt | IS worst | OOS sum | OOS helped | OOS hurt | ex-2020 sum | top-3 share |
|---|---|---|---|---|---|---|---|---|---|
| rule | +34.9 | 29 (+37.5) | 3 (-2.6) | -2.4 | +2.1 | 5 (+2.8) | 1 (-0.7) | +11.8 | 38% |
| skip up >= 6% | +23.8 | 14 | 1 (-0.0) | 0.0 | +0.8 | 2 | 0 | +4.2 | 55% |
| skip up >= 8% | +27.2 | 18 | 1 (-0.0) | 0.0 | +2.8 | 5 | 0 | +7.1 | 45% |
| **skip up >= 10%** | **+29.2** | **19** | **1 (-0.0)** | **0.0** | **+2.8** | **5** | **0** | **+8.1** | **42%** |
| skip up >= 12% | +30.6 | 20 | 1 (-0.0) | 0.0 | +2.1 | 5 | 1 (-0.7) | +8.5 | 42% |
| skip up >= 14% | +29.5 | 23 | 2 (-2.4) | -2.4 | +2.1 | 5 | 1 (-0.7) | +9.3 | 43% |
| skip 10% + RSI leg bid >= 0.4% | +28.3 | 16 | 1 (-0.0) | 0.0 | +2.4 | 3 | 0 | +7.1 | 44% |

Per year, sum in pt:

| Year | rule | skip 6% | skip 8% | skip 10% | skip 12% | skip 14% |
|---|---|---|---|---|---|---|
| 2020 | 25.2 | 20.4 | 23.0 | 23.9 | 24.2 | 22.4 |
| 2021 | 2.0 | 0.0 | 0.4 | 1.5 | 1.5 | 1.5 |
| 2022 | 6.6 | 3.1 | 3.4 | 3.4 | 4.6 | 5.1 |
| 2023 | 1.2 | 0.4 | 0.4 | 0.4 | 0.4 | 0.7 |
| 2024 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 2025 | 1.2 | 0.8 | 1.9 | 1.9 | 1.2 | 1.2 |
| 2026 | 0.9 | 0.0 | 0.9 | 0.9 | 0.9 | 0.9 |

Verdict:
- **Skip-when-up works as a safety rule:** from 8% to 12%, no trade is ever made worse by a call, in-sample or out-of-sample. 10% is in the middle of that plateau, so it is not a lucky threshold.
- **The cost is real:** -5.7 pt in-sample, and -3.7 pt (+11.8 to +8.1) once 2020 is excluded. The cost falls on 2021-2022, where trades that rose 10%+ still let calls expire worthless.
- **The OOS gain (+2.8 vs +2.1) is one call worth 0.7 pt.** Do not read it as an edge.
- **2020 makes 72% of the rule's profit (25.2 of 34.9).** Outside 2020 the overlay is worth about +12 pt over 7 years, about 1-2 pt per year.
- **Choose by preference:** the rule for the most premium, skip-at-10% if a call must never cost a trade money.

## (97) 2026-12-22 4%-day sleeve funded by margin vs from the stack (`swing_wheel/stack_nocal_sleeve.py`, report engine/reports/stack_cal_fill.md)
- Margin (T-bill + 1.5%, stack keeps 100%): +2.5-3 CAGR, -0.1 Sharpe, ~-0.6 DD vs funding the slots from the stack. c0 a1 m1: 42.6 / 2.26 / -9.9 from stack, 45.1 / 2.15 / -10.5 on margin (OOS 2.06 vs 2.00). c3 mid: 49.3 / 2.45 vs 52.3 / 2.34.
- Funding from the stack has the better Sharpe; margin is plain leverage. Up to +30% borrowing on top of the stack.

## (98) 2026-12-22 allocation by market condition (`swing_wheel/stack_regime.py`, `stack_regime_alloc.py`, report engine/reports/stack_regime_alloc.md)
- Stack earns most at VIX >= 20 / QQQ < 200d; low-VIX flips IS vs OOS.
- **Regime rules refuted**: IS picks halve the stack in high-vol regimes, IS Sharpe 3.0-3.15 but OOS 2.04-2.57 vs static 2.31-2.52, CAGR -8 to -14. Vol targeting: no gain either.
- Best stays static stack + sleeve + 30% shells (fee 20%): c0 40.7 / 2.64 / -7.7 (OOS 2.31); c3 mid 45.3 / 2.80 (OOS 2.52, needs near-mid calendar fills).

## (99) 2026-12-22 Sharpe 3 goal: MR / BTC / QQQ trend on the new mix (`swing_wheel/stack_mix_mr_btc.py`, report engine/reports/stack_mix_mr_btc.md)
- MR K5 above200 + BTC 20d trend: IS 3.07-3.14, OOS 2.21-2.32 (mix alone 2.31). QQQ>200d long lowers OOS. Refuted.
- **Sharpe 3 not reached OOS with any allocation of current streams.** 2024 is the bottleneck (Sharpe ~1 in every row). Best full period c0 mix + BTC 0.1: 46.3 / 2.77 / -8.9 (OOS 2.32).
- SPY/IWM wheel (15:50): Sharpe 0.83/0.76, corr 0.43/0.28; no blend beats the stack IS or OOS. engine/reports/etf_wheels_1550.md.

## (100) 2026-12-22 sleeve size by regime, buffered regime, best pieces together (report engine/reports/stack_mix_mr_btc.md)
- Sleeve 12% slots calm / 3% in high-vol: +0.05-0.08 all and OOS. VIX 22/18 buffer: no change.
- Stack c3 mid + sleeve by regime + BTC 0.1 + 30% shells: **53.0 / 3.01 / -9.3** (IS 3.31, OOS 2.57, w/o best 10 days 2.76) - needs mid calendar fills. Half spread: 2.88 (OOS 2.38). No calendar: 2.84 (OOS 2.37).

## (101) 2026-12-22 flagship small-cap book on the mix (report engine/reports/stack_mix_mr_btc.md)
- Stack c3 (half-spread calendar) + 4% sleeve 12%/3% by QQQ 200d + shells 30% + flagship 10% + BTC 10%: **60.0 / 3.01 / -9.7**, IS 3.30, OOS 2.60, w/o best 10 days 2.77. At mid 3.13 (OOS 2.77). No calendar 2.97 (OOS 2.59).
- Flagship is the first stream to lift OOS (+0.2) and 2024 (1.1 -> 1.4-1.6). OOS still < 3.

## (102) 2026-12-22 unfitted allocations (engine/reports/stack_mix_mr_btc.md)
- Walk-forward grid (refit yearly): OOS 2.60 half spread / 2.77 mid, same as IS pick; picks stable (shells .3, flagship .1, BTC .1). Inverse-vol over 5 streams: ~2.5 IS = OOS. Honest OOS ceiling ~2.6; 2024 is the binding year.

## (103) 2026-12-22 new-stream screen (engine/reports/stack_new_streams.md)
- Bar for OOS 3: uncorrelated stream with OOS Sharpe >= 1.5. 18 new candidates (ETH/SOL trend, leveraged-ETF decay shorts, sector/country momentum, factor ETFs, PIT factors, QQQ trend in calm VIX): none clears it; best lift 0.98 of 2.24 needed. OOS ceiling stays 2.60 (half spread) / 2.77 (mid).

## (104) 2026-12-22 options-stream screen (engine/reports/stack_opt_streams.md)
- 22 QQQ/SPY option streams at natural fills (1DTE strangles/condors/butterflies/short calls, weekly ratios, call spreads, 30DTE calm-up long calls, tail puts): none clears the OOS-3 bar; best QQQ weekly put ratio 1x2 lifts mix OOS 2.60 -> 2.64. Calm-up long calls fix 2024 (1.6-1.9) but lose elsewhere OOS.
- Fix: engine/experiments/_run_cached.py passes data._cached final arg (main changed its signature).
## Covered calls: longer expiries, 3 and 5 sessions (2026-12-22)

`swing_cc_dte.py`, same 0.20 delta and triggers, latest expiry within 3 or 5 sessions (5 = a weekly), one call at a time until its expiry, buyback settlement. Missing chains fetched from ThetaData. Sum of trade-return changes, pt:

| Expiry | Bid floor | Skip up >= 10% | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|---|---|
| rule, 1-2 sessions | 0.8% | no | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| 3 sessions | 0.8% | no / yes | 71 / 51 | +9.4 / +5.8 | -14.9 | 8 / 7 | -4.6 / -3.8 | -7.0 |
| 3 sessions | 1.2% | no / yes | 31 / 15 | -0.1 / -7.0 | -16.9 | 5 / 4 | +0.6 / +1.3 | -0.7 / 0.0 |
| 3 sessions | 1.6% | no / yes | 27 / 13 | -5.7 / -9.7 | -16.6 | 5 / 4 | +0.6 / +1.3 | -0.7 / 0.0 |
| 5 sessions | 0.8% | no / yes | 119 / 94 | -171.6 / -169.5 | -19.4 | 34 / 31 | -39.5 / -39.3 | -10.0 / -11.6 |

(5 sessions at 1.2% / 1.6% not run: the job hit its timeout.) Longer expiries give a strong move more time to cross the 0.20-delta strike. The 2-green burst pauses for a day or two, not a week. Refuted: keep 1-2 DTE.

## Covered calls: 2 or 3 green 4h bars as the only trigger (2026-12-22)

`swing_cc_h4.py`: 0.20-delta 1-2 DTE call sold at the next 1h bar close after 2 or 3 green 4h bars, the 1h triggers off, buyback settlement. Missing chains fetched. Sum of trade-return changes, pt (no skip / skip sales once the trade is up >= 10%):

| Trigger | Bid floor | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|---|
| rule (1h 2 green or RSI > 78) | 0.8% | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| h4 2 green | none | 200 / 153 | -36.6 / -43.8 | -11.8 | 96 / 78 | -5.7 / +2.5 | -5.8 |
| h4 2 green | 0.5% | 73 / 58 | -13.0 / -11.9 | -9.8 | 19 / 16 | -5.8 / -6.0 | -4.8 |
| h4 2 green | 0.8% | 16 / 13 | -3.3 / -7.2 | -9.1 | 0 | 0 | 0 |
| h4 3 green | none | 86 / 74 | -20.6 / -24.5 | -7.9 | 68 / 51 | -17.6 / -10.5 | -7.6 |
| h4 3 green | 0.5% | 28 / 26 | -5.3 / -2.9 | -5.2 | 12 / 9 | -6.2 / -6.4 | -4.8 |
| h4 3 green | 0.8% | 11 / 9 | -6.6 / -9.4 | -9.1 | 0 | 0 | 0 |

Every 4h variant loses money IS, and all but one lose OOS. A run of green 4h bars spans one or two days of rally, and that momentum tends to continue into the next 1-2 days. Two green 1h bars is a short burst that pauses. Refuted: the trigger has to be 1h.

## Covered calls: early buyback, then sell again on the next signal (2026-12-22)

`swing_cc_resell.py`: the rule's signals in time order. A call is open until bought back early (stock up >= X from the sale spot while the ask is below the sale bid, 5m quotes) or until expiry / the trade's exit day. The next signal after that sells a new call. The hold row reproduces the rule (+34.9 / +2.1), which checks the scheduling.

| Variant | IS calls | IS sum | OOS calls | OOS sum | Worst change IS / OOS |
|---|---|---|---|---|---|
| hold (rule) | 46 | +34.9 | 6 | +2.1 | -2.4 / -0.7 |
| buy back at stock +1%, re-sell | 48 | +25.1 | 6 | +1.0 | -2.4 / -0.7 |
| +2% | 47 | +26.8 | 6 | +1.1 | -2.4 / -0.7 |
| +3% | 46 | +28.1 | 6 | +1.2 | -2.4 / -0.7 |
| +4% | 46 | +30.9 | 6 | +0.9 | -2.4 / -0.7 |

Re-selling adds only 0-2 calls: after a buyback, a new signal with a bid >= 0.8% rarely comes before the old call would have expired. The buyback cost stays. Refuted.

## Covered calls: strike by moneyness instead of delta, and 2-green plus one more 1h condition (2026-12-22)

**2 green 1h bars plus one condition** (`swing_cc_better6.py`, RSI > 78 leg kept, bid >= 0.8%). Rule IS +34.9 / OOS +2.1. All 11 lose IS:

| Extra condition | IS | OOS |
|---|---|---|
| day >= +2% / >= +4% / < +2% | +27.4 / +14.2 / +18.0 | +0.2 / +0.2 / +2.1 |
| 1h RSI > 60 / < 60 | +22.0 / +18.0 | +0.2 / +2.1 |
| EMA20 ext > 1 / > 2 ATR | +22.3 / +10.8 | +1.4 / +0.2 |
| after 13:00 / before 13:00 | +17.8 / +24.3 | +0.2 / +2.1 |
| trade up > 0 / < 0 | +23.7 / +12.4 | +1.4 / +1.0 |

**Strike nearest spot x (1 + m) instead of the 0.20-delta strike** (`swing_cc_better6.py`, `swing_cc_otm.py`, rule triggers, buyback settlement). Per-trade change, pt. Helped/hurt = trades the calls improved or worsened (sum in brackets). Top-3 = sum of the 3 biggest gains.

| Variant | IS sum | IS helped | IS hurt | IS worst | OOS sum | OOS hurt | OOS worst | ex-2020 | top-3 |
|---|---|---|---|---|---|---|---|---|---|
| rule (0.20 delta, 0.8%) | +34.9 | 29 (+37.5) | 3 (-2.6) | -2.4 | +2.1 | 1 (-0.7) | -0.7 | +11.8 | +14.0 |
| +3% OTM, 0.8% | +19.2 | | | -14.9 | -16.5 | | -6.9 | | |
| +4% OTM, 0.8% | +46.2 | | | -13.0 | +0.4 | | -2.8 | | |
| +5% OTM, 0.8% | +44.0 | 42 (+73.6) | 8 (-29.6) | -13.5 | +1.3 | 3 (-1.9) | -1.3 | +10.2 | +19.8 |
| **+6% OTM, 0.8%** | **+44.3** | 41 (+61.5) | 3 (-17.2) | **-13.5** | **+2.4** | 1 (-0.3) | -0.3 | **+13.1** | +17.2 |
| +6% OTM, 0.5% | +33.3 | 47 (+61.2) | 7 (-27.9) | -13.5 | +2.9 | 2 (-0.5) | -0.3 | +12.2 | +14.5 |
| +6% OTM, 0.8%, skip up >= 10% | +37.8 | 31 (+51.2) | 1 (-13.5) | -13.5 | +2.4 | 1 (-0.3) | -0.3 | +7.4 | +17.2 |
| +7% OTM, 0.8% | +28.5 | 32 (+44.0) | 2 (-15.6) | -13.9 | +2.6 | 0 | 0.0 | +12.9 | +16.0 |
| +7% OTM, 0.5% | +19.6 | 42 (+48.8) | 7 (-29.2) | -13.9 | +5.0 | 0 | 0.0 | +16.4 | +13.3 |
| +8% OTM, 0.8% | +26.9 | 31 (+38.6) | 1 (-11.7) | -11.7 | +2.4 | 0 | 0.0 | +11.7 | +15.5 |

Per year, IS+OOS sum, pt (2020 / 2021 / 2022 / 2023 / 2024 / 2025 / 2026): rule 25.2 / 2.0 / 6.6 / 1.2 / 0.0 / 1.2 / 0.9; +6% OTM 0.8% 33.6 / 1.6 / 8.5 / 0.6 / 0.0 / 1.8 / 0.6.

- **+6% OTM, bid >= 0.8% is the first variant to beat the rule on IS, OOS and ex-2020** (+44.3 / +2.4 / +13.1 vs +34.9 / +2.1 / +11.8). +5% and +6% form a plateau (+44.0 / +44.3 IS), so it is not one lucky strike.
- **It pays for that with one bad tail:** 3 IS trades hurt for -17.2 pt, one by -13.5, vs the rule's worst of -2.4. The skip-up-10% filter does not remove it (it is a call sold early in the trade).
- **The gain over the rule is mostly 2020:** +8.4 of the +9.4 IS extra. Outside 2020 it is +1.3 pt over about 100 trades.
- Why: in high-IV names the 0.20-delta strike sits far above +6%. A fixed +6% strike is closer, so it collects more premium and accepts more risk. In low-IV names the +6% call's bid is under 0.8%, so no call is sold.
- Verdict: more premium, not a free improvement. Pick the +6% strike if one -13.5 pt hit to a trade is acceptable. Keep the 0.20 delta if no call should hurt a trade by more than about 2 pt.

## Covered calls: hybrid strike, the higher of the 0.20-delta strike and spot +m% (2026-12-22)

`swing_cc_hybrid.py` (flag `HYB` in `swing_cc_intraday.py`), rule triggers, buyback settlement. Per-trade change, pt. Hurt = trades the calls worsened (sum).

| Variant | IS sum | IS hurt | IS worst | OOS sum | OOS hurt | ex-2020 | top-3 |
|---|---|---|---|---|---|---|---|
| rule (0.20 delta, 0.8%) | +34.9 | 3 (-2.6) | -2.4 | +2.1 | 1 (-0.7) | +11.8 | +14.0 |
| +6% OTM, 0.8% | +44.3 | 3 (-17.2) | -13.5 | +2.4 | 1 (-0.3) | +13.1 | +17.2 |
| max(0.20 delta, +4%), 0.8% | +34.1 | 2 (-2.4) | -2.4 | +2.9 | 0 | +11.8 | +14.0 |
| **max(0.20 delta, +5%), 0.8%** | **+35.5** | **1 (-1.5)** | **-1.5** | **+2.8** | **0** | +11.5 | +14.0 |
| max(0.20 delta, +6%), 0.8% | +35.1 | 1 (-1.5) | -1.5 | +2.5 | 0 | +10.9 | +14.0 |
| max(0.20 delta, +7%), 0.8% | +34.9 | 1 (-1.5) | -1.5 | +2.4 | 0 | +10.7 | +14.0 |
| max(0.20 delta, +4..7%), 0.5% | -5.2..+13.7 | 7-17 | -11.4 | +0.2..+4.7 | 0-3 | -6.0..+14.2 | |

- The -13.5 trade of +6% OTM is FDX 2020-03-17 (strike +6% was below the 0.20-delta strike in the Covid crash, the stock then ran through it). The hybrid removes it.
- Hybrid +5%, 0.8%: IS +0.6, OOS +0.7, worst trade -1.5 instead of -2.4, no OOS trade hurt. ex-2020 -0.3. Same top-3. A small but clean improvement on tails, not a profit jump: the +9.4 IS extra of pure +6% OTM came from taking the FDX-type risk.
- Bid floor 0.5% loses with any hybrid (more sales at the lower strike floor in 2020).
- 2026-12-22: QQQ wheel variants (put delta 0.10/0.20/0.35 x 3/14/30 DTE, 15:50) refuted as Sharpe-4 streams: 0.97-1.25 Sharpe, corr 0.35-0.56; no stack blend above 2.36 full. reports/qqq_wheel_variants.md.
- 2026-12-23: RSI(2) 15-ETF dip-buy charted: 832 trades since 2020-03 (~120/yr), 72% win, median +0.82%, p5 -3.17%, 1.77 ETFs held avg. reports/rsi2_dipbuy.md/.html.


## (105) 2026-12-22 intraday-stream screen (engine/reports/stack_intraday_streams.md)
- Full QQQ/SPY 5-min history fetched (Polygon). 16 intraday streams (intraday momentum, end-of-day momentum/reversal, gap fade/go, 30m ORB, calm ORB): none earns OOS after 1 bp/side; no lift. OOS ceiling stays 2.60 / 2.77.

## (106) 2026-12-23 Sharpe-4 upper bound (engine/reports/stack_tangency.md)
- Tangency over all 12 streams: IS fit 3.21 all / 2.79 OOS; hindsight max 3.27 full period, 3.30 on 2024+. Sharpe 4 unreachable with current streams under any static weights.
## Swing trade findings, 2026-12-22 (ST list 1999+, Yahoo daily; details in engine/RESEARCH_LOG.md)

All on today's large caps (survivor list) and many cells tried; nothing here changes the playbook until the PIT checks listed at
the end pass. Per trade = next-open entry, +20% / 21 sessions / no stop unless said otherwise; "1999-2020 | 2021+".

### Crash depth sets the size of the move
| drop from 1y high at the signal | n | high +10% / +20% within 21d | 21d close mean | held 63 sessions, mean | 63d worst 5% |
|---|---|---|---|---|---|
| -60% or more | 67 / 10 | 76/70% / 70/40% | +11.7 / +16.3 | +23.2 / +42.1 | -41 / +1 |
| -50..-60% | 51 / 12 | 73/53% / 67/17% | +10.3 / +3.5 | +16.7 / +18.9 | -33 / -5 |
| -40..-50% | 59 / 7 | 66/37% / 43/14% | +5.5 / +2.6 | +9.0 / +12.3 | -27 / -4 |
| -30..-40% | 163 / 31 | 59/28% / 19/10% | +3.0 / +1.5 | +7.2 / +1.6 | -30 / -26 |
| -20..-30% | 208 / 53 | 52/17% / 45/6% | +3.7 / +5.8 | +8.3 / +7.3 | -20 / -20 |
- The deeper the crash, the bigger the move, in both periods. -20..-40% drops are ~5% one-month bounces; +20% within 21 sessions
  happens 5-12% of the time since 2021. The +10-20%+ moves come from -50%+ crashes (RSI first < 25), best held 2-3 months, but
  they carry the worst tail (before 2021, 12-15% of them were below -20% at 63 sessions) -> smaller size.
- Holding every trade longer: 21d +5.1%, 42d +9.5%, 63d +10.4% (2021+): same or lower return per month, more -10% drawdowns.

### Letting trades run: no mid-trade signal works
State at day 21 (trades not already at +20%) -> return day 21 -> 63: all +5.0 | +2.8. New trade high at d21 +11.5 | +2.3,
above its 20d +5.8 | +3.9, QQQ above 20d +6.3 | +2.1, RSI > 60 +3.7 | +2.4; up >= 5% after the first week is a bad sign (-0.3 | -1.7).
SPY rallying: SPY up >= 5% during the trade +7.5 | +3.2 (win 73% | 48%), SPY up 2% in the last week +6.8 | -3.9, SPY within 2% of
its 1y high +1.6 | -2.7; holding pays more when SPY is still below its 50d (+5.7 | +5.2). Keep the day-21 exit; a rally is no reason to stay.

### Volume on the up day (now shown by the scanner)
4%-day volume >= 1.3x its prior 50d average: 290 trades +5.51%, 11% lose >= 10% | 60 trades +5.55%, 82% win, 2% lose >= 10%,
vs all 4% signals +4.12 | +4.29 (73% win). Under 1.3x: +2.8 | +1.7. 1.5x / 2x: no better than 1.3x.
swing_scanner.py prints `vol 1.36x` on every line and `LOW VOL` on 4%-day BUYs under 1.3x (display only).

### 2% and 3% up days
| up day | volume >= 1.3x only | + close > prior day high | + QQQ < 20d | + both |
|---|---|---|---|---|
| 2% | 350 +4.55 / 99 +5.29 | 296 +4.78 / 92 +5.49 | 275 +5.00 / 64 +5.62 | 226 +5.51 / 59 +5.69 |
| 3% | 336 +4.73 / 90 +5.02 | 287 +4.85 / 84 +5.26 | 266 +5.25 / 61 +5.52 | 221 +5.61 / 57 +5.64 |
| 4% | 290 +5.51 / 60 +5.55 | 248 +5.80 / 57 +5.43 | 236 +5.69 / 42 +5.98 | 197 +6.17 / 39 +5.84 |
Without volume, 2-3% days are worse (2%: +3.35 | +3.39; no std floor +2.74 and a -41% worst in 2021+). With volume + prior-day
high, 2-3% days earn about what the 4% day does, with ~1.5x the trades. RSI crossing its MA, MACD cross, above EMA10, two up days,
QQQ up that day: flip or hurt. Confirm entry (close > signal close within 3 sessions) is worse back to 1999 (+2.4..+3.0 vs +4.6..+5.5).

### Entry
- Entry-day limit 1-2% below the open, else buy at the close: +5.49..+5.56 | +4.90..+5.20 vs +5.40 | +4.64 at the open. Skipping
  when unfilled loses: the trades that never dip are the best (+6.8..+8.7 in 2021+).
- Buying intraday at +1-2% before the 4% close (5-min bars, VWAP / volume pace / time checks): loses (see Intraday momentum check).

### Exits and protection (none beat holding)
- 17 early-exit rules and all stops: cost 1-5 pts per trade in both periods. Losers are mostly stock-specific (2021+ losers -6.0%
  while QQQ +0.3%).
- On a QQQ -2% day, open trades held on earn +4.7% vs +2.4% normally; edge only in washed-out markets (stock or QQQ below the 20d,
  QQQ 5d <= -5%, VIX > 30). With QQQ above its 20d, about 0.
- QQQ put-spread hedge on the book: drawdown -10.2 -> -7.2 for ~0.3-0.6 pts CAGR.
- Protective put on the stock (model): 30d 5/15% put spread best (2021+ mean 4.62 -> 2.76, worst -17.9 -> -11.8); plain puts eat
  the edge; rolled weeklies cost more and protect less.

### Divergences (stock vs QQQ, QQQ vs SPY, META)
Don't predict direction (0/24-0/72 tests pass), incl. 10-20d swings. Laggard catch-up is real vs placebo but small, mostly pre-2013,
and untradable OOS. Only gap size is predictable (earnings within 10 days, a correlation break), not its sign.

### Open TODOs (other machine)
PIT 2018+ N=10 cash-switch portfolio for: {2, 3, 4%} x {any, vol >= 1.3x} (+ prior-day high, QQQ < 20d); depth-tiered hold and
size (-50%+: 63 sessions / trail, smaller); 42/63-session holds and +10/15% targets by rule; real-chain protective put spreads;
combined intraday model to buy real 4% days early (5-min bars, sector, news, option flow); Renko brick entries/exits.

### Results by year, and the -50% / -60% crashes (2026-12-22)
| year | SPY / QQQ | 4% day: n, mean, win | vol >= 1.3x | drop >= 40% held 63d (n) |
|---|---|---|---|---|
| 2020 | +18 / +48 | 74, +13.3, 91% | 72, +13.2, 90% | +38.8 (16) |
| 2021 | +29 / +27 | 5, +7.8, 80% | 5, +7.8 | - |
| 2022 | -18 / -33 | 43, +2.7, 65% | 22, +3.1, 77% | +21.8 (18) |
| 2023 | +26 / +55 | 10, +7.1, 100% | 8, +7.3 | +76.5 (1) |
| 2024 | +25 / +26 | 6, +0.7, 33% | 2, -4.2 | +8.0 (2) |
| 2025 | +18 / +21 | 21, +5.2, 81% | 18, +6.8, 89% | +41.3 (5) |
| 2026 | +8 / +9 | 7, +7.9, 86% | 5, +10.9 | +14.3 (3) |
Signals cluster in sell-offs; the 2022 bear gave many small winners, V-shaped recoveries (2020, 2025) the big ones.

Drop -50% or more (mostly the RSI-first-25 rule), 21-session close / 63-session hold, ST list:
| drop | period | n | 21d mean, win | 63d mean, win, median | median best high in 63d | 63d worst | < -20% at 63d |
|---|---|---|---|---|---|---|---|
| -50..-60% | 1999-2008 | 36 | +7.3, 58% | +12.6, 64%, +9 | +34 | -39 | 11% |
| -50..-60% | 2009-2020 | 15 | +17.6, 67% | +26.6, 87%, +27 | +55 | -50 | 13% |
| -50..-60% | 2021+ | 12 | +3.5, 50% | +18.9, 83%, +9 | +24 | -6 | 0% |
| -60%+ | 1999-2008 | 47 | +13.0, 66% | +15.9, 66%, +18 | +44 | -58 | 15% |
| -60%+ | 2009-2020 | 20 | +8.4, 60% | +40.5, 85%, +42 | +58 | -33 | 15% |
| -60%+ | 2021+ | 10 | +16.3, 80% | +42.1, 100%, +42 | +55 | 0 | 0% |
- 2021+ (22 trades, 16 of them in Sep-Dec 2022): META -72% Oct 2022 +48..+107% in 63d, TSLA Jan 2023 +77%, AMD Apr 2025 +82%,
  UNH Aug 2025 +46%, ORCL Feb 2026 +34%; weakest AMD / F Sep 2022 -5 / -6%, NFLX Apr 2022 +2% (-17% at day 21).
- Bad years before 2021: 2000 (-4% at 63d, worst -44%), 2007 (-19%), 2008 (+3%, worst -52%), 2012 (-16%, worst -50%):
  crashes that kept crashing. The 63-session hold beats 21 in every era, but the tail is real -> hold 2-3 months, smaller size.
- Caveat: ST is today's survivors; a -60% stock that went to zero is not in it. This bias is largest exactly here.

## Sharpe-3 round 22 (2026-12-22): single-stock option IV signals refuted (interim, 30 OOS months)
- Data: ThetaData STANDARD tier, EOD greeks at each month-end (`option_history_greeks_eod`, expiration=*, one day per call, max_dte 50, strike_range 6). Universe: top 200 by 60-day median dollar volume, price > $5 (DB candles incl. delisted). Per (stock, month-end): the expiration with DTE nearest 30 in [14, 50]; ATM strike nearest the underlying. Code: `backend/sharpe3_ivfetch.py` → `backend/_iv_month/*.parquet` (one file per month, resumable, newest first); signals `backend/sharpe3_iv.py` → `_eq_iv.csv`.
- Fetch cost: about 7.5 s per call server-side; 4 threads hit the concurrency cap (no speedup, more give-ups), 2 threads about 2.5-4 months per hour; 190-198 of 200 names per month return usable chains.
- Signals: monthly quintile long/short, equal weight, 10 bp per side; weights start 2 trading days after the month-end (no look-ahead). cp_spread = call IV − put IV at the ATM strike (long high; Cremers-Weinbaum), skew = 25-delta put IV − ATM IV (long low; Xing-Zhang-Zhao), iv premium = ATM IV − 21-day realized vol (long low).
- Data covered when judged: Feb-Apr 2020 and Jun 2024-Dec 2026 (30 OOS months). Sharpe, not vol-scaled:

| signal | OOS (Jun 2024+) | 2024 | 2025 | 2026 | Feb-Apr 2020 (crash, ~60 days) |
|---|---|---|---|---|---|
| cp_spread | 0.28 | −0.03 | 1.08 | −0.24 | 5.23 |
| skew | −0.62 | −0.59 | 0.11 | −1.20 | 0.89 |
| iv premium | −0.04 | −2.02 | 2.28 | −1.33 | 3.27 |

- The 2020 numbers come from about 60 days of the crash and are not evidence. Out of sample, no signal comes near the 1.74 needed at zero correlation; for the full 2023+ OOS to reach 1.74, the 18 missing months would need Sharpe above 4. No IS window exists to pick a p4 weight, so no blend was run. Verdict: refuted. The fetch keeps running to fill 2023 to mid-2024 for the record.
- Best result is unchanged: p4 + .5 earnings yield, OOS 2.62.

### Playbook on ~410 of today's index names, incl. banks (2026-12-22, scratchpad spx.py; today's list, survivor bias remains)
ST is mostly big tech + 50 old blue chips. On a pasted list of ~410 current index names (342 not in ST), playbook exit,
1999-2020 | 2021+ (n, mean, win, share <= -10%; 63-session hold mean):
| group | 1999-2020 | 2021+ |
|---|---|---|
| all ~410 | 3,355, +4.25, 64%, 17%; 63d +11.7 | 713, +4.30, 68%, 11%; 63d +11.4 |
| not in ST (new names) | 2,807, +4.02, 64%, 18% | 597, +4.24, 67%, 12% |
| 4% rules | 2,445, +3.48, 62% | 560, +4.17, 68% |
| 4% + volume >= 1.3x | 1,469, +4.53, 65%, 14% | 336, +4.99, 72%, 7% |
| 4% + volume < 1.3x | 964, +1.85, 57%, 20% | 222, +2.88, 64%, 13% |
| RSI first < 25 | 910, +6.32, 69%; 63d +21.8 | 153, +4.81, 67%; 63d +16.6 |
| RSI25, listed < 2 years | 120, +3.11, 58%, 24% | 17, -1.08, 47%, 41%; 63d -5.7 |
| RSI25, listed >= 2 years | 790, +6.81, 70% | 136, +5.55, 69%; 63d +19.5 |
| drop -20..-30 / -30..-40 / -40..-50 / -50..-60 / -60%+, 63d | +8.1 / +5.8 / +12.8 / +15.5 / +26.3 | +9.9 / +10.8 / +8.3 / +15.4 / +18.3 |
By year (all names): 2020 543 trades +13.0%, 2022 285 +2.4%, 2023 75 +7.2%, 2024 36 -0.3%, 2025 167 +7.2%, 2026 103 +5.2%.
- The edge holds outside big tech (+4.0..+4.2 on names never tested), with a fatter tail (17-18% lose >= 10% vs 14%).
- The volume filter holds on the new names in both periods (+2.7 / +2.1 pts per trade): the strongest confirmation so far.
- Deeper crash -> bigger 63-session move holds broadly (-50%+: +15..+26%), with p5 -36..-50%.
- RSI first < 25 on names listed < 2 years is bad (2021+ n 17, -1.1%, 41% lose >= 10%): skip or wait for a 4% day there.
- Banks (ST: BAC, JPM, C, WFC, GS, MS, AXP; 21d close / 63d): 1999-2020 87, +5.6 / +9.8 | 2021+ 15, +6.8 (93% win) / +10.1.
  BAC: 18 signals since 1999; 2008-09 RSI25 at -50 / -60 / -83%: +12 / +59 / -30% at day 21, +40 / +9 / +24% at 63.
- Live 2026-12-22 (all ~410): BUY MSFT (12-17, vol 1.36x); WATCH (2nd dip, waiting for a 4% day) ADM, CFG, COF, CRM, MTB, RF,
  TFC, WSM: five regional / consumer banks.
TODO (other machine): same with delisted names (PIT 500), as logged above; consider widening the scanner universe from ST to the
current index once PIT confirms.

### Volatility during the 4% day + volume >= 1.3x trades (2026-12-22, ~410 index names, scratchpad tradevol.pkl)
| | 1999-2020 (1,469) | 2021+ (336) |
|---|---|---|
| annualized vol during the trade (median) | 51% (stock's prior year 36%, QQQ 41%) | 34% (prior 35%, QQQ 24%) |
| typical daily move | 2.7% | 1.7% |
| worst single day (median / worst 10%) | -5.1% / <= -10.6% | -3.7% / <= -7.8% |
| lowest point vs entry (median) | -7.6% | -6.1% |
| trades dipping below -5 / -10 / -20% at some point | 64 / 38 / 14% | 60 / 21 / 4% |
| highest point vs entry (median) | +12.3% | +10.0% |
| biggest drop from the trade's own peak (median / worst 10%) | -10.0% / -23.2% | -7.1% / -15.8% |
| winners that first dipped below -5% / -10% | 48% / 21% | 49% / 7% |
Read: most trades go under water first (60% touch -5%); half of the winners do. Holding with no stop means sitting through a
median -6% dip and a -7% pullback from the peak. Position size has to make a -10..-20% swing tolerable. MSFT now: 20d vol 38%.

### NOTE / TODO: scan the whole index every day, and WATCH names near the close (user request)
WATCH names (2nd dip in place, waiting for the 4% up day) need watching every session: the signal is the 4% close on >= 1.3x
volume, and the entry is the next open. Today's scanner covers ST + PIT top-100 only; the ~410-name run found 8 WATCH names
(ADM, CFG, COF, CRM, MTB, RF, TFC, WSM) that ST alone would mostly miss.
1. Universe: widen the live scanner to the current index (~500), once the PIT 500 test (delisted names) confirms the edge there.
2. Intraday check near 15:50 on WATCH names: up >= 4% and >= 1.5x 60d std so far, volume pace vs the 50d average; alert so a
   close order or next-open order can be placed. (Buying before the close loses: see Intraday momentum check; alert only.)
3. Slack line per WATCH name each day: drop, RSI, days left in the 10-session window, the price that makes +4%.

## 2026-12-22 — Swing playbook on ~85 high-volatility growth names (scratch `swing/hivol.py`, `hivol_rsi.py`; today's list, survivor bias)
Names: RKLB HOOD COIN PLTR SOFI IONQ MSTR AFRM UPST SNOW NET SHOP TSLA MARA RIVN LCID CVNA ASTS OKLO SMCI APP CRWD TTD ENPH PLUG NIO SE RBLX PATH AI CELH HIMS QBTS SOUN GME AMC and others, 2015-2026. Same rules (next-open entry, +20% target or day-21 close, no stop).
- 2nd-dip + up day, dd -20..-50% (avg / median / win / lose>=15%), volume >= 1.3x vs < 1.3x:
  - 4% day: all +3.1 / +4.1 / 65% / 13% vs +1.2; 2021+ +3.3 / +4.2 / 70% / 13% vs -1.0 / 47%
  - 6% day: all +3.8 / +4.3 / 67%; 2021+ +4.4 / +5.6 / 72%
  - 8% day: all +4.7 / +7.0 / 67%; 2021+ +5.6 / +11.3 / 74% / 16% (n 38). Without volume 2021+ -1.6.
  - Large caps (ST, 4% + vol, 2021+) for reference: +5.5 / 82% win. High-vol names earn less per trade with more big losers on the 4% day; a bigger up day (8%) brings them back to large-cap quality. Volume is required (no-volume trades lose since 2021).
  - Depth -40..-50%: +0.1 avg, 20% big losers; -20..-40%: +4.0 / 68%. Listed < 2y: +2.1 / 58% / 19% big losers.
- RSI first < 25, dd <= -50% (n 427): vol >= 1.3x +5.8 / median +15.3 / 65% / 15% big losers vs < 1.3x +2.5 / 55% / 21%. 2021+ older names +3.4 / 58%, young +7.9 / 66% (63d -2.6). The Oct-Nov 2026 speculative slide gave mostly losers (SOUN, OPEN, MSTR, MARA, QBTS early signals) -> deep-crash knife catching works in V rebounds (Apr 2025, Feb 2026), not in a slow slide.
- Verdict: usable with stricter rules: 8% up day on >= 1.3x volume (or RSI25 with volume), smaller size (half a large-cap slot: daily moves 2-3x larger). Not a new sleeve. Live 2026-12-22: BUY MSTR (RSI25, dd -73%, vol 1.79x), PATH (RSI25 12-15, 1.76x); HIMS RSI25 on low volume (skip); WATCH PATH, AI.
- TODO (other computer): rerun on PIT small/mid caps with delisted names (survivor bias is worst exactly here: busted growth names drop out); size by vol; 8% vs 4% threshold by 1y vol.

## 2026-12-22 — High-vol names: filters that raise the win rate (scratch `swing/hivol2.py`, `hivol2a-c.py`; ~85 names, today's list, survivor bias)
Same trades as above, vol >= 1.3x, +20% target / day-21 close. win rate pre-2021 (n) / 2021+ (n) shown to reject one-era filters. "cluster" = BUY signals across the 85 names in the 7 days up to the signal (washout breadth).
- 2nd-dip + up day (base 66%, avg +3.2, pre 57% / 21+ 70%, n 106):
  - close in the top 20% of the day range: 72% (65 / 74), avg +4.7, med +7.5
  - dd -20..-40%: 69% (59 / 74), avg +4.2
  - **close top 20% + dd -20..-40: 76% (67% n15 / 79% n34), avg +5.3, med +8.0, positive in 20 of 28 months** -> best robust rule
  - + (VIX >= 25 or QQQ < 200d): 84% (33% n3 / 94% n16), avg +7.7, h63 +26 -> works only 2021+ (pre 30-40%): lead, not rule
  - up >= 6 or 8% adds nothing once close-top-20% is in. Volume >= 2-3x mixed. Listed >= 2y + 1y vol < 60%: 79% (62 / 84).
- RSI first < 25, dd <= -50% (base 66%, avg +5.9, n 258):
  - **cluster >= 8 names: 78% (100% n8 / 76% n80), avg +11.8, lose>=15% 6%, h63 +29; 12 separate months, 9 positive**
  - cluster >= 5: 72%, avg +8.9, lose15 9% (20 months, 15 positive)
  - alone (cluster < 3): 61%, avg +2.0, lose15 21% -> skip lone deep-crash signals
  - VIX >= 25: 71% (93 / 68), avg +8.6
  - close top 20% almost never happens on RSI25 days (n 6).
- Read: deep-crash buys pay when many speculative names wash out together (Mar 2020, Jan/May 2022, Apr 2025, Feb 2026); a lone crash is stock-specific trouble. Clustered months are few (12): treat as a strong lead.
- Live 2026-12-22: MSTR (12-16), PATH (12-15), HIMS (12-11, low vol) form a cluster of ~3 -> below the 5-8 bar; the Nov 20 cluster (10 RSI25 names, 13 signals that week) went 7 of 10 up.
- TODO (other computer): PIT small/mid caps with delisted names; cluster measured on the whole universe (count / share of names giving RSI25 in a week); add the cluster count to the scanner alert.

- 2026-12-22 live breadth (scratch `swing/dec.py`): Dec-to-date QQQ +3.0% (-11.8% off 52w high), SPY +0.4%, IWM -2.6%, ARKK +8.9%. 85 high-vol names: Dec median +2.7%, 17% down >10% in Dec, median -41% off 52w high, 45% more than 50% off. ~410 index names: Dec median -1.7%, 8% down >10%. Deep-crash BUY signals per week (high-vol list): Nov 16-22 13 (the washout), then 2 / 3 / 2 in Dec -> December signals are lone (cluster < 5), not a new washout.

## 2026-12-22 — Washout clusters: a 94% win-rate swing rule (scratch `swing/clus.py`, `clus_a-d.py`; 85 high-vol + ~410 index names, today's lists, 2008-2026)
Every playbook BUY (scanner rules) on both lists, volume >= 1.3x. cluster = BUY signals across both lists in the 7 days up to and including the signal day (no look-ahead). Entry next open; exit at the first intraday high >= target (fill at max(target, open)) else close at max hold; no stop.
- Win rate rises with cluster size on deep-crash signals (RSI first < 25, dd <= -50%), +20% / 21d exit: HV cluster<3 51% (avg -1.4), >=5 72%, >=10 77%, >=20 80%; SP cluster<3 46% (avg -6.5), >=10 76%, >=20 80%. Crash signals alone lose money on average.
- Per-trade breadth filters look like 90-100% (e.g. index names with RSI<25 >= 10%), but they rest on 4-13 months: judge by episode. Buying QQQ / IWM on the same breadth signal: 18 episodes, QQQ 21d win 72% / 63d 72% (baseline any day 67 / 74%) -> breadth is not an index-timing edge; the edge is in the crashed stocks themselves.
- Target / max-hold grid (win%): the +20% target caps the win rate; smaller targets with a longer time limit raise it. Crash + cluster>=10: +5% 63d 98%, +8% 63d 96%, +10% 63d 94%, +15% 63d 91%, +20% 21d 77%.
- **RULE (candidate): crash signal (RSI first < 25, dd <= -50%, volume >= 1.3x) + >= 10 BUY signals across the ~500 names that week; sell at +10% (limit) or at the close of day 63.**
  - win 94% (n 336): pre-2021 94% (237), 2021+ 93% (99); HV names 94% (98), index names 94% (238)
  - avg +8.2%, median 3 sessions to exit, +0.72% per day held (control cluster<10: 84%, +3.6, 10 days, +0.16%/day)
  - 34 separate months, 31 positive, 25 with every trade winning. Losing months: 2021-12 -9.8 (6 trades), 2022-02 -3.8 (3)
  - the 6% losers are large: avg -26%, worst -49% (no stop): size small, one slot per name
  - +8% target: 95%, avg +6.4; +15%: 89%, avg +11.2
- Second rule: index up-day signal (4% day + volume) while >= 5% of index names have RSI < 25: +10% or 63d 93% (n 255) but 2021+ only 9 trades, 18 months, 16 positive; losers avg -9.5.
- Caveats: today's lists (survivor bias is largest in crashes: 2008 losers that went bust are missing), close-only cluster counts from the two lists, fills at the limit price. Live 2026-12-22: no cluster (2-3 crash signals a week in December; last >= 10 was Nov 16-22).
- TODO (other computer): rerun on PIT top-1000 with delisted names (OHLCV from the stack DB if available); cluster threshold as a share of the universe; add "signals this week" to the scanner alert and a cluster >= 10 Slack alert.
- Cluster-rule losers (21 of 336): 11 in Sep-Oct 2008 (market kept falling), OXY/SPG Mar 2020, DOCU/HOOD Dec 2021 and PYPL Feb 2022 (post-earnings collapses), CCL May 2022. No simple filter removes them: dd <= -80% 42/42 wins (small n), volume >= 2x 95%, cluster >= 20 94%, index RSI<25 >= 5% 95%. TODO: skip signals within ~10 sessions after an earnings gap; test a -30% catastrophe stop on the 2008 path.

---

# Summary, 2026-12-22: high-volatility stocks, win-rate filters and the washout cluster rule

All tests use today's stock lists (survivor bias: names that went bust are missing, so real results are lower).
Entry is the next open. Exit at the target (limit) or the close of the last day, no stop. Volume = signal-day volume / 50-day average.

## 1. The 94% rule: washout cluster

| Step | Rule |
|---|---|
| Signal | Stock down more than 50% from its high hits RSI(14) < 25 for the first time, volume >= 1.3x (scanner "BUY RSI first < 25") |
| Cluster | 10 or more scanner BUY signals across ~500 names (85 high-vol + ~410 index) in the 7 days up to the signal |
| Entry | Next open |
| Exit | Limit sell at +10%, else sell at the close of day 63 |

Results 2008-2026:

| | Cluster >= 10 | Same signal, cluster < 10 |
|---|---|---|
| Trades | 336 | 317 |
| Win rate | **94%** | 84% |
| Before 2021 / 2021+ | 94% / 93% | 85% / 82% |
| High-vol names / index names | 94% / 94% | |
| Avg per trade | +8.2% | +3.6% |
| Median days in trade | 3 | 10 |
| Gain per day held | +0.72% | +0.16% |
| Separate months | 34, 31 positive, 25 with every trade winning | |

Target choice (cluster >= 10, max hold 63 days):

| Target | Win rate | Avg |
|---|---|---|
| +5% | 98% | +4.6% |
| +8% | 95% | +6.4% |
| **+10%** | **94%** | **+8.2%** |
| +15% | 89% | +11.2% |
| +20% | 85% | +13.6% |
| +20%, 21 days (old exit) | 77% | +10.7% |

Why it works: a mass panic sells good and bad stocks together, and the rebound is sharp (median 3 days to +10%).
A stock crashing alone usually has its own problem: crash signals with fewer than 3 others that week won 46-51% and lost money on average.

Risks:
- The 6% losers are large: avg -26%, worst -49%. One loser erases ~3 winners. Use half a normal slot and spread over several names.
- 11 of the 21 losers came in Sep-Oct 2008 (market kept falling). Others: OXY / SPG (Mar 2020), DOCU / HOOD (Dec 2021) and PYPL (Feb 2022) after earnings collapses, CCL (May 2022).
- No simple filter removed the losers (deeper crash, more volume, bigger cluster all ~94-95%).
- Rare: ~2 episodes a year.
- Buying QQQ / IWM on the same breadth signal does not work: 72% win at 21 and 63 days, the same as any day. The edge is in the crashed stocks.

Second rule (fewer recent trades): large-cap 4% up day + volume while >= 5% of index names have RSI < 25: +10% or 63 days, 93% win (n 255), but only 9 trades since 2021.

Live, 2026-12-22: no cluster. December has 2-3 crash signals a week (AI, PATH, HIMS, MSTR: lone signals, skip). The last cluster >= 10 was Nov 16-22 (10 crash names on Nov 20, 7 of 10 up at the old +20% / 21-day exit).

## 2. Swing playbook on 85 high-volatility stocks

RKLB, HOOD, COIN, PLTR, SOFI, MSTR, IONQ, SMCI, TSLA, AFRM, CRWD, HIMS and others, 2015-2026, old exit (+20% or 21 days).

Up-day rule, 2021+, volume >= 1.3x:

| Up day | Avg | Median | Win | Lose 15%+ |
|---|---|---|---|---|
| 4% | +3.3% | +4.2% | 70% | 13% |
| 6% | +4.4% | +5.6% | 72% | 14% |
| 8% | +5.6% | +11.3% | 74% | 16% |
| any, volume < 1.3x | -1.0 to -1.6% | | 47-50% | 21-36% |
| Large caps, 4% + volume | +5.5% | | 82% | |

Filters that raise the win rate (checked in both eras):

| Filter | Win | Before 2021 / 2021+ | Avg |
|---|---|---|---|
| Base | 66% | 57% / 70% | +3.2% |
| Close in top 20% of the day's range | 72% | 65% / 74% | +4.7% |
| Close top 20% + drop only 20-40% | **76%** | 67% / 79% | +5.3% |
| + VIX >= 25 or QQQ < 200d | 84% | 33% / 94% | +7.7% (2021+ only: a lead, not a rule) |

Deep-crash rule (down > 50%, RSI < 25), volume >= 1.3x: base 66%; 5+ names the same week 72%; 8+ names 78% (6% lose 15%+); alone 61% (21% lose 15%+).

Wheel / covered calls on these stocks do not work: RKLB wheel lost money while the stock rose 5x; calls get blown through on stock-specific news.

## 3. "Style opposite" funds next to the QQQ wheel

Final QQQ wheel backtest: 31.3% a year, Sharpe 1.83, worst drop -9.6%, 2022 +26.6%.

| Fund | Return/yr (2020-03+) | Worst drop | 2022 | Corr to QQQ |
|---|---|---|---|---|
| SCHD | 14.1% | -28% | -3% | 0.63 |
| VTV | 13.5% | -31% | -2% | 0.70 |
| AVUV | 16.2% | -39% | -5% | 0.61 |
| XLU | 7.4% | -34% | +1% | 0.43 |
| XLP | 8.5% | -23% | -1% | 0.44 |
| ED | 8.5% | -30% | +16% | 0.13 |
| KR | 15.5% | -31% | 0% | 0.02 |
| KMB | -1.0% | -34% | -2% | 0.18 |
| VNQ | 4.8% | -39% | -26% | 0.58 |
| DBMF | 8.6% | -20% | +22% | 0.17 |
| KMLM | 5.4% | -31% | +24% | -0.14 |
| GLD | 12.4% | -35% | -1% | 0.20 |

They hedge tech, but the wheel already made money in 2022 and earns 2x or more. Tested mixes: 20% SCHD 27.0%; 20% DBMF 25.5% / -11.6%; 20% GLD 28.0% / -8.5% (best). Keep 100% QQQ wheel; gold is the only hedge worth considering.

## 4. December 2026 breadth

Dec 1-22: QQQ +3.0% (-11.8% from its high), SPY +0.4%, IWM -2.6%, ARKK +8.9%. High-vol names: median +2.7% in December but -41% from their highs, 45% more than 50% down. The washout was mid-November, not December.

## Open TODOs (other computer)
- Rerun the cluster rule on point-in-time top-1000 with delisted names.
- Skip signals within ~10 sessions after an earnings gap; test a -30% catastrophe stop on 2008.
- Cluster threshold as a share of the universe; add "signals this week" + cluster >= 10 alert to the scanner.
- Mix VTV / XLU / AVUV / VNQ / KMLM / ED / KR with the wheel (`sleeve_nonqqq.py`).

## 2026-12-22 — Cluster rule: market cap and Sharpe (scratch `swing/clus_cap.py`, `clus_sharpe.py`; S&P 400 / 600 lists from Wikipedia, today's members)
Crash signal + volume >= 1.3x, +10% or 63 days; cluster counted on the original ~500-name signal set.
- Mid caps (S&P 400): cluster >= 10 win 91% (n 319; pre-2021 90%, 2021+ 98%), 24 months 96% positive; cluster < 10 83%. Losers avg -34%.
- Small caps (S&P 600): cluster >= 10 win 93% (n 453; 93% / 91%), avg +7.4, 35 months 94% positive; cluster < 10 82%. Losers avg -31%.
- Works at every size: large 94%, high-vol 94%, mid 91%, small 93%. (One bad Yahoo price inflates the mid-cap "cluster < 10" average; win rates unaffected.)
- Portfolio, 2008-2026, K equal slots (1/K of equity per entry), cash at 0%, signals taken in date order:
  | universe | K | trades | win | CAGR | Sharpe | max DD | invested | Sharpe when invested |
  |---|---|---|---|---|---|---|---|---|
  | ~500 | 5 | 128 | 91% | 11.2 | 0.59 | -45.6 | 17% | 1.32 |
  | ~500 | 10 | 191 | 91% | 8.5 | 0.56 | -36.2 | 17% | 1.26 |
  | ~500 | 20 | 268 | 93% | 6.4 | 0.60 | -28.8 | 17% | 1.38 |
  | ~500 + mid + small | 5 | 180 | 90% | 13.3 | 0.63 | -54.1 | 20% | 1.32 |
  | ~500 + mid + small | 10 | 292 | 89% | 10.9 | 0.61 | -47.9 | 21% | 1.31 |
  | ~500 + mid + small | 20 | 430 | 90% | 8.0 | 0.54 | -43.3 | 21% | 1.17 |
  SPY same period 10.9 / 0.62 / -52. All-cap K10: 2021+ 21.1% / Sharpe 0.93 / -20.9; best years 2022 +53.6, 2025 +31.2, 2016 +29.0; 2020 -4.4.
- Read: 90% win rate does not mean a high Sharpe. Money sits idle ~80% of the time (Sharpe ~0.6 standalone, ~1.3 while invested), and the rare losers arrive together: max DD -48% (Jun 2019 peak -> 2020-03-18) came from slots filled in the first Feb-Mar 2020 wave that kept falling. Use it as an occasional sleeve on spare cash, not a standalone strategy.
- TODO: delay entry until the cluster peaks / breadth turns (avoid the first wave), a -30% catastrophe stop, cap total exposure per cluster; mix its equity with the wheel (other computer: wheel equity series).

## 2026-12-22 — Cluster rule mixed with a base (never in cash) + "stock rising on its own" (scratch `swing/clus_mix.py`, `alone_up.py`)
Never in cash: all money not in a cluster trade sits in the base (QQQ or SPY, open/close prices). Each cluster entry sells base for 1/K of equity (total cluster exposure capped), exits buy the base back. cagr / sharpe / max dd, 2008+ | 2021+:
| setup | avg in trades | all | 2021+ |
|---|---|---|---|
| QQQ alone | 0 | 15.6 / 0.75 / -49.4 | 14.5 / 0.70 / -35.1 |
| QQQ + ~500 names K10 cap 100% | 4.8% | 23.2 / 0.89 / -49.5 | 27.2 / 0.95 / -34.6 |
| QQQ + ~500 K10 cap 50% | 3.6% | 20.9 / 0.86 / -43.4 | 21.7 / 0.85 / -34.6 |
| QQQ + ~500 K20 cap 50% | 2.5% | 19.5 / 0.85 / -45.9 | 20.7 / 0.86 / -30.1 |
| QQQ + all caps K10 cap 100% | 8.6% | 25.2 / 0.91 / -57.4 | 31.2 / 1.02 / -32.3 |
| QQQ + all caps K10 cap 50% | 5.3% | 21.8 / 0.89 / -50.3 | 23.9 / 0.93 / -30.7 |
| QQQ + all caps K10 cap 50% + 30% stop | | 19.0 / 0.82 / -52.1 | 19.6 / 0.82 / -32.6 |
| SPY alone | 0 | 10.9 / 0.62 / -51.9 | 13.6 / 0.84 / -24.5 |
| SPY + ~500 K10 cap 100% | 4.8% | 18.7 / 0.79 / -50.2 | 26.6 / 1.04 / -30.4 |
| SPY + all caps K20 cap 50% | 4.6% | 16.0 / 0.76 / -52.4 | 22.0 / 1.04 / -22.3 |
- Read: funding cluster trades from the base adds 4-10 pts CAGR and raises Sharpe (QQQ 0.75 -> 0.89, SPY 0.62 -> 0.79) with the same drawdown; only ~5% of money is in trades on average (median 3 days). The 30% stop hurts. Sanity: largest trade +83% (CLSK 2020-03, real gap), no bad prints in the ~500 set.
- TODO (other computer): same overlay on the final QQQ wheel equity (cluster slot funded by closing / skipping puts, floor+1 sizing, no margin-call risk on a -10% gap).
- Stock rising on its own (up >= 4% on volume >= 1.5x; "alone" = < 1% of ~1,500 names up 4%+ that day; from next open, vs SPY): all events n 89,906 beat SPY over 63d 49%, +10%/63d win 74%. Alone 48% / 73%; alone + QQQ down 48% / 73%; alone + new 52w high 50% / 73% (2021+ mean +0.1); alone + near high 49% / 71%. Alone + crashed (dd <= -40%) +10.3 vs SPY / 81%. Crowd (>= 10% of names up 4%+) + crashed: +17.8 vs SPY, beat SPY 59%, +10%/63d 88% (pre-2021 mean +23, 2021+ +2.7). Crowd + new high 47% / 68%.
- Read: a stock rising alone is a coin flip vs SPY (means are lifted by a few big winners and survivor bias). Strength alone is not an edge; the edge is buying crashed stocks when the crowd turns (washout + rebound breadth).
- Same window as the final wheel (2020-03-02+): QQQ alone 18.8 / 0.81 / -35.1; QQQ + cluster (~500, K10) 31.0 / 0.97 / -45.2; all caps 31.0 / 0.93 / -53.8; final wheel 31.3 / 1.83 / -9.6. The cluster adds ~12 pts on a QQQ base but buys during crashes, when the wheel is also assigned: on the wheel it should add return and drawdown together. Not adopted until tested on the wheel equity (TODO above).

## 2026-12-22 — Sectors moving as a group inside SPY (scratch `swing/sect.py`, `sect2.py`; GICS from Wikipedia S&P 500/400/600, 1,391 names with prices, today's members, 2008+)
- Capture vs SPY (avg ETF move / avg SPY move on SPY up | down days): XLK 1.18 | 1.15, XLF 1.18 | 1.22, XLE 0.97 | 0.99, XLV 0.70 | 0.67, XLY 1.09 | 1.08, XLP 0.52 | 0.49, XLI 1.01 | 1.02, XLB 1.03 | 1.06, XLU 0.53 | 0.50, XLRE 0.68 | 0.69, XLC 0.99 | 1.00. Symmetric everywhere: no sector rises more than it falls with SPY.
- Sector washout (share of a sector's names with RSI14 < 25 >= 20/30/40%, 21-session cooldown); "sector alone" = < 5% of all names at RSI < 25, "market-wide" = >= 10%:
  - sector ETF vs SPY next 63d: market-wide -0.3 to -0.7, beat SPY 44-51%; sector alone (20%) -2.3, beat SPY 39% (n 18). No ETF edge; a sector crashing alone keeps lagging.
  - crashed names inside (RSI < 25, dd <= -30%), +10% / 63d: market-wide 76-82% win, avg +4.4 to +5.2; sector alone 77% win but avg +0.7 (n 81).
- Sector rally (>= 20-40% of names up 4%+ the same day): sector ETF vs SPY 63d -0.2 to +1.5, beat SPY 38-59%: no follow-through edge.
- Sector rotation (9 SPDRs, monthly, top-3 vs bottom-3 by past excess return): no momentum (top-bottom -0.5 to +0.2%/period, win 45-52%). After SPY fell > 3% in the past month, the laggards beat the leaders over the next 3 months: top-bottom -1.95%, win 29% (n 34; pre-2021 -0.9, 2021+ -4.1) -> mild mean reversion: after a drop, the sectors that held up (defensives) lag the rebound.
- Read: same lesson as single stocks. The group that matters is the whole market: market-wide washouts pay, a sector or stock moving alone does not. Small lead: after an SPY drop, tilt to the sectors that fell most, not the ones that held.

## 2026-12-22 — TODO (other computer): final wheel + washout cluster trades (`engine/experiments/wheel_cluster.py`, `engine/reports/cluster_sleeve.csv`)
Cannot run here (no ThetaData chains; none of the committed equity_*.csv is the final wheel). cluster_sleeve.csv holds, per day 2020+, f = fraction of equity in cluster trades and r = their return, for ~500 / all-cap universes, K10 cap 100% / K10 cap 50% / K20 cap 50%, built in a QQQ-base switch sim (blending QQQ with it gives 29.7 / 0.93 / -45.2 vs the sim's 31.0 / 0.97 / -45.2 since 2020-03). The script blends it with the final wheel two ways: switch (money out of the wheel) and margin (wheel untouched, cluster on margin; max f printed for the -10% gap rule). Run: `python -m engine.experiments.wheel_cluster` and paste the table here. Expectation: cluster trades fire in crashes when the wheel is assigned (holding QQQ), so switch means selling assigned QQQ into the trades; watch 2020 and 2022.
- Cluster book since 2020 (~500, K10 cap 100%): active in 2020-03..06, 2021-12..2023-02, 2023-10..12, 2025-03..04, 2026-02..04, 2026-10..12. Exposure reaches 100% of equity in 2020-03, 2022-05, 2022-11, 2026-11 (the moments the wheel is assigned). Contribution to equity by month: 2020-03 -7.5%, 2020-04 +16.0, 2022-05 +11.0, 2022-06 -7.0, 2022-10 -8.9, 2022-11 +16.9, 2025-04 +18.3. On the wheel, prefer cap 30-50% so the account is never all-in on crashed stocks.

## 2026-12-22 — Goal: cluster rule at Sharpe 2 with idle cash in T-bills (`engine/experiments/swing_cluster/opt*.py`)
Sim: idle cash earns the 13-week T-bill (^IRX, avg 1.5%/yr 2008-26); K slots of 1/K equity; crash signals (vol >= 1.3x, cluster >= 10) on ~500 + S&P 400/600 names; +10% limit or 63d. Sharpe = repo convention (raw daily, as stats()); xs = minus T-bill.
- Entry indicators (wait up to 10 sessions for a confirmation, then buy next open), 2008+, K10 | K20 (cagr / sharpe / xs / max dd):
  - now (base): 11.0 / 0.65 / 0.57 / -49.0 | 8.2 / 0.58 / 0.49 / -44.4; 2021+ Sharpe 1.04 | 1.19
  - stock closes above prior high: 8.5 / 0.52 / -58.8 | 7.1 / 0.57 / -44.6
  - SPY up > 1%: 7.6 / 0.52 / -48.2 | 6.3 / 0.51 / -47.5
  - SPY at 5-day high: 6.0 / 0.51 / -38.3 | 4.1 / 0.41 / -41.7
  - VIX 10% off its 10-day peak: 7.4 / 0.51 / -58.5 | 7.0 / 0.56 / -46.0 (2021+ 1.42 / -6.9)
  - cluster count at half its 15-day peak: 6.1 / 0.49 | 4.9 / 0.47
  - RSI back above 30: 7.3 / 0.49 | 6.6 / 0.54
  - Refuted: every confirmation lowers win rate (87-91% vs 93%) and Sharpe; waiting misses the snap-back.
- Drawdowns of the base: 2020-03-18 -49% (slots filled in the first Feb-Mar wave), 2009-03 -31%, 2022-05 -21%. Years: 2009 +27.9, 2016 +23.2, 2022 +35.4, 2023 +22.0, 2025 +24.6, 2026 +32.9, 2020 -4.1.
- Sizing grid (opt2.py; target 5/8/10%, hold 10/21/63, K 10/20/40, cap, max new entries a day, slot x min(1, 20/VIX)): max 2-3 new entries a day + VIX scaling are what help: +10% / 63d, K20, 2 a day, VIX-scaled: 4.9 / Sharpe 1.08 / xs 0.77 / -8.6 (base K10: 11.0 / 0.65 / 0.57 / -49.0). Raw Sharpe near 2 appears only at tiny size (K40, +5% / 10d: 1.9% CAGR, Sharpe 1.92, xs 0.47): T-bill income over almost no volatility, not an edge.
- Short hedge = 1.0 x invested (opt3.py, opt5.py): SPY K20: 4.4 / 1.26 / xs 0.84 / -6.3; IWM K20: 4.2 / 1.32 / xs 0.87 / -4.5 (pre-2021 xs 1.00, 2021+ 0.77); IWM K40 3 a day: 3.1 / 1.64 / xs 0.89 / -2.4. Hedge 1.5 lower.
- More drop streams in one book (opt4.py; crash cluster 5-9 87% win, up-day in cluster 85%, up-day with index breadth >= 5% 93%, all up-days 83%): best xs 0.88 (crash c>=10 + all up-days, K30-40, hedged); they fire in the same drops, so they do not diversify each other.
- Time cuts (exit day 5 / 10 / 21 if red): win 66 / 79 / 85%, xs 0.63 / 0.65 / 0.80: refuted (losers recover; cutting sells the bottom).
- VERDICT on the goal (Sharpe 2 with idle cash in T-bills): not reached honestly. Ceiling ~0.9 excess-of-T-bill Sharpe (raw 1.3 at K20, 1.6 at K40). Reason: money is in trades ~20% of days and the trades of one episode move together, so Sharpe ~ sqrt(time invested) x ~1.5-2 while active. The cluster rule is a strong trade but a part-time one; Sharpe 2 needs a full-time base (the wheel at 1.83) with the cluster as an overlay (wheel_cluster.py TODO).
- Best practical config: crash signal + cluster >= 10, buy next open, at most 2 new names a day, slot = equity / 20 x min(1, 20 / VIX), +10% limit or day 63, short IWM = 1.0 x the open positions, idle cash in T-bills: 4.2% / Sharpe 1.32 / xs 0.87 / max DD -4.5%.
- More tries (opt6.py): ranking the day's names by depth / shallowness / volume: xs 0.76-0.79 vs 0.87 in signal order (refuted). Index RSI(2) < 10 above the 200d, exit close > 5d MA (SPY / QQQ / IWM, 138-160 trades, 69-74% win): xs 0.26-0.43 alone; added to the cluster book xs 0.68-0.73 (lower). 
- Since 2020-03 the hedged K20 book: 6.5% / Sharpe 1.46 / xs 0.79 / -4.5; K10 9.2 / 1.11 / -8.8; unhedged K20 7.7 / 1.29 / -8.6.
- The wheel already is "move money in drops, park the rest in T-bills" (puts after down days, collateral in T-bills, raw Sharpe 1.83). The route to Sharpe 2 is the wheel + this low-drawdown book: cluster_sleeve.csv now has x_hedged_K20 / x_hedged_K10 / x_unhedged_K20 (excess-of-T-bill return per unit of equity) and wheel_cluster.py prints "overlay" rows = wheel + x. TODO (other computer): run it; adopt only if Sharpe >= 1.95 with OOS not lower and max DD within the -10% gap rule.
- Short-term reversal, full-time and hedged (rev.py: buy the 20 worst 5-day losers of ~410 index names, hold 5 days, short SPY, cash at T-bills): gross xs 0.86, with 10 bp a side -0.33 (N10-40, H3-10 all <= 0.15). Refuted: costs eat it.
- Real-price check of the overlay (wov.py, wov2.py): the 60+ ThetaData wheel equity curves in engine/reports/wheel_diversify_equity*.csv (other underlyings, "down" rule, 2020-03..2026-12) + the hedged K20 cluster book (x_hedged_K20, excess of T-bill). Correlation with each wheel -0.05..0.23; Sharpe gain on average +0.16 (xs +0.17), e.g. LLY 1.25 -> 1.36, KO 1.07 -> 1.28, XLE 1.05 -> 1.20, WMT 1.01 -> 1.17. Equal-weight baskets of the top wheels by in-sample (<= 2023) Sharpe, Sharpe all / OOS 2024+: top 5 1.61 / 1.09 -> +1x book 1.78 / 1.32; top 8 1.68 / 1.17 -> 1.79 / 1.41 (max dd -9.2 -> -9.0); top 12 1.62 / 1.13 -> 1.69 / 1.32. 1x is the best size: 1.5-3x raises CAGR (to 27%) but lowers Sharpe.
- Read: on real wheels the cluster book adds ~+0.1-0.2 Sharpe and ~+4 pts CAGR with no extra drawdown, and more out of sample. Applied to the final QQQ wheel (1.83) that points to ~1.95-2.0, and to the no-margin stack (1.95) to ~2.05-2.1. The QQQ wheel itself still has to be run on the ThetaData machine (wheel_cluster.py overlay rows).
- No-selection baskets of all 70 real wheels with full history (wov3.py; avg pairwise corr 0.19), raw Sharpe / xs / max dd, OOS 2024+ raw:
  - equal weight 11.8% / 1.17 / 0.88 / -12.6 (OOS 1.21) -> + 1x book 15.5 / 1.29 / 1.04 / -11.5 (OOS 1.39)
  - inverse-vol (63d trailing): 6.9 / 1.91 / 1.09 / -6.3 (OOS 3.36) -> + book 10.6 / 1.70 / 1.22 / -10.6
  - single-name wheels inverse-vol: 7.8 / 2.03 / 1.25 / -5.4 -> + book 11.4 / 1.76 / 1.30 / -7.7
  - Raw Sharpe ~2 (and OOS 3.4) only where inverse-vol tilts to near-idle wheels earning T-bills (2024+ T-bill ~5% at ~2% vol): the same T-bill artifact; excess-of-T-bill Sharpe tops out at 1.30. The book always raises xs Sharpe (+0.13..+0.24).
- GOAL STATUS (Sharpe 2, idle cash in T-bills): best honest measured = xs 1.30 (raw 1.76), single-name wheels inverse-vol + cluster book; QQQ final wheel + book projected ~1.95-2.0 raw, to be measured on the ThetaData machine (wheel_cluster.py overlay rows).
- Mega-cap dip book (engine/reports/mega_news/contrarian_book.csv, d20/d30/d40 = buy mega caps 20/30/40% off, idle share in T-bills; 2017-11..): raw Sharpe 0.95 / 0.73 / 0.70 (xs 0.80 / 0.56 / 0.50); + hedged cluster book 1.03 / 0.84 / 0.80 (xs 0.89 / 0.68 / 0.62), corr 0.14-0.24. Not a route to 2.
- MEASURED, real prices: final QQQ wheel on the local ThetaData chains (engine/.cache/qqq_dte12, real.py setup with the current wheel(): tie-break by spread, fill 0.5, earnings block; 5 start offsets; swing_cluster/wq.py) + cluster book. Correlation wheel vs hedged K20 book 0.13. cagr / Sharpe [range over offsets] / xs / max dd | IS Sharpe | OOS 2024+ Sharpe:
  - wheel alone 27.3 / 1.47 [1.36-1.60] / 1.31 / -16.3 | 1.51 | 1.42
  - + hedged K20 book 1x 31.4 / 1.57 [1.45-1.70] / 1.41 / -16.4 | 1.60 | 1.54
  - + hedged K20 1.5x 33.4 / 1.58 / -16.9; 2x 35.4 / 1.58 / -18.2; hedged K10 1x 34.5 / 1.57 / -18.3; unhedged K20 1x 32.6 / 1.51 / -18.7
  - Read: the book adds +4.1 pts CAGR and +0.10 Sharpe at the same drawdown, in both halves. The 1.95-2.0 projection was too high: this run's wheel baseline is 1.47 (the 31.3 / 1.83 headline is one tie-break path; the log's coin-flip median is 29.9 / 1.65). Sharpe 2 is not reached; best measured 1.57-1.58. Candidate for adoption: wheel + hedged K20 cluster book 1x, funded from idle T-bill cash (needs margin room when assigned; check against the -10% gap rule before going live).
- QQQ wheel (measured) + a fixed slice of all 70 real wheels (equal weight, corr 0.60 with the QQQ wheel) + book: 80/20 28.1 / 1.59 / -14.7 (OOS 1.56); 60/40 24.8 / 1.59 / -13.6; 50/50 23.2 / 1.58 / -13.1. Diversifying wheels trims drawdown but not Sharpe (1.47 -> 1.50 without book). Ceiling measured: Sharpe 1.59. GOAL (Sharpe 2) NOT REACHED on real prices; the cluster book is a consistent +0.10 Sharpe / +4 pts CAGR add-on.
- Drop-aware wheel on real chains (wq2.py; washout days = >= 10 cluster signals in 7 days (154 days) or VIX >= 25 (353); puts sized lev x cash or sold at a higher delta only on those days): lev 1.25 / 1.5 Sharpe 1.42-1.46 (base 1.47), CAGR +1.4..+6.3 pts, dd -16.8..-20.3; put delta 0.30 / 0.40 Sharpe 1.28-1.36; lev 1.25 + delta 0.30 + book 1.38-1.41 (vs base + book 1.57). Refuted: leaning harder into drops adds return and drawdown in proportion, never Sharpe (as in the earlier regime / sleeve-sizing results). Best measured remains wheel + hedged cluster book 1.57 (1.59 with a 20% all-wheels slice).
- 2026-12-23: RSI(2) 15-ETF carve-out from guarded stack+sleeve (slot 1/15): 41.80 / 2.59 raw, excess 2.38 (IS 2.56, OOS 2.16) vs base 42.21 / 2.49, excess 2.29; same Sharpe as the 50% blend at ~18 pts more CAGR. Bigger slots worse. Sharpe 4 not reached. reports/rsi2_carveout.md.
- 2026-12-23: RSI2 carve-out on the live stack alone (slot 1/15): 43.96 / 2.42 / -9.97 (OOS 40.02 / 2.20) vs 44.90 / 2.36 / -10.98 (OOS 42.52 / 2.17); +0.03 OOS Sharpe for -2.5 OOS CAGR, not worth live code. reports/rsi2_carveout.md.

## (107) 2026-12-23 crypto funding carry (engine/reports/stack_crypto_carry.md)
- BTC/ETH spot-perp carry: raw Sharpe 6-6.5, excess of T-bill 4.1 all / 1.7-1.9 OOS. 75% carry + 25% mix: raw 4.58 (OOS 3.68) but excess 3.85 / 2.52, CAGR 20%. Cash artefact, exchange tail risk; on margin adds nothing.

## (108) 2026-12-23 free futures trend (engine/reports/stack_futures_trend.md)
- 26 yfinance futures, TSMOM 63/126/252d + XS momentum: IS ~0.7, OOS -0.15..0.37; no lift (mix OOS 2.43-2.51 at IS weight). Sharpe 4 unreached.

## (109) Simple stack c0 a1 m1 + add-ons (2026-12-23)
No calendar, no shells. Regime sleeve 12%/3% + flagship 0.2 + BTC 0.1 = 69.9/2.60/-11.9, IS 2.74, OOS 2.41 (base c0+4% sleeve 2.26 / OOS 2.06). Flagship carries OOS; BTC mostly IS. Report: engine/reports/stack_c0_simple.md

## (110) Full grid + QQQ-200d rotation (2026-12-23)
Simple stack + calendar + shells + put ratio, 216 combos picked on IS. Static best = flagship mix 3.01 / OOS 2.60. Rotation (below 200d: drop flagship/BTC, shells .2, put ratio .25) = 58.3/3.20/-9.7, IS 3.52, OOS 2.74, best honest OOS so far. Shells carry the lift over the simple stack; calendar adds ~0.04. Report: engine/reports/stack_full_grid.md

## (111) Flagship doubt + rotation without flagship (2026-12-23)
Flagship Oct-Dec 2026 run (-9.5%/3m) is its 3rd 3-month losing run and 2nd worst (2021-11 -15.5%). Rotation without flagship = 47.9/2.96/-8.7, OOS 2.44 (with flagship 3.20 / 2.74). Report: engine/reports/stack_no_flag.md

## (112) Flagship vs SPY (2026-12-23)
Corr 0.47. Flagship median +8.2% in SPY >+3% months, -2.2% in SPY <-3%, +1.2% in -3..0. Oct-Nov 2026 loss partly SPY (flat/down since June) but Oct -3.6% and Jul -8.5% are worse than its usual flat-month result. Report: engine/reports/flagship_vs_spy.md

## (113) Faster trend gates on flagship (2026-12-23)
QQQ 50d/100d, 50d>200d, flagship equity >50d/100d: all lower rotation Sharpe (3.10-3.16 vs 3.20; OOS 2.66-2.73 vs 2.74), no DD gain. Rotation made +11.4% Jul-Nov 2026 despite flagship. Keep ungated at 0.1. Report: engine/reports/stack_flag_gate.md

## (114) Flagship gate on SPY / IWM (2026-12-23)
SPY >200d/100d gates neutral (3.18-3.19 vs 3.20, OOS 2.74-2.75), never triggered Jul-Nov 2026. IWM >100d equal Sharpe, DD -9.4, +12.0% Jul-Nov. Fast (50d) gates lose. Report: engine/reports/stack_flag_gate_spy.md

## (115) Rotation in the live bot (2026-12-23)
engine/live/overlays_live.py: QQQ 200d regime at the last close; new sleeve P = weekly 1x2 put ratio (buy ~7-DTE put 1% OTM, sell 2 x 4% OTM), Down regime only, first session of the week, 0.54 x equity / (100 x spot) ratios (weight 0.25 x vol scale 2.15), closed on its expiry day. Backtest Down-regime P trades: 65, worst -1.77% / best +1.32% / median -0.04% of equity. Each run prints target weights of net liq for shells, flagship (0 unless SPY > 200d), BTC, wheel+sleeve, placed by hand. ComboLeg ratio now abs(leg sign). Tests: engine/tests/test_overlays_run.py (P opens only below 200d on the week's first session, closes on expiry).

## (116) Rotation improvements (2026-12-23)
Down stream: 1x1 put spread 1/4% (w .1) = 3.19 / OOS 2.73 vs 1x2 ratio 3.20 / 2.74, without the naked short tail. No Down stream: 3.14 / 2.68 (stream adds ~0.06). Regime QQQ 150/200/250d and SPY 150/200/250d: 3.09-3.24, OOS 2.64-2.74; QQQ 200d robust, keep. Report: engine/reports/stack_rot_improve.md

### P sleeve mechanics: 1x2 put ratio payoff and assignment (2026-12-23)
Per unit at spot 600: +1 put 594 (1% OTM), -2 puts 576 (4% OTM), 7 DTE, about zero net premium. Expiry P&L: above 594 about 0; max +18 pts at 576; back to 0 at 558 (~7% OTM); below 558 -1 pt per pt, like a naked short put. At 0.54 x equity / (100 x spot) units (2.7 on $300k): QQQ -10% in a week = -1.6% equity, -20% = -7%. Backtest (65 trades) never reached the tail: worst -1.77%.
Losses are cash: the bot closes P as a combo on expiry day (no assignment by design). Assignment risk remains from early assignment of deep ITM American QQQ puts after a crash, or an unfilled expiry close: 200 shares per unit at 576 (~$115k a unit). The overlay does not check for early-assigned shares. A 1x1 spread caps both to the debit paid.
## Sharpe-3 round 23: intraday momentum / overnight drift on ETF 1m bars (EODHD) — refuted
- Data: EODHD 1-minute bars (EODHD_API_KEY), regular hours, 2020-01-02 to 2026-12-11, about 680k bars and 1746 days per ETF. Fetch `backend/sharpe3_intraday_fetch.py` → `backend/_intraday/<T>.parquet`; endpoint probe `backend/eodhd_probe.py` (intraday 1m OK from 2020, news sentiment and insider transactions OK; US options marketplace 403, short interest 404).
- Test: `backend/sharpe3_intraday.py` → `_intraday_sig.csv`. Judged on SPY QQQ IWM DIA TLT IEF (the other 6 ETFs were still downloading).
- Rules, flat overnight unless stated, 1.5 bp per side (3 bp per trading day):
  - first 30m: sign(prior close → 10:00) × return 15:30 → 16:00 (Gao-Han-Li-Zhou intraday momentum).
  - open to 15:30: sign(open → 15:30) × return 15:30 → 16:00.
  - overnight: always long close → next open.
  - basket = per-ETF streams scaled by IS vol, averaged.
- Sharpe (IS 2020-03-03..2022, OOS 2023+):

| stream | net IS | net OOS | gross IS | gross OOS |
|---|---|---|---|---|
| SPY first 30m | −1.34 | −1.85 | −0.33 | 0.27 |
| SPY open to 15:30 | −1.00 | −3.47 | 0.02 | −1.33 |
| SPY overnight | −0.05 | 0.42 | 0.39 | 1.19 |
| QQQ overnight | −0.03 | 0.69 | 0.37 | 1.25 |
| IWM overnight | 0.66 | 0.47 | 1.03 | 1.04 |
| TLT first 30m | −1.47 | −2.43 | 0.33 | 1.36 |
| basket first 30m | −2.94 | −5.77 | −0.33 | 0.52 |
| basket open to 15:30 | −1.74 | −6.37 | 0.93 | −0.65 |
| basket overnight | −0.69 | −0.55 | 0.21 | 0.63 |

- Even before costs, no stream reaches the 1.74 needed at zero correlation with p4, and none is positive both IS and OOS above 1.1. The last-half-hour momentum documented for 1993-2013 is gone in 2020-2026 SPY (gross ≈ 0). The overnight drift is real but small (gross about 1.0-1.25) and the daily round trip costs more than it earns. No IS weight would be picked, so no p4 blend was run. Verdict: refuted.
- Best result unchanged: p4 + .5 earnings yield, OOS 2.62.
- Update, all 12 ETFs (adds GLD SLV USO XLE XLF EEM): basket first 30m net IS −3.27 / OOS −5.49 (gross −0.20 / 0.53); basket open to 15:30 net −2.36 / −6.33 (gross 1.06 / −0.98); basket overnight net −0.20 / −0.01 (gross 0.53 / 1.04). Best single stream GLD overnight net IS −0.16 / OOS 0.92 (gross 0.45 / 1.39); GLD first 30m gross 0.93 / 1.44 but net −2.42 / −1.56. Verdict unchanged: refuted.

### Live gap: calendar VIX gate (2026-12-23)
The pick "c3 a1 m1, calendars VIX>13" (2.37) gates new calendars on yesterday's VIX close > 13, but overlays_live.py opens D every week (the 2.31 row). Real names and gates per leg: engine/reports/stack_strategy.html section 1. A is a bull put credit spread (income), not protection.
## Sharpe-3 round 24: insider buys, news sentiment, analyst-surprise drift, pre-FOMC (EODHD) — refuted
- Data (EODHD, EODHD_API_KEY), fetch `backend/sharpe3_alt_fetch.py` → `backend/_alt/`:
  - insider.parquet: 157,419 open-market purchases (Form 4 code P), every US filer, 2020-01..2026-12-11. One 1000-row page per day; 30 busy days hit the cap and may miss some buys.
  - sentiment.parquet: daily news sentiment (count, normalized), 481 of the 500 most traded DB names, 483k rows.
  - earnings.parquet: 11,122 earnings reports for 419 names, with report date, before/after market, and consensus surprise %.
- Signals in `backend/sharpe3_alt.py` → `_eq_alt.csv`; p4 blend in `sharpe3.py` round 24. Universe: top 1000 by 60-day dollar volume, price > $5. 10 bp per side on stock turnover; signals dated d trade at the close of d+1.
  - insider any buy: purchases ≥ $25k, hold 60 sessions, minus the equal-weight universe. 13,750 events, about 44 names held.
  - insider cluster: the same, but ≥ 2 insiders of the firm within 30 days. 4,606 events, about 12 names held.
  - sentiment 5d weekly / 1d daily: quintile long/short on the count-weighted sentiment.
  - analyst surprise drift: quintile long/short on the consensus surprise %, from the first close after the report, for 60 sessions.
  - pre-FOMC SPY: long from the prior close to 14:00 on the 56 scheduled FOMC days (1-minute bars), 1 bp per side.
- Results (stream vol-scaled to 10%; IS 2020-03-03..2022, OOS 2023+; k picked on IS from 0/.25/.5/1):

| stream | gross IS | gross OOS | net IS | net OOS | corr p4 | IS-picked k | p4 OOS |
|---|---|---|---|---|---|---|---|
| insider any buy | long leg +4.9%/yr vs universe +24.5%/yr (spread S −0.66, all) | | −1.60 | −1.46 | 0.10 | 0 | 2.53 |
| insider cluster | long +6.0%/yr vs +24.5%/yr (spread S −0.60) | | −0.73 | −0.95 | 0.08 | 0 | 2.53 |
| sentiment 5d weekly | 0.05 | 0.10 | −1.08 | −1.29 | −0.17 | 0 | 2.53 |
| sentiment 1d daily | −0.15 | 0.09 | −3.61 | −6.56 | −0.14 | 0 | 2.53 |
| analyst surprise drift | 0.29 | 0.29 | −0.81 | −1.20 | 0.07 | 0 | 2.53 |
| pre-FOMC SPY | | | 1.21 | 0.40 | 0.11 | .5 | 2.54 (minus 10 best days 2.09) |

- Pre-FOMC by year: 2020 1.46, 2021 −0.88, 2022 1.97, 2023 0.24, 2024 0.92, 2025 0.52, 2026 −0.90. The drift was strong in 2022 and faded after.
- Insider buyers in 2020-26 picked stocks that lagged the market by about 19 points a year (insiders buy after falls). Sentiment and the analyst surprise carry no edge even before costs. Verdict: all refuted. Best result unchanged: p4 + .5 earnings yield, OOS 2.62.

## Sharpe-3 rounds 25-27: option return streams (INTERIM, fetch still running, 2026-12-23 10:15 UTC)
- Data: ThetaData `option_history_greeks_eod` (EOD bid/ask) and `option_history_quote` (10:00 1m quotes). A date range with `strike_range` takes ~100 s per call; a single strike over a range 0.3 s, so the fetch takes the ATM strike from a 1-day call and then that strike over the window. Server throughput is the limit (~3 events/min even with 2 sessions). Scripts: `backend/sharpe3_straddle_fetch.py`, `sharpe3_straddle.py`, `sharpe3_0dte_fetch.py`, `sharpe3_0dte.py`.
- Scope cut to save ThetaData time: pre-earnings = top 40 names by dollar volume (EODHD earnings dates); dispersion = SPY + AAPL AMZN META MSFT NVDA TSLA AMD AVGO GOOGL JPM NFLX V (+ recent listings KDC PIXY SNDK SPCX with little history). Skipped events are 4-byte "STOP" files in `_straddle/`.
- Round 25 pre-earnings straddle (ATM, expiry = first Friday after the report; buy at the ask 10 sessions before the last close before the report, sell at the bid at that close; short = the reverse). 373 of ~1000 events:

| side | n | mean/event | median | win | p5 | p95 | S IS | S OOS |
|---|---|---|---|---|---|---|---|---|
| long | 373 | −1.6% | −12.4% | 36% | −44% | +74% | −0.43 | 0.58 |
| short | 373 | −16.3% | −0.1% | 50% | −112% | +34% | −2.20 | −2.40 |

  Long OOS 0.58 rests on the right tail (median −10% OOS, win 37%); IS negative. Short loses every year. Verdict so far: refuted.
- Round 26 dispersion (month-end, short SPY straddle vs long single-stock straddles, 1 vega each, 21 sessions): only 2024-26 fetched so far. OOS 0.46 (2024 0.53, 2025 −0.56, 2026 1.48); short SPY straddle alone 0.27; long stock straddles 0.19. No IS yet.
- Round 27 SPY 0DTE iron condor (10:00 quotes, short strikes w OTM, wings w+1%, bid/ask + $0.65/contract/leg, held to 16:00, return on max loss). 728 of ~1030 days (2024-26):

| w | S | win | mean/day | worst | S minus 10 best days | by year |
|---|---|---|---|---|---|---|
| 0.5% | 0.78 | 78% | +1.30% | −100% | 0.16 | 2024 0.85, 2025 0.87, 2026 0.60 |
| 0.75% | 0.96 | 74% | +1.10% | −100% | 0.33 | 2024 0.55, 2025 1.52, 2026 0.67 |
| 1.0% | 0.70 | 48% | +0.55% | −100% | 0.00 | 2024 0.05, 2025 1.73, 2026 −0.10 |

  Positive but carried by a few days; far from the 1.74 a zero-correlation blend needs to lift p4 (2.53) to 3. Verdict so far: refuted for Sharpe 3; full history (from 2022-11) pending.
- Bug found: `core_candle` closes are dividend-adjusted, so settling SPY options on them breaches short puts that were really OTM (first run showed 2025 Sharpe −16). Settle options on unadjusted prices (EODHD 1m `_intraday/SPY.parquet` or ThetaData `underlying_price`).
- Best result unchanged: p4 + .5 earnings yield, OOS 2.62.
- Update 2026-12-23 11:15 UTC, 0DTE fetch complete (961 trading days 2023-01..2026-12; IS = 2023, OOS = 2024+), and p4 blend (`backend/sharpe3.py` rounds 25-27 block; k fixed at .5 because these streams have no 2020-22 IS):

| stream | S IS (2023 for 0DTE) | S OOS | minus 10 best days | corr p4 | p4 + .5·z OOS |
|---|---|---|---|---|---|
| condor 0.5% | 0.26 | 0.79 | 0.18 (all) | 0.01 | 2.59 |
| condor 0.75% | 0.68 | 0.96 | 0.41 (all) | 0.06 | 2.61 |
| condor 1.0% | 0.69 | 0.70 | 0.16 (all) | 0.08 | 2.53 |
| pre-earnings long (partial) | −0.35 | 0.53 | | 0.02 | 2.59 |
| pre-earnings short (partial) | −1.81 | −2.20 | | −0.00 | 1.89 |
| dispersion (2024-26 only) | | 0.42 | | 0.08 | 2.44 |
| short SPY straddle | | 0.25 | | 0.29 | 2.22 |
| long stock straddles | | 0.17 | | −0.15 | 2.62 |

  p4 alone OOS 2.53. The best option stream adds +0.08 at most; 0DTE condor refuted for Sharpe 3 (its edge sits in a few days and its loss days hit −100% of risk).
- Final read 2026-12-23 16:25 UTC: fetch stopped at 3405 of 4140 files (600 pre-earnings events, dispersion back to 2022). The rest is ~6 h more ThetaData time and cannot change the verdict:

| stream | S IS | S OOS | corr p4 | IS-picked k: p4 OOS | p4 + .5·z OOS |
|---|---|---|---|---|---|
| pre-earnings long (n 599, median −14.9%, win 33%) | −0.45 | 0.42 | −0.01 | 0: 2.53 | 2.53 |
| pre-earnings short (n 600, mean −14.3%, p5 −113%) | −1.83 | −2.63 | 0.03 | 0: 2.53 | 1.85 |
| dispersion (2022+) | 0.19 | −0.28 | 0.05 | 1: 1.87 | |
| short SPY straddle (2022+) | 0.65 | 0.00 | | | |
| long stock straddles (2022+) | −0.57 | −0.25 | | | |

  Dispersion by year: 2022 0.33, 2023 −0.33, 2024 −1.31, 2025 −0.64, 2026 1.47. Verdict rounds 25-27: all refuted. Best result unchanged: p4 + .5 earnings yield, OOS 2.62.

## Sharpe-3 round 28: every weak stream in one basket (2026-12-23) — refuted

Code: `backend/sharpe3.py` round 28 block. Inputs: every saved candidate stream (`_eq_*.csv`, `_intraday_sig.csv`; level columns converted to returns).
Selection and weights are fitted on IS (2020-03-03..2022) only: keep a stream if it has ≥ 250 IS days (500 cut the 2021+ factor streams), IS Sharpe > 0.3 and |corr with p4| < cap. Each kept stream is scaled to 10% IS vol. Two baskets: equal weight (k picked from a grid on IS), and IS mean-variance (ridge, shrunk toward equal weight).

| Run | Streams kept | Best blend | IS | OOS | OOS minus 10 best |
|---|---|---|---|---|---|
| p4 alone | – | – | 2.95 | 2.53 | 2.10 |
| corr cap .3 | 10 (EY, profitability, composite, 6 mom_pit variants, USO overnight; average pairwise corr 0.29) | p4 + 1.0 mean-variance | 3.01 | 2.58 | 2.14 |
| corr cap .3 | same | p4 + 1 equal weight | 2.84 | 2.45 | 2.00 |
| corr cap .6 | 16 (adds cb_pit, cb_st, reversal 5d, IWM/XLE/XLF overnight; average pairwise corr 0.20) | p4 + 1.25 mean-variance | 2.99 | 2.55 | 2.12 |
| corr cap .6 | same | p4 + 1 equal weight (the IS grid picks k 0) | 2.83 | 2.46 | 2.01 |

Excluded although their IS Sharpe is > 0.8:
- cb_pit (1.12, corr p4 0.44)
- cb_st (0.97, 0.51)
- reversal 5d weekly (1.05, 0.35)
- pre-FOMC (1.21, only 22 days)
- IV cp_spread / iv premium (1.53 / 0.98, only 66 days)

The correlated streams are already in p4's exposure and add little; the short streams have too few days to size on IS.

Verdict: refuted. The weak streams are correlated with each other (0.20-0.29) and with p4; pooling adds at most +0.05 OOS. Best result unchanged: p4 + .5 EY, OOS 2.62.

## Sharpe-3 round 29: earnings-announcement premium and term-structure-timed short vol (2026-12-23) — refuted

Code: `backend/sharpe3_r29.py` (writes `backend/_eq_r29.csv`). p4 daily returns are now saved to `backend/_p4.csv` (from `sharpe3.py`, everything before round 9), so a new stream can be tested in minutes. Blend: stream scaled to 10% IS vol (z), p4 + k·z, with k picked on IS (2020-03-03..2022) from 0..2 in steps of .25.

1. **Earnings-announcement premium** (Frazzini-Lamont, Savor-Wilson). Long each of the 419 names in `_alt/earnings.parquet` (EODHD) for the n trading days ending on the reaction day (the report day if BeforeMarket, else the next day), short SPY beta 1, 5 bp per side. The daily stream is the mean over open positions. Caveat: EODHD gives the realized report date.
2. **Short vol timed by VIX / VIX3M**: hold SVXY the day after the ratio closed below a threshold, else cash; charged BIL for financing.

| Stream | IS | OOS | OOS minus 10 best | corr p4 | IS k | p4 + k·z IS / OOS | p4 + .5 z OOS |
|---|---|---|---|---|---|---|---|
| EA premium 1d | 0.21 | 0.18 | −0.60 | 0.04 | 0 | 2.95 / 2.53 | 2.48 |
| EA premium 3d | 0.92 | −0.05 | −0.83 | 0.05 | .5 | 2.99 / 2.45 | 2.45 |
| EA premium 5d | 0.97 | 0.16 | −0.49 | 0.04 | .5 | 3.01 / 2.52 | 2.52 |
| SVXY VIX/VIX3M < .85 | −0.87 | −0.29 | −0.91 | 0.14 | 0 | 2.95 / 2.53 | 2.42 |
| SVXY < .90 | 0.10 | −0.30 | −0.72 | 0.21 | 0 | 2.95 / 2.53 | 2.30 |
| SVXY < .95 | 0.22 | 0.14 | −0.33 | 0.30 | 0 | 2.95 / 2.53 | 2.37 |
| SVXY < 1 | 0.66 | 0.55 | 0.10 | 0.33 | 0 | 2.95 / 2.53 | 2.43 |

The EA premium's IS Sharpe comes from 2020 (3d: 2.84, 5d: 2.38); in 2021+ it is about 0 in every year. The anomaly is gone in large caps. Timed short vol is correlated with p4 (0.14–0.33) and loses in 2022, 2024 and 2026.

Verdict: refuted. Best result unchanged: p4 + .5 EY, OOS 2.62.

## Sharpe-3 status after round 29 (2026-12-23): not reached, and what reaching it would take

- **Target math.** p4 has OOS Sharpe 2.53. Adding a stream with Sharpe s and correlation 0 at the best weight gives sqrt(2.53² + s²). Reaching 3 OOS needs s ≥ 1.61 at correlation 0; at correlation 0.2 it needs s ≈ 2.1.
- **Search so far.** 29 rounds, well over 150 candidate streams, all with selection and weights fitted on IS (2020-03-03..2022) only:
  - wheels on 50 stocks and 14 ETFs;
  - mean reversion, pairs, and crypto / CTA trend;
  - alternative-strategy ETFs (net of financing);
  - calendar and overnight effects, intraday momentum;
  - point-in-time factors, reversal, earnings drift and the announcement premium;
  - insider buys, news sentiment, pre-FOMC;
  - IV signals, straddles and calendars, dispersion, 0DTE condors;
  - timed short vol;
  - pooled baskets of all the weak streams.
- **Best results.** The highest OOS Sharpe of any low-correlation stream (|corr p4| < .2) with enough history is about 1.0 (0DTE condor 0.96, IS 0.68). None comes near 1.61. The best honest blend is p4 + .5 earnings yield, OOS 2.62. Sharpe 3 appears only with hindsight weights (round 7: IS-fit drops to OOS 1.34).
- **Data still unused.** These need a subscription the keys don't have:
  - ThetaData Pro flat files: full option-chain history for many names, enabling cross-sectional option strategies at scale;
  - ThetaData stock Value: intraday stock bars beyond EODHD's 12 ETFs;
  - futures term-structure / carry data (roll yields across commodities and rates);
  - short-interest / borrow data (EODHD has none).
- **Conclusion.** This is not a proof that Sharpe 3 is impossible. With the data now available, no stream close to the needed Sharpe 1.6 at low correlation has been found. The next step needs one of the data sources above.

## Sharpe-3 round 30: option flow from ThetaData EOD chains — O/S ratio, signed flow, pre-earnings flow (2026-12-24) — refuted

Code: `backend/sharpe3_flow_fetch.py` (data, `backend/_flow/`, one parquet per day) and `backend/sharpe3_flow.py` (writes `backend/_eq_flow.csv`, output `backend/_flow_r30.txt`).
Data: ThetaData Standard `option_history_eod`, whole chain per stock-day. Universe = top 50 by 60d median dollar volume, price > $5, at the previous month-end (top 100 on the first 13 days). 169 days fetched, every 20th trading day 2020-01-02..2026-12-04, plus a few early weekly days (the shared key gives ~20 days/hour). Signed volume = volume × sign(contract close − closing mid), a daily quote-rule proxy for buyer- vs seller-initiated flow; tick trade_quote takes ~60 s per name-day, too slow.
Trades: on each fetched day d, quintile long-short, enter at the close of d+1, hold 5 days, 10 bp per side on both legs. Pre-earnings: for names reporting within 1-5 days of a flow day, trade sign(flow) in the stock vs SPY through the reaction day. Blend: p4 + k·z (z = 10% IS vol), k picked on IS (2020-03-03..2022) over 0..2.

| Stream | Days held | S IS | S OOS | OOS without 10 best days | corr p4 | IS k | p4 blend IS / OOS | p4 + .5 z OOS |
|---|---|---|---|---|---|---|---|---|
| 1. O/S low − high (Johnson-So) | 805 | 0.59 | −0.01 | −1.40 | 0.01 | 0.5 | 3.00 / 2.53 | 2.53 |
| 2. Signed flow high − low | 805 | −1.21 | −0.69 | −1.51 | 0.01 | 0 | 2.95 / 2.53 | 2.42 |
| 2b. Signed flow low − high (contrarian, added after 2 came out negative) | 805 | 0.76 | −0.12 | −0.87 | −0.01 | 0.5 | 3.04 / 2.50 | 2.50 |
| 3. Pre-earnings flow sign | 463 | −0.19 | 0.30 | −0.65 | −0.03 | 0 | 2.95 / 2.53 | 2.53 |

By year: O/S −0.78, 1.0, 0.5, 0.18, −1.39, −0.14, 1.2 (2020..2026); signed flow high − low negative in 6 of 7 years (only 2026 +0.84), but the contrarian side nets only 0.76 IS / −0.12 OOS after 20 bp per round trip on both legs. Pre-earnings: positive OOS (0.30) but every OOS gain sits in the 10 best days.

Caveats: holdings cover 805 of ~1,750 days because only every ~4th week is fetched. The full daily set (5× the API time, about 3 more days of fetching) would fill the gaps but cannot turn an OOS Sharpe near 0 into the 1.6 needed. The daily quote-rule sign is a coarse proxy. True tick-signed flow needs trade_quote (~60 s per name-day) or ThetaData Pro flat files.

Verdict: refuted. Option volume and signed-flow signals in the top-50 large caps carry no tradable edge after costs. Best result unchanged: p4 + .5 EY, OOS 2.62.

## Sharpe-3 round 22 follow-up: IV call-put spread on the full OOS history (2026-12-24) — refuted

Code: `backend/sharpe3_ivfetch.py` (month-end ThetaData greeks EOD, top 200 names, `backend/_iv_month/`) and `backend/sharpe3_iv.py` (monthly quintile long-short, writes `backend/_eq_iv.csv`). Round 22 had a lead: cp_spread IS 1.53 on only 66 days, corr p4 −0.05.
Data now: 65 month-ends: all 48 OOS months 2023-01..2026-12, all of 2022, and 2020-01..04 plus 2021-05. The 18 missing months (2020-05..2021-12 except 2021-05) are all IS and cannot change the OOS verdict. The fetch was stopped to free the shared ThetaData key. `sharpe3_ivfetch.py` no longer saves a month where fewer than 80% of names returned (the cause of the earlier empty months).

| Signal | S all | S IS | S OOS | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| cp_spread (call IV − put IV, long high) | 0.26 | 0.92 | −0.01 | 5.23 | 4.24 | −0.42 | −0.37 | −0.70 | 1.08 | −0.24 |
| −skew | −0.59 | 0.43 | −1.02 | 0.89 | −1.74 | 0.35 | −3.04 | −0.19 | 0.11 | −1.20 |
| −IV premium (IV − RV) | 0.19 | 0.70 | −0.09 | 3.27 | 1.64 | −0.16 | 0.17 | −1.55 | 2.28 | −1.33 |

The IS Sharpe is just 2020 (4 months) and 2021 (1 month). On full OOS years cp_spread is negative in 3 of 4. No blend is needed: a stream with OOS ≈ 0 and corr ≈ 0 cannot raise p4's 2.53.

Verdict: refuted. The round-22 lead came from a small sample. Best result unchanged: p4 + .5 EY, OOS 2.62.
## 2026-12-23 — New target: max return with worst drop under -10% (real QQQ chains, engine/.cache/qqq_dte12; swing_cluster/dd1-4.py)
User changed the goal from Sharpe 2 (not reached honestly; best measured 1.57-1.59) to: most return with max drawdown > -10% on every one of 5 start offsets.
- Final QQQ wheel, puts sized on lev x cash (rest in T-bills), cagr / Sharpe / avg dd / worst-offset dd: 0.5 15.1 / 1.61 / -7.8 / -8.8; 0.6 17.5 / 1.56 / -9.6 / -10.6; 0.7 20.0 / 1.53 / -12.4; 0.8 22.4 / 1.51 / -14.1; 1.0 27.3 / 1.47 / -16.3 / -17.6. Worst drops: 2024-12-24 -> 2025-04-08 (tariffs) and 2020-03-06 -> 03-16 (one offset).
- Dynamic put sizing (lagged): min(1, 18/VIX) 20.5 / 1.47 / -15.9; min(0.8, 15/VIX) 17.3 / 1.52 / -12.6; VIX < 20 0.8 else 0.4 16.0 / 1.51 / -12.6; QQQ dd > -5% 1.0 else 0.5 20.7 / 1.40 / worst -17.6. Refuted: the drop comes from shares already assigned, so cutting new puts is too late; flat sizing dominates.
- Assigned-share stop (stop=(frac, wait)): worst drawdown unchanged at every size (gap days), CAGR -2..-10 pts, Sharpe lower. Refuted.
- Mixes (wheel lev + k x hedged K20 cluster book + slice of the 70 real wheels, equal weight), worst offset dd > -10%: lev 0.55 + book 0.5 + 20% wheels 17.2 / 1.68 / -9.8 (OOS 16.8 / -8.7); lev 0.5 + book 0.5 16.95 / 1.70 / -9.7 (OOS 16.8 / -7.3); lev 0.6 + book 0.5 + 40% wheels 17.0 / 1.63 / -9.8. Without the book the best is lev 0.6 + 20% wheels 16.3 / 1.58 / -9.6 or lev 0.5 alone 15.1 / 1.61 / -8.8. A full-size book (k >= 1) breaks the cap. Same top picks when chosen on 2020-23 only.
- RESULT: under a -10% cap the ceiling is ~17% a year. Simplest: puts on half the cash (lev 0.5, rest T-bills) + half-size hedged cluster book: 16.95% / Sharpe 1.70 / worst -9.7% (2024+: 16.8% / -7.3%). Floor+1 (more puts) goes the other way: about -17% worst.

## 2026-12-23 — Every edge combined, measured locally (real QQQ chains, swing_cluster/best_local.py; 5 start offsets, IS 2020-23, OOS 2024+)
Streams available here: real QQQ wheel (lev x cash), RSI(2) 15-ETF carve-out (rsi2_live rule, slots paid from wheel cash), BTC 20d trend (BTC-USD, prior-day signal, charged T-bill + 1.5%), hedged K20 cluster book (cluster_sleeve.csv x_hedged_K20). Corr with the wheel: RSI2 0.28, BTC 0.11, cluster 0.12.
- Full wheel (lev 1.0): alone 27.3 / 1.47 / worst -17.6 (OOS 25.6 / 1.42); + RSI2 28.4 / 1.56; + RSI2 + BTC .10 only when QQQ > 200d + cluster 1.0 = 38.6 / 1.84 / -19.2 (IS 1.94, OOS 32.6 / 1.71 / -15.9). BTC gated by QQQ 200d beats always-on (1.84 vs 1.80; OOS dd -15.9 vs -17.2). Every edge adds; the best row is the same picked on IS.
- Under the -10% cap (picked on IS: max IS CAGR with IS worst dd > -10%): lev 0.5 + RSI2 + BTC .10 above 200d + cluster .5 = 25.0 / 2.08 / -9.7 (IS 27.7 / -9.7, OOS 21.7 / 1.94 / -9.1). Was 16.95 / 1.70 with wheel + cluster only. Without BTC 23.0 / 2.00 / -9.4 (OOS 19.8 / 1.84). At lev 0.5 the BTC and cluster slots fit in the idle half of the cash: no borrowing.
- Caveats: BTC IS gains include the 2020-21 run (OOS still 1.94); not modelled here: overlays A+D+S, VIX>13 calendars, 4% sleeve, swing covered calls, flagship, rotation P put spread (data not on this machine).
- TODO (other computer, stack_full_grid env): live stack + 4% sleeve + RSI2 (46.9 / 2.49 / -10.0) + BTC .05-.10 only when QQQ > 200d + hedged cluster book .5 + flagship .1 only above 200d + 1x1 put spread 1/4% below 200d; no shells, no margin beyond the stack; also the same with wheel puts at lev 0.5-0.7 to find the most return with worst dd > -10% on IS, scored OOS.

## 2026-12-23 — User decision: BTC sleeves
Adopted (user: "ok thats good lets save that"): (1) main BTC sleeve 15% = BTC 20d trend AND NUPL > its 180d SMA, only while QQQ > 200d (one combined sleeve, not separate trend/NUPL sleeves); (2) BTC OI-reset sleeve 5%, run separately; (3) capitulation sleeve (BTC while NUPL < 0) optional 0-5%, neutral in tests. Level-based cycle-phase switcher rejected. Recorded in engine/techniques.md (adopted, no live code yet). State on 2026-12-22: NUPL -0.03 (below 0 since 2026-12-04), main sleeve out.

- User decision (2026-12-23): main BTC sleeve = trend AND NUPL>SMA180 AND +DI(14) > -DI(14), 25% (replaces the 15% version). techniques.md updated.

## BTC sleeve from the CryptoQuant dashboards (summary, 2026-12-23)
Sources: dashboards 660c262f9c77df1a3a45412d (37 charts) and 669fdb8d0a078b098fffce8c (19 charts). Rebuilt from free data (Coin Metrics, Binance, BGeometrics, yfinance). Scripts and details: `engine/experiments/onchain_btc/`, RESEARCH_LOG 2026-12-23. Signals use the prior close, 10 bp a switch.

### The rule (saved by the user)
Hold BTC only when **all** are true at the prior close:
1. BTC close > its close 20 days ago (trend).
2. NUPL > its 180-day average (NUPL = 1 - 1/MVRV, Coin Metrics).
3. +DI(14) > -DI(14) (Wilder DMI on daily high/low/close).
4. Crowd short: Binance all-account long/short ratio < its 90-day average (data from 2021-12).
5. QQQ > its 200-day average (portfolio gate).

Size: 25% of the account; **1.5x (37.5%) while BTC is within 20% of its 155-day average price** (near the short-term holders' cost).
Separate sleeves: BTC open-interest reset 5% (Bybit OI rule, see RESEARCH_LOG); optional capitulation sleeve 0-5% (BTC while NUPL < 0, neutral in tests).

### Evidence
BTC Sharpe by period:

| BTC rule | 2014-19 | 2020-23 | 2022-23 | 2024+ |
|---|---|---|---|---|
| Buy and hold | 0.88 | 1.01 | 0.19 | 0.33 |
| 20-day trend (old) | 1.19 | 1.39 | 0.35 | 0.47 |
| + NUPL filter | 1.44 | 1.60 | | 0.88 |
| + DI filter | 1.47 | 1.73 | 1.47 | 1.00 |
| + near-cost 1.5x | 1.51 | 1.89 | 1.62 | 1.03 |
| + crowd short | 1.47 | 1.77 | 1.62 | 1.36 |
| **+ both (saved)** | **1.51** | **1.92** | **1.74** | **1.33** |

In the portfolio (real QQQ wheel on half the cash + RSI(2) 15 ETFs + cluster book half size, BTC 25% base, 5 start offsets):

| BTC sleeve | CAGR | Sharpe | Worst DD | 2024+ |
|---|---|---|---|---|
| 20-day trend, 10% | 24.7 | 2.05 | -9.7 | 21.3 / 1.92 |
| trend + NUPL, 15% | 27.4 | 2.15 | -9.7 | 23.3 / 2.01 |
| + DI, 25% | 33.7 | 2.24 | -9.7 | 26.4 / 2.04 |
| **+ near-cost sizing + crowd short, 25% (37.5% max)** | **38.1** | **2.37** | **-9.7** | **30.1 / 2.20** |

Robustness: NUPL average 90-365d, DI 14-28d, near-cost 1.1-1.5x and averages 100-365d, crowd window 60-180d all hold. Crowd filter has 5 years of data only (Binance accounts). BTC can reach 37.5% of the account: a -30% BTC day costs about -11%.

### Tested, no edge
MVRV > 1 / NUPL > 0 / investor cap (same signal), MVRV zones, Bull-Bear cycle indicator (fails 2024+), Bitcoin Composite Index (good alone, adds nothing), exchange supply and netflow (IFP proxy), miner Puell / profit-loss sustainability, hash ribbon, 1m and Garman-Klass volatility, Bitcoin Sharpe zones, USDT market cap, taker buy/sell, futures sentiment index (rebuilt), futures market power, OI % change bands and flush zone, top-trader L/S, ADX strength, drawdown zones, top exits in overheated zones (rare since 2021), cycle-phase switcher by NUPL level (overfits, 2022+ 1.7%/yr), separate trend/NUPL sleeves (worse than one combined rule). Holder metrics (SOPR, STH/LTH, CDD/VDD) only exist free from 2022-12: nothing clear.
Not testable free: age-band PnL, UTXO P/L models, BTC Risk Index, miner outflows, sentiment vote, retail demand.

### State on 2026-12-22
NUPL -0.03 (below 0 since 2026-12-04), crowd long (L/S 2.59 vs 2.21 avg): main sleeve out.

- User (2026-12-23): BTC sleeve size is set by hand depending on market conditions ("i will decide depending on market condition if we buy more or less btc"). The 25% / 37.5% sizes are the tested reference, not a fixed rule; the on/off signals stay as saved.

## 2026-12-23 — Every combination of the dashboard signals (combo.py; user: "did we try mixing them up")
19 full-history signals (trend20, NUPL>sma180, +DI>-DI, BCI>median, NUPL>0, Bull-Bear 30>365, exchange supply falling, netflow<0, Puell>1, hash ribbon, 1m vol<median, Garman-Klass vol<median, 1y Sharpe>0, USDT up, ADX>25&DI, DD>-20%, price>155d avg, MVRV z<5, taker>90d). All 1, 2 and 3-signal AND rules (1,159) plus k-of-8 votes; chosen on 2014-2021 only, judged 2022+.
- Saved rule (trend20 & NUPL>sma180 & DI) ranks 4 of 1,159 on 2014-21 (1.61) and holds 2022+ 1.18 / 2024+ 1.00. Of the top 20 by 2014-21, 0 beat it in 2022+. The 3 ranked above it fail out of sample: BCI & NUPL>0 & netflow 1.67 -> 0.44; trend & DI & GK vol 1.65 -> 0.52; trend & DI & NUPL>0 1.64 -> 0.78. Next best 2022+: trend & DI & price>155d 1.59 -> 1.15 (similar to saved).
- Votes (k of 8 core signals): best 2022+ 0.97 (8 of 8, in market 9%); >= 5 of 8 1.40 -> 0.89. Worse than the saved AND rule. REFUTED.
- Conclusion: the saved rule is the best mix of the full-history charts; the search confirms it rather than replacing it.
- BGeometrics: supply-profit downloaded (2022-12+); lth-supply and sth-supply endpoints return 404 (not on the free API).

- STH SOPR Multiples 30DMA/365DMA (dashboard 669fdb8d) and Supply in Profit (dashboard 660c262f), BGeometrics data (multiple from 2023-10, supply from 2022-12; test_f.py). Saved sleeve (trend & NUPL & DI & crowd short) BTC Sharpe 2024+ 1.36 (2024 2.46, 2025-26 0.38). On top of it: multiple > 1 1.31 (2024 2.07, 2025-26 0.67), multiple rising 1.32, multiple < 1 contrarian 0.42, supply in profit > 90d avg 1.26, < 90d avg 0.54. REFUTED (no gain; 3 years). Now: multiple 0.984 (short-term holders selling at a loss).

- STH/LTH Realized Cap Drawdown (dashboard 660c262f; realized price drawdown from its running peak, BGeometrics 2022-12+; test_g.py). Saved sleeve BTC Sharpe 2023-24 2.40 / 2025-26 0.38. On top of it: STH drawdown > -10% 2.34 / -0.15, STH realized price rising 30d 2.06 / -0.01, LTH rising 30d 1.64 / -0.09, LTH drawdown > -5% 1.21 / 0.38; STH drawdown < -20% (contrarian) no 2023-24 trades, 2025-26 0.63. REFUTED. Now: STH realized price -47.5% from its peak, LTH -5.3%.
- Coverage of both dashboards complete except NVT golden cross, binary CDD, RHODL (Realized Cap < 1 Month), LTH MVRV (BGeometrics download, rate-limited) and charts with no free data (age-band PnL, UTXO P/L models, BTC Risk Index, miner outflows, sentiment vote, retail demand).

## Data sources for the CryptoQuant dashboard work (2026-12-23)
CryptoQuant itself supplied **no backtest data**. Its dashboards (660c262f9c77df1a3a45412d and 669fdb8d0a078b098fffce8c) were only read in the user's logged-in Chrome to list the charts and their definitions; every chart was rebuilt from the free sources below. Scraping the site or its internal API is off limits (terms of service).

| Source | What we took | History | Endpoint | Script / file |
|---|---|---|---|---|
| Coin Metrics community API (free, no key) | BTC PriceUSD, CapMrktCurUSD, CapMVRVCur (-> MVRV, NUPL = 1 - 1/MVRV, realized price/cap), SplyCur, SplyExNtv, FlowInExNtv, FlowOutExNtv (exchange supply, netflow), IssTotUSD (Puell), FeeTotNtv, HashRate (hash ribbon); USDT CapMrktCurUSD | 2010+ (USDT 2014+) | `https://community-api.coinmetrics.io/v4/timeseries/asset-metrics` (frequency 1d) | `fetch_a.py` -> cm_btc.parquet, cm_usdt.parquet |
| Binance spot klines | BTCUSDT daily OHLCV + taker buy volume (taker buy/sell ratio) | 2017-08+ | `https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1d` | `fetch_a.py` -> bn_klines.parquet |
| Binance USD-M funding | BTCUSDT funding rate (8h, summed daily) | 2019-09+ | `https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT` | `fetch_a.py` -> bn_funding.parquet |
| Binance public data archive | BTCUSDT futures metrics: open interest, top-trader and all-account long/short ratios (crowd-short filter), taker long/short vol ratio | 2021-12+ | `https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-{date}.zip` | `fetch_bnm.py` -> bn_metrics.parquet |
| Bybit v5 public API | BTCUSDT linear open interest (daily) and klines: OI-reset sleeve | 2020+ | `https://api.bybit.com/v5/market/open-interest`, `/v5/market/kline` | `engine/experiments/swing_wheel/btc_liq_oi.py`, `btc_oi_reset_tradable.py` |
| yfinance | BTC-USD daily OHLC (DMI/ADX, Garman-Klass, drawdown, trend) | 2014-09+ | `yf.download('BTC-USD')` | test_c.py and later |
| BGeometrics (bitcoin-data.com, free tier, 10 requests/hour) | SOPR, STH/LTH SOPR, STH MVRV, STH/LTH realized price, CDD, VDD multiple, MVRV, NUPL, supply in profit; pending: LTH MVRV, NVTS, RHODL, binary CDD; 404 (not free): lth-supply, sth-supply | 2022-12-23+ only | `https://bitcoin-data.com/v1/{metric}` | `fetch_b.py` -> bg_*.json |
| CryptoQuant API (user's own key, kept in `~/.config/cryptoquant/key`, never in the repo) | Only checked access: plan gives daily market data (price, OI, funding, liquidations, taker, Coinbase premium), last 30 days, low rate limit; on-chain (MVRV, flows) and dashboards need Professional+. **Not used in any backtest** (30 days is too short). | 30 days | `https://api.cryptoquant.com/v1/...` | none |

Dashboard chart -> rebuilt from: NUPL / MVRV / investor cap / realized price -> Coin Metrics CapMVRVCur; on-chain trader realized price -> 155d price average (and BGeometrics STH realized price 2022-12+); exchange flows / IFP -> Coin Metrics exchange flows; Puell / miner sustainability -> IssTotUSD; hash ribbon -> HashRate; USDT -> Coin Metrics usdt; taker ratio -> Binance klines and archive; futures sentiment / market power / OI oscillator / long-short -> Binance archive + funding; OI reset -> Bybit; SOPR, STH/LTH, CDD/VDD, supply in profit -> BGeometrics; ADX, Garman-Klass, Sharpe, drawdown, volatility -> yfinance OHLC. Raw data files are not committed (third-party); rerun the fetch scripts to rebuild.

## 2026-12-23 — Does the 50d average stall scanner BUY bounces? (engine/experiments/ma50_wall.py, run from backend/)
Scanner BUY signals 1999+ (662), next open, 21 sessions, no stop. 29% reach the signal-day 50d avg within 21 sessions (41% when it sits 6-14% above entry). After touching it: day-21 close +1.6% above that price (60% above), highest high a median +5.1% beyond it. Hold 21d +5.2% (win 63%) vs sell at the 50d avg +4.7% (64%); 6-14% subset +2.1% (58%) vs +1.4% (61%). REFUTED: the 50d avg is not a resistance level to sell at; keep the +10/+20 / 21-session exits.

## 2026-12-23 — bitbo.io Stock-to-Flow (test_s2f.py)
bitbo.io (charts.bitbo.io) is behind a Cloudflare Turnstile bot check (HTTP 428), with no robots.txt, terms page or data API: not scraped. Rebuilt from Coin Metrics SplyCur: S2F = supply / new coins over 365d; PlanB model price exp(-1.84) * S2F^3.36. BTC Sharpe 2014-19 / 2020-23 / 2024+, saved sleeve 1.47 / 1.77 / 1.36. On top of it: price < model 1.59 / 1.86 / 1.36; deflection < 0.5 1.29 / 1.59 / 1.52; deflection rising 30d 1.19 / 1.48 / 1.28; < 365d median 1.50 / 1.81 / 1.12. REFUTED. Model broke: price below it since 2021-11; after the 2024 halving it says $1.5-1.7M (now $48k, deflection 0.03), so the filter is always on.
Data source: Coin Metrics community API (SplyCur, PriceUSD), same as fetch_a.py.

- TODO (user, 2026-12-23): come back to bitbo.io (https://charts.bitbo.io/). Plan: user pastes the chart list from the bitbo menu (site is behind a Cloudflare bot check, no scraping); rebuild each chart from free data (Coin Metrics, Binance, Bybit, yfinance, BGeometrics; see "Data sources for the CryptoQuant dashboard work") and test on top of the saved BTC sleeve (trend & NUPL>sma180 & DI & crowd short, x1.5 near the 155d avg), as test_c..test_g did. Done so far: Stock-to-Flow (refuted, test_s2f.py).

- Last dashboard charts, BGeometrics 2022-12+ (test_h.py): LTH MVRV, NVT golden cross (NVTS 10d-30d avg / 365d std), RHODL (Realized Cap < 1 Month), binary CDD (built from CDD > its 365d avg; the binary-cdd endpoint is 404). Saved sleeve BTC Sharpe 2023-24 2.40 / 2025-26 0.38. On top of it: LTH MVRV > 90d avg 2.21 / 0.27; LTH MVRV < 1.5 0.93 / 0.99; NVT cross < 0 0.47 / 0.65; NVT cross < 1.6 2.17 / 0.38; RHODL < 365d median no 2023-24 trades / 0.63; RHODL falling 0.0 / 0.18; binary CDD quiet 30d 1.91 / 0.49; binary CDD 0 today 2.02 / -0.27. REFUTED: none improves both periods. Now: LTH MVRV 0.94 (long-term holders under water), NVT cross -0.17, binary CDD 93% of last 30 days (old coins moving).
- Both CryptoQuant dashboards now fully covered: every chart with free data tested; no-free-data charts listed above.

## 2026-12-23 — DCA / martingale add-downs on scanner BUY signals (engine/experiments/dca_swing.py, run from backend/)
672 signals 1999+ (current-member universe: survivor bias favours averaging down). Buy 1 unit at next open, add units when the close hits each step, exit at average cost + target or time limit. Return on the full budget (every unit priced at entry); win / mean / per session / worst / 5th pct / budget used / sessions / 1999-2012 vs 2013+:
- one shot +10% / 21d: 71% / +3.3% / 1.14% / -40% / -18% / 100% / 13 / +2.2 vs +5.2
- one shot +10% / 42d: 78% / +4.3% / 1.24% / -48% / -22% / 100% / 20 / +3.0 vs +6.4
- DCA 3 equal 0/-10/-20, +10% of avg, 42d: 84% / +2.1% / 0.49% / -34% / -9% / 46% / 19
- DCA 3 equal 0/-7/-14, +7%, 42d: 88% / +1.6% / 0.50% / -34% / -10% / 50% / 14
- martingale 1/2/4 0/-10/-20, +10%, 42d: 87% / +1.3% / 0.26% / -29% / -4% / 28% / 18
- martingale 1/2/4 0/-7/-14, +5%, 42d: 96% / +0.9% / 0.25% / -29% / +1% / 29% / 9
- martingale 1/2/4/8 0/-8/-16/-24, +5%, 63d: 98% / +0.6% / 0.12% / -36% / 0% / 15% / 9
REFUTED: averaging down lifts the win rate to 96-98% but cuts the return on the budget by 50-85% and per session by 60-90%; the budget must sit in reserve, and the worst trade still loses 29-36% of the whole budget. One shot with no stop stays best.

## 2026-12-23 — DCA / martingale on every technique (engine/experiments/dca_martingale/; goal: "try dca and martingale on all our techniques")
Verdict: REFUTED everywhere. Averaging down never beats the plain version at the same average size; it raises win rate and lowers return per budget dollar or Sharpe. No change to any technique.
1. Scanner swing BUYs (dca_swing.py, 672 signals 1999+): one shot +10%/42d +4.3% of budget, win 78%; DCA 3 equal +1.6-2.1%; martingale 1/2/4(/8) +0.6-1.3%, win 87-98%, worst -29 to -36% of the whole budget (see entry above).
2. Real QQQ wheel, put size up as QQQ falls, capped at 1.0x cash (dd5.py, 5 offsets; CAGR / Sharpe / worst DD): flat 0.5 15.1 / 1.61 / -8.8, flat 0.6 17.5 / 1.56 / -10.6, flat 0.7 20.0 / 1.53 / -12.4; martingale 0.5 -> 0.75 at -10% -> 1.0 at -20% (avg 0.59) 16.8 / 1.52 / -8.8; 0.5 -> 1.0 at -10% (avg 0.62) 17.1 / 1.51 / -8.1; 0.5 -> 0.75 at -5% -> 1.0 at -10% (avg 0.65) 19.3 / 1.52 / -10.2; ramp 0.5 + 2.5 x DD (avg 0.65) 18.9 / 1.54 / -9.9. Same CAGR as flat at the same average size, lower Sharpe. Matches the earlier VIX/drawdown sizing result.
3. QQQ holding, rest in T-bills (dca_etf.py, 1999+): 100% 10.5 / 0.50 / -83; 50% 7.1 / 0.58 / -53; martingale 50/75/100% at -10/-20% 8.4 / 0.46 / -80; 25/50/100% 7.0 / 0.41 / -79; ramp 8.3 / 0.45 / -81. Adding in drawdowns loads up for 2000-02 and 2008 and loses Sharpe. Lump sum vs 12-month DCA (310 start months, 24-month wealth): lump ahead 75% of the time, +6.7% of budget on average.
4. RSI(2) 15 ETFs (dca_etf.py, dca_rsi2_check.py, 1999+, excess-over-T-bill Sharpe all / 1999-2012 / 2013+): plain 0.49 / 0.48 / 0.51; 1/30 + 1/30 at -2/-3/-5% 0.50 / 0.47 / 0.53 (halves mixed); +1 unit if RSI2 < 5 again 0.49; martingale 1/45 + 2/45 at -3% 0.45. Raw Sharpe looked better (1.13 vs 0.96) only from T-bill carry on the idle half. Unequal-budget versions (2/15, 3/15 max) peak at 193-267% of the account: margin, ruled out.
5. BTC (dca_btc.py; CAGR on BTC budget / Sharpe / max DD, 2014-19 | 2020-23 | 2024+): buy-hold 66/1.05/-84 | 56/1.01/-77 | 4/0.33/-66; drawdown ladder 25/50/100% at -30/-60% 33/0.80 | 43/1.07 | 3/0.26; saved sleeve full budget 83/1.56/-39 | 79/1.77/-22 | 32/1.36/-12; sleeve + martingale 1/2/4 at 0/-5/-10% inside each episode 10/1.42 | 9/1.69 | 4/1.36; sleeve + DCA 3 equal 25/1.50 | 23/1.73 | 10/1.36. Weekly DCA while NUPL < 0, sell at NUPL > 0.6: 40/1.49/-26 | 12/1.02/-10 | 7/1.12/-8 (the capitulation sleeve again: better than buy-hold, below the saved sleeve).
6. Not re-run: flagship per-pick add-on (2026-12-15: gain disappears at daily resolution, deeper DD) and LEAPS scale-in (hurt). Cluster book: only a return series is stored, no trade-level add-down test possible here; TODO for the other computer if wanted.

- DCA / martingale, continued (2026-12-23):
7. Cluster book trades (dca_cluster.py, 1,126 trades 2008-2026, cluster >= 10, next open, +10% of avg cost or day 63; mean on full budget / win / per session / worst / budget used): one shot (book rule) +7.3% / 93% / 4.25% / -84% / 100%; DCA 2 equal 0/-15% +4.7% / 95% / 2.31% / -75% / 60%; DCA 3 equal 0/-10/-20% +3.7% / 96% / 1.69% / -73% / 47%; martingale 1/2/4 0/-10/-20% +2.4% / 98% / 0.92% / -68% / 30%; 1/2/4 0/-7/-14% +5% exit +1.3% / 99% / 0.70%. Both halves (pre-2017 / 2017+) the same order. REFUTED.
8. Flagship per-pick add-on and LEAPS scale-in: cannot run on this machine (no engine/.cache/studies/flagship_history.json; no LEAPS chains or leaps_buy_trades csv). Earlier results stand: flagship add on a -10% close +0.5 weight was a monthly CANDIDATE (80.2 / 1.99 vs 70.7 / 1.87) but at daily resolution the Sharpe gain disappears (1.62 vs 1.63) and max DD deepens (-37.3 vs -30.6), so refuted; LEAPS split buy (half at -30%, half at -45%) 13.1% / 1.01 vs one buy at -30% ~20-25% / 1.0-1.15: refuted.
   TODO (other computer, ThetaData + flagship caches): rerun `python -m engine.experiments.flagship_pick_add` and `flagship_dip_add` with a martingale schedule (+1x at -10%, +2x at -20%) at daily resolution, and `python -m engine.experiments.leaps_buy 10 "0.3,0.3+0.45,0.2+0.3+0.45"` for a 3-step DCA; report CAGR / Sharpe / max DD vs the one-shot rule.
Summary across all techniques: averaging down raised the win rate everywhere and lowered return per budget dollar or Sharpe everywhere. No technique changes.

9. LEAPS dip rule, share proxy (dca_leaps_proxy.py; no option chains on this machine): first close -30% below the 252d high in 15 names that were top-10/15 by cap 2020-26 (not point-in-time), shares held 252 sessions; mean / median / win / worst on the full budget. 2005+ (89 signals): one shot +40.1% / +28.9% / 78% / -69%; half at -30% + half at -45% off high +24.5% / +16.0% / 87% / -57%; DCA 3 equal at -30/-37.5/-45% +20.9% / +15.9% / 88% / -55%; martingale 1/2/4 +14.7% / +10.0% / 89% / -50%. 2020+ (42): one shot +53.2% / 79%; split +35.3%; DCA 3 +30.8%; martingale +23.8% / 88%. REFUTED, same as the real-chain split buy (13.1% vs ~20-25% CAGR). Calls would magnify the gap (later buys pay more time value per dollar of move).
10. Flagship per-pick add-on: NOT TESTABLE HERE. The picks live only in the backend container (/app/.data/studies/flagship_history.json); no copy on this machine, no git history of it. Last real test (2026-12-15, daily resolution): add +0.5 weight on a -10% close, Sharpe 1.62 vs 1.63, max DD -37.3 vs -30.6: refuted. TODO on the server: `python -m engine.experiments.flagship_pick_add` with a martingale schedule (+1x at -10%, +2x at -20%).

## Sharpe-3: tests waiting on ThetaData Pro (2026-12-24) — blocked

After round 30 and the IV full-history check, every lead the current data can test has failed out of sample. The best honest result is still p4 + .5 EY, OOS 2.62. The user chose to upgrade to ThetaData Pro (+$80/mo).
Re-checked 2026-12-24: `option_flat_file_eod` still returns PERMISSION_DENIED "requires a professional subscription, but you only have a STANDARD subscription".

Planned once Pro is active:
1. Cross-sectional option strategies on full daily chains for every optionable name, instead of the top 50-200 at month-ends: variance premium, skew, term structure, calendars. Partial results so far, at limited breadth: rounds 22 (IV signals, OOS ≈ 0), 24-26 (straddles, calendars, dispersion) and 30 (flow).
2. Trade-signed option flow (Lee-Ready on every trade) instead of the daily close-vs-mid proxy. Round 30's proxy streams were OOS −0.69..0.30.

Unblocks with: a Pro subscription on the same key. Then rerun the probe in this report and write the fetch with 8 concurrent requests.

### Update 2026-12-24: Pro active, but flat files have no history
After the upgrade, `option_flat_file_eod` works for recent days: 2026-12-22 has 1.95M rows (EOD OHLC plus closing quote per contract, 6,359 roots), fetched in ~21 s. Dates before 2026-12-17 return PERMISSION_DENIED "Your first access date is: 20261217 for flat files": flat-file access starts at the subscription date. So test 1 (full chains for every name) cannot use flat files for 2020-2026. Pro still allows 8 concurrent requests on the per-name endpoints (Standard: 4) and history back to 2012, so a broader per-name sample runs about 2× faster, nothing more. Test 2 (trade-signed flow) would still need per-name trade_quote (~60 s per name-day) for history. Flat files can feed it forward only (paper collection from 2026-12-17).

## Sharpe-3 round 31: variance premium and term structure, top 200 stocks (2026-12-24) — interim, variance premium refuted

Code: `backend/sharpe3_ivfetch.py` (IV_STEP=5, IV_OUT=_iv_wk: every 5th trading day, top 200 by 60d median dollar volume, ThetaData greeks EOD, max_dte 100) and `backend/sharpe3_iv.py` (IV_DIR, IV_AGE; long/short quintiles, 10 bp per side, weights start 2 trading days after the quote day; p4 blend with k picked on IS over 0..2).
Signals: variance premium = long low (ATM 30d IV minus 21d realized vol); term structure = long steep (ATM IV at ~90 DTE minus ATM IV at ~30 DTE); also skew and call-minus-put IV spread.

### Monthly, full history (72 month-ends 2020-26, `_iv_month`, IV_AGE 35)
| signal | IS 2020-22 | OOS 2023+ | OOS without 10 best days | p4 + .5 z OOS |
|---|---|---|---|---|
| variance premium | 0.16 | −0.09 | −0.72 | 2.39 |
| skew (long flat) | −0.52 | −1.02 | −1.54 | 2.19 |
| call-minus-put spread | 0.12 | −0.01 | −0.57 | 2.35 |
p4 alone: IS 2.95, OOS 2.53 (2.10 without its 10 best OOS days). k picked on IS = 0 for all three. By year the variance premium is 2020 3.27, 2025 2.28, every other year between −1.55 and 0.17: two lucky years, no edge.
The monthly files have no ~90 DTE column, so the term structure is weekly-only.

### Weekly, partial (58 of ~315 days, 2025-11-20 .. 2026-12, IV_AGE 10), all OOS
variance premium −0.27, term structure −0.50, skew 1.08 (2025 −0.95, 2026 1.23), call-minus-put spread −0.20. No IS years yet, so no blend.

### Verdict so far
The variance premium is refuted on the monthly history and negative on the weekly sample. Term structure is negative on its first 13 months. Skew is positive on the weekly sample but −1.02 OOS monthly: not a lead until the weekly IS years are in.

### Data and access notes
- The shared Theta Terminal (v3, API-key login) answers every request with HTTP 478 "Invalid session ID ... more than one terminal is running": another login with the same key (an orphaned exec container or a Terminal on the user's machine) holds the session. `engine/theta_rest.py` routes all scripts through the Terminal; `THETA_DIRECT=1` falls back to a direct ThetaClient login.
- Direct-login fetch: ~2-6.5 min per weekly day. It died at 2025-11-20 (container gone, no watchdog line); relaunch was blocked by the session's permission check.
- Pro flat files start at the subscription date (20261217); `option_snapshot_trade` covers the last 7 days only. No full-chain history either way.

To finish: relaunch `THETA_DIRECT=1 IV_OUT=_iv_wk IV_STEP=5 IV_THREADS=8 python -W ignore -u sharpe3_ivfetch.py` (resumes), then `IV_DIR=_iv_wk IV_AGE=10 python sharpe3_iv.py`.

## Sharpe-3 round 32: volatility-managed p4 (Moreira-Muir) (2026-12-24) — refuted

Code: `backend/sharpe3_volmanage.py`. Weight = 1 / trailing realized vol (or variance) of the p4 return stream, lagged one day, normalized to its IS median, capped at 3x. Lookbacks 10/21/63 days. IS 2020-03-03..2022, OOS 2023+.

| variant | IS | OOS | OOS without 10 best days |
|---|---|---|---|
| p4 (unscaled) | 2.95 | 2.53 | 2.10 |
| 1/vol 10d | 2.53 | 2.58 | 2.13 |
| 1/var 10d | 2.01 | 2.14 | 1.62 |
| 1/vol 21d | 2.33 | 2.32 | 1.85 |
| 1/var 21d | 2.03 | 1.97 | 1.47 |
| 1/vol 63d | 2.47 | 2.36 | 1.93 |
| 1/var 63d | 2.07 | 2.08 | 1.62 |

Every variant lowers the IS Sharpe, so none would be picked on IS. The one OOS gain (1/vol 10d, +0.05, +0.03 without the 10 best days) is noise next to its −0.42 IS loss. p4's returns are not higher per unit risk in calm stretches: its volatility clusters without the return falling, so scaling down after volatile days cuts good days too (2024 is 0.64-1.08 in every variant).
Verdict: refuted; p4 stays unscaled. Closes backlog item "15. Volatility-managed stack (Moreira-Muir)".

## Sharpe-3 round 33: turbulence gate on p4 (Kritzman-Li) (2026-12-24) — LEAD, new best OOS 2.88

Code: `backend/sharpe3_turbulence.py`. Turbulence = Mahalanobis distance of today's returns of 9 sector ETFs + TLT + GLD from their trailing 252d mean and covariance. "Hot" = turbulence above its trailing 252d quantile q, known at the close, applied to the next day's p4 return. On hot days p4 is held at weight g, otherwise 1. IS 2020-03-03..2022, OOS 2023+.

| q | hot days | gate 0: IS / OOS / OOS without 10 best | gate .5: IS / OOS / OOS without 10 best |
|---|---|---|---|
| none (p4) | | 2.95 / 2.53 / 2.10 | |
| .8 | 22% | 2.60 / 2.50 / 2.05 | 2.99 / 2.73 / 2.30 |
| .9 | 13% | 2.95 / 2.71 / 2.28 | **3.09** / 2.78 / 2.36 |
| .95 | 6% | 2.89 / 2.93 / 2.59 | 3.00 / 2.80 / 2.43 |

Picked on IS: q .9, gate .5 (IS 3.09). Every gate-.5 variant improves OOS (2.73-2.80), so the choice is not fragile.
- Why it works: p4's Sharpe on hot days is lower in both halves: IS 2.35 vs 3.20 on other days, OOS 2.09 vs 2.89. Turbulent days are more volatile and pay less per unit of risk.
- By year, gated vs p4: 2020 4.49 / 4.06, 2021 2.30 / 2.02, 2022 2.46 / 2.66, 2023 3.37 / 3.63, 2024 1.27 / 0.97, 2025 3.06 / 2.47, 2026 3.73 / 3.64. Better in 5 of 7 years.
- Not the same as volatility scaling: round 32 (scaling by p4's own trailing vol) lowered IS in every variant. The cross-asset unusualness signal is what carries the information.

With the earnings-yield blend (EY scaled to 10% IS vol, half weight):
| | IS | OOS | OOS without 10 best |
|---|---|---|---|
| p4 + .5 EY (previous best) | 3.07 | 2.62 | 2.20 |
| gated p4 + .5 EY | 3.22 | **2.88** | 2.47 |
| gate applied to the whole blend | 3.19 | 2.89 | 2.48 |

Verdict: lead, best honest OOS so far (2.88), still short of 3. Not tested yet: costs of the gate (it halves p4 on ~13% of days, roughly 30 switches a year; p4's turnover cost per switch not modeled), other turbulence universes, and the gate in the live stack. Next: model the switching cost, then paper-trade.

### Tradable version: QQQ hedge on hot days
Halving p4 daily is an upper bound: its option positions resize only at roll. Tradable stand-in: on hot days short QQQ for f x p4's trailing 63d beta to QQQ (median 0.44, corr 0.56), 2 bp per side on the QQQ traded.
| f | p4: IS / OOS / OOS without 10 best | + .5 EY: IS / OOS / OOS without 10 best |
|---|---|---|
| .5 | 3.01 / 2.66 / 2.24 | 3.11 / 2.75 / 2.34 |
| 1 | 3.03 / 2.69 / 2.27 | 3.12 / 2.78 / 2.37 |
Tradable best: p4 hedged with 1x beta of QQQ on hot days + .5 EY, OOS 2.78 (was 2.62); the gain survives at about 60% of the halving version.

## Sharpe-3 round 34: absorption ratio gate on p4 (Kritzman 2011) (2026-12-24) — refuted as a gate; reversed sizing a weak add-on

Code: `backend/sharpe3_turbulence.py` (after round 33). Absorption ratio = share of variance in the top 2 eigenvectors of the trailing 252d covariance of the same 11 ETFs (9 sectors, TLT, GLD). Shift = (15d mean AR − 252d mean AR) / 252d std of AR; "high AR" = shift > s, applied the next day.

As a gate (halve p4 on high-AR days) it fails: p4 earns more on those days in both halves.
| s | high-AR days | p4 Sharpe on high-AR days IS / OOS | gated + .5 EY IS / OOS / OOS without 10 best |
|---|---|---|---|
| .5 | 35% | 3.95 / 3.22 | 2.79 / 2.43 / 1.98 |
| 1 | 23% | 4.42 / 3.76 | 2.80 / 2.47 / 2.02 |
OR-ed with the turbulence gate it also loses to turbulence alone (best + .5 EY OOS 2.78 vs 2.88).

Reversed: size p4 up to u on high-AR days, keep round 33's half weight on turbulent days (turbulence wins when both fire):
| s | u | p4 IS / OOS | + .5 EY IS / OOS / OOS without 10 best |
|---|---|---|---|
| .5 | 1.25 | 3.13 / 2.80 | 3.25 / 2.91 / 2.49 |
| .5 | 1.5 | 3.13 / 2.79 | 3.25 / 2.90 / 2.47 |
| 1 | 1.25 | 3.16 / 2.82 | 3.28 / 2.92 / 2.51 |
| 1 | 1.5 | 3.18 / 2.83 | **3.30 / 2.94** / 2.52 |
Picked on IS: s 1, u 1.5: OOS 2.94 (round 33: 2.88). Weak: the direction was chosen after seeing that the gate failed, the gain is +0.06, and sizing up by 1.5x on option positions is not tradable daily (same upper-bound caveat as round 33). Do not adopt without the QQQ-overlay version and paper trading.
Verdict: absorption ratio refuted as a risk gate (backlog 17); reversed sizing logged as weak, not adopted. Best honest OOS stays 2.88 (gated p4 + .5 EY), tradable 2.78.

## Sharpe-3 round 35: turbulence gate, ETF universe variants (2026-12-24) — gate robust, honest estimate ~2.8 OOS

Code: `backend/sharpe3_turbulence.py` (after round 34). Round 33's gate (halve p4 the day after turbulence > trailing 252d 90th percentile) with the turbulence computed on three ETF sets; q .9 and gate .5 kept fixed.

| universe | ETFs | hot days | p4 hot-day Sharpe IS / OOS | gated IS / OOS | gated + .5 EY IS / OOS / OOS without 10 best |
|---|---|---|---|---|---|
| 9 sector ETFs | 9 | 13% | 2.76 / 2.32 | 3.03 / 2.72 | 3.16 / 2.83 / 2.40 |
| cross-asset (SPY QQQ IWM EFA EEM TLT IEF HYG GLD USO UUP; one missing in core_candle) | 10 | 12% | 1.57 / 2.18 | 3.22 / 2.70 | 3.35 / 2.79 / 2.35 |
| round 33 (sectors + TLT + GLD) | 11 | 13% | 2.35 / 2.09 | 3.09 / 2.78 | 3.22 / 2.88 / 2.47 |
Ungated p4 + .5 EY: 3.07 / 2.62 / 2.20.

Every universe lowers p4's Sharpe on flagged days in both halves and lifts the blend OOS (2.79-2.88 vs 2.62). Picking the universe on IS would choose cross-asset (IS 3.35), OOS 2.79, so round 33's 2.88 is the lucky end of the range. Honest estimate for the gated blend: ~2.8 OOS (tradable QQQ-hedge version ~2.7-2.8). Still short of 3.

## Sharpe-3 round 36: calendar gates on p4: quarterly witching weeks, mega-cap earnings clusters (2026-12-24) — refuted / blocked

Code: `backend/sharpe3_calendar_gate.py`. Witching week = Mon-Fri week holding the 3rd Friday of Mar/Jun/Sep/Dec (8% of days). IS 2020-03-03..2022, OOS 2023+.

Witching weeks: p4 Sharpe inside IS 0.46 / OOS 0.73, outside 3.25 / 2.64, but by year inside: 2020 3.19, 2021 −2.94, 2022 −0.97, 2023 2.37, 2024 2.22, 2025 3.08, 2026 −5.83. Three of four OOS years are fine; the low OOS figure is 2026 alone.
| variant | IS | OOS | OOS without 10 best |
|---|---|---|---|
| p4 | 2.95 | 2.53 | 2.10 |
| flat in witching weeks | 3.11 | 2.53 | 2.10 |
| half in witching weeks | 3.08 | 2.54 | 2.11 |
| flat witching + round 33 turbulence half-gate | 3.17 | 2.80 | 2.37 |
| same + .5 EY | 3.29 | 2.91 | 2.49 |
| round 33 turbulence gate + .5 EY (reference) | 3.22 | 2.88 | 2.47 |
Verdict: refuted. No OOS gain on its own; +0.03 on top of the turbulence gate is noise, and the IS effect comes from 2021-22 only.

Mega-cap earnings clusters (backlog 22): blocked. core_earningsevent has no rows for AAPL MSFT NVDA AMZN GOOGL META TSLA. Unblocks with: a megacap earnings-date history (EODHD earnings calendar covers it).

### Update: mega-cap earnings clusters, unblocked with the EODHD earnings calendar
Data: `backend/_megacap_earn.csv` (EODHD calendar, 224 report dates 2019-01..2026-11, 32 per name). Cluster day = >= 2 of the 7 mega-caps reported in the trailing 5 trading days (13% of days).
p4 earns more inside clusters, not less: IS 5.54 / OOS 3.27 inside vs 2.64 / 2.42 outside; inside by year 2020 7.27, 2021 3.86, 2022 5.71, 2023 1.46, 2024 0.83, 2025 2.89, 2026 6.92 (positive every year, above outside in 5 of 7).
| variant | IS | OOS | OOS without 10 best |
|---|---|---|---|
| flat in clusters | 2.48 | 2.24 | 1.77 |
| half in clusters | 2.76 | 2.43 | 1.99 |
| 1.25x in clusters + turbulence half-gate + .5 EY | 3.26 | 2.84 | 2.41 |
| 1.5x (IS pick) + turbulence + .5 EY | 3.27 | 2.78 | 2.34 |
| 2x + turbulence + .5 EY | 3.26 | 2.64 | 2.15 |
| turbulence + .5 EY (round 33 reference) | 3.22 | 2.88 | 2.47 |
Verdict: refuted both ways. Gating cuts p4's best days; sizing up adds volatility faster than return, and every OOS figure is below the turbulence gate alone. Backlog 22 closed.

## Sharpe-3 round 37: hidden Markov regime, volatility change-point, inverse-vol risk budget (2026-12-24) — refuted
Script: `backend/sharpe3_regime.py`. Base: four-signal portfolio (p4) with the round-33 turbulence gate, blended with .5 earnings yield (EY).
IS = 2020-03-03..2022, OOS = 2023+. Gates halve p4 on flagged days (known after the close, applied next day).

- **Hidden Markov regime (backlog 7):** 2-state Gaussian on QQQ daily returns, EM fit on 2005-2019 only, forward-filtered.
  States: calm (vol 9%, stay .959) and stressed (vol 25%, stay .929). Gate when P(stressed) > threshold.
- **Volatility change-point (backlog 8):** one-sided CUSUM on standardized log squared QQQ returns (trailing 252d), flag while S > h.
- **Risk budget (backlog 14):** EY weight scaled by trailing vol ratio of gated p4 to EY (equal-risk), vs fixed .5.
- **Half-Kelly per leg (backlog 13):** not testable. `_p4.csv` holds only the total, and Kelly on the total is pure leverage: Sharpe unchanged.

| variant (+ .5 EY) | IS | OOS | OOS no-10-best |
|---|---|---|---|
| p4 + .5 EY | 3.07 | 2.62 | 2.20 |
| turbulence + .5 EY (round 33 reference) | 3.22 | 2.88 | 2.47 |
| HMM p>.5 | 3.01 | 2.52 | 2.05 |
| HMM p>.8 | 3.17 | 2.56 | 2.12 |
| turbulence + HMM p>.8 (best IS) | 3.26 | 2.78 | 2.34 |
| CUSUM k.5 h4 | 3.09 | 2.61 | 2.20 |
| turbulence + CUSUM k.5 h4 | 3.17 | 2.95 | 2.54 |
| turbulence + CUSUM k.5 h8 | 3.25 | 2.85 | 2.44 |
| turbulence + CUSUM k1 h4 | 3.15 | 2.88 | 2.47 |
| inverse-vol EY weight, 63d, c .5 | 3.04 | 2.85 | 2.44 |
| inverse-vol EY weight, 126d, c .5 | 2.69 | 2.88 | 2.47 |

Tails: CUSUM k.5 h4 flags 31% of IS days but only 7% of OOS days. Its 2.95 OOS comes from a handful of 2023+ days, and in sample it ranks below the reference (3.17 vs 3.22).
Picked on IS, the best variant (turbulence + HMM p>.8, 3.26) scores OOS 2.78, below the turbulence gate alone. The HMM marks 59-74% of days as calm, so it is too coarse to add to turbulence.

Verdict: refuted. No regime, change-point or risk-budget layer beats the turbulence gate when the variant is picked in sample. The honest best stays about 2.8 OOS.

## Sharpe-3 round 38: Nasdaq-100 reconstitution window, mega-cap buyback-blackout share (2026-12-24) — refuted
Script: `backend/sharpe3_round38.py`. Base: four-signal portfolio (p4), round-33 turbulence gate, + .5 earnings yield (EY). IS = 2020-03-03..2022, OOS = 2023+.

- **Reconstitution window (backlog 20):** Monday after the 2nd Friday of December through the 3rd Friday (announcement to effective date), plus the July 2023 special rebalance (2023-07-10..21). 15 IS days, 30 OOS days.
- **Buyback-blackout share (backlog 23):** each of AAPL MSFT NVDA AMZN GOOGL META TSLA counted as blacked out from the 15th of the quarter's last month to 2 trading days after its report date (EODHD dates, `_megacap_earn.csv`). Share = blacked-out names / 7. Proxy only: equal weights, assumed blackout rule, 7 names, not the full QQQ cap.
- **Leveraged-ETF flow at the close (backlog 21):** already refuted at the underlying, see [lev_etf_close.md](lev_etf_close.md).

p4 inside vs outside each window:

| window | inside IS | inside OOS | outside IS | outside OOS |
|---|---|---|---|---|
| reconstitution | 4.71 | -0.26 | 2.92 | 2.60 |
| blackout share >= 5/7 (372 IS / 510 OOS days) | 3.09 | 2.11 | 2.82 | 3.21 |
| blackout share <= 2/7 (322 / 434 days) | 2.84 | 3.07 | 3.05 | 2.23 |
| blackout share 3-4/7 (21 / 51 days, too few) | 3.93 | 6.26 | - | - |

Sizing on top of turbulence + .5 EY:

| variant | IS | OOS | OOS no-10-best |
|---|---|---|---|
| turbulence + .5 EY (reference) | 3.22 | 2.88 | 2.47 |
| reconstitution x.5 | 3.18 | 2.91 | 2.50 |
| reconstitution x1.5 | 3.24 | 2.83 | 2.42 |
| blackout >= 5/7 x.5 | 3.09 | 2.96 | 2.52 |
| blackout >= 5/7 x1.5 | 3.12 | 2.68 | 2.25 |
| size 1.25 - .5*share | 3.18 | 2.95 | 2.53 |
| size .75 + .5*share | 3.10 | 2.70 | 2.26 |

Both effects flip sign between the halves: p4 does better in reconstitution and heavy-blackout windows in sample, worse out of sample. Picked on IS, you would size up (reconstitution x1.5, 3.24), which scores OOS 2.83, below the reference. The blackout variants that score 2.95-2.96 OOS are the ones the in-sample data argues against, so they are not a fair pick.
The reconstitution window has only 15 IS days, too few to trust either way.

Verdict: refuted. The honest best stays about 2.8 OOS (turbulence gate + .5 EY).

## Sharpe-3 round 39: implied vs forecast volatility (VXN minus GARCH, VXN minus realized) (2026-12-24) — not adopted
Script: `backend/sharpe3_round39.py`. Data: FRED VXNCLS (Nasdaq-100 30d implied vol, close, exported to `backend/_vxn.csv`), QQQ daily closes.
Base: four-signal portfolio (p4), round-33 turbulence gate, + .5 earnings yield (EY). IS = 2020-03-03..2022, OOS = 2023+. All signals applied the next day.

- **GARCH(1,1) (backlog 6):** grid-fit on QQQ 2005-2019 only, variance-targeted: alpha .16, beta .78. Forecast = average vol over the next 21 days. corr(VXN, forecast) .81.
- **Variance premium proxy (backlog 5):** VXN - realized 21d vol. A real variance-swap replication still needs the option strip (ThetaData).
- Deciles = trailing 252d 10th/90th percentile of each premium.

p4 inside vs outside each decile:

| premium, decile | days IS / OOS | inside IS | inside OOS | outside IS | outside OOS |
|---|---|---|---|---|---|
| VXN - GARCH, bottom | 100 / 141 | 1.43 | 1.61 | 3.15 | 2.70 |
| VXN - GARCH, top | 148 / 99 | 3.55 | 5.82 | 2.79 | 2.18 |
| VXN - realized, bottom | 103 / 140 | 2.15 | 2.87 | 3.15 | 2.47 |
| VXN - realized, top | 74 / 123 | 5.35 | 2.17 | 2.64 | 2.58 |

VXN - GARCH is the first conditioning signal in this series that points the same way in both halves: p4 is weak when implied sits below the GARCH forecast and strong when it sits far above.
The OOS top decile holds up without its 5 best days (4.76) and in every year (2024 3.51, 2025 9.83, 2026 4.98). It overlaps turbulence-hot days on 24 IS / 15 OOS days.

Sizing on top of turbulence + .5 EY:

| variant | IS | OOS | OOS no-10-best |
|---|---|---|---|
| turbulence + .5 EY (reference) | 3.22 | 2.88 | 2.47 |
| VXN - GARCH bottom x.5 | 3.19 | 2.84 | 2.41 |
| VXN - GARCH top x.5 | 3.26 | 2.70 | 2.28 |
| VXN - realized bottom x.5 | 3.21 | 2.81 | 2.38 |
| VXN - realized top x.5 | 3.09 | 2.94 | 2.53 |
| VXN - GARCH top x1.25 | 3.12 | 2.94 | 2.52 |
| VXN - GARCH top x1.5 | 3.02 | 2.97 | 2.54 |
| VXN - GARCH top x2 | 2.81 | 2.99 | 2.56 |
| VXN - GARCH top x1.25, bottom x.5 | 3.09 | 2.90 | 2.46 |
| VXN - GARCH top x2, bottom x.5 | 2.77 | 2.94 | 2.50 |

2024 stays weak in every variant (1.02-1.31).
Why the consistent sign does not become Sharpe: the bottom decile still earns positive returns (1.4-1.6), so halving it loses return as well as risk. The top decile falls on high-vol days, so sizing up adds volatility about as fast as return.
In sample every sizing variant scores below the reference (3.12 down to 2.77), so an in-sample choice keeps plain turbulence + .5 EY. The OOS-best 2.99 is picked out of sample and still below 3.

Verdict: not adopted. VXN - GARCH is a real conditioning signal (same sign in both halves, survives dropping best days), but it does not raise Sharpe as a size overlay. The honest best stays about 2.8 OOS.
Possible next use: as an entry filter for the short-premium legs (backlog 9, vol-of-vol gate for the weekly double calendar), which needs option quotes.

## Sharpe-3 round 40: per-leg sizing of the live stack inside p4 (2026-12-24) — refuted
Script: `backend/sharpe3_round40.py`. Legs: `engine/experiments/ttt_stack_legs.py` (cached QQQ chains, run through `_run_cached.py`) writes
`engine/.cache/studies/ttt_stack_legs.parquet`: wheel, A (held-shares put spread), D (3x weekly double calendar), H (monthly put spread), adj, mgn (costs, kept at 1).
p4 = stack (weight 1) + sleeves, so the test swaps the stack for a reweighted sum of legs: p4' = p4 - stack + legs. Weights are fit on IS, then scaled so the new stack has the IS vol of the live one. Then the round-33 turbulence gate and + .5 earnings yield (EY).

Fixes needed to build the legs (both committed):
- `wheel_ideas_batch6.dcal_weeks`: skip a week whose expiry session has no QQQ close (chain cache ends 2026-12-23, closes a day earlier; it raised KeyError).
- `ttt_stack_legs.py`: it sends the stack's writes to /dev/null, but the stack now writes atomically, so `os.replace` of the missing `.tmp` failed; `os.replace` is a no-op during the build.

The sum of legs tracks `_stack_equity.csv` at corr .95 (IS 2.44 vs 2.57, OOS 2.27 vs 2.20), so the reference here is the live legs at weight 1, not round 33's 3.22 / 2.88.

| leg | IS | OOS | IS vol |
|---|---|---|---|
| wheel | 1.73 | 1.83 | .19 |
| A held-shares put spread | 1.78 | 1.71 | .03 |
| D double calendar | 0.95 | 1.41 | .04 |
| H monthly put spread | 0.37 | -0.43 | .07 |

H is a hedge (corr -.54 with the wheel); its standalone OOS Sharpe is negative.

| leg weights (+ turbulence + .5 EY) | stack IS | stack OOS | IS | OOS | OOS no-10-best |
|---|---|---|---|---|---|
| live, all legs 1 (reference) | 2.44 | 2.27 | 2.98 | 2.91 | 2.50 |
| half-Kelly, diagonal | 2.33 | 2.13 | 2.86 | 2.74 | 2.30 |
| half-Kelly, 50% shrunk to live | 2.44 | 2.23 | 2.95 | 2.85 | 2.43 |
| mean-variance, full covariance (best IS) | 2.76 | 2.26 | 3.36 | 2.89 | 2.46 |
| mean-variance, 50% shrunk | 2.68 | 2.31 | 3.23 | 2.95 | 2.53 |
| inverse vol | 2.67 | 2.28 | 3.30 | 2.89 | 2.46 |
| inverse vol, 50% shrunk | 2.65 | 2.33 | 3.21 | 2.97 | 2.55 |

Equal risk contribution did not converge (the hedge leg's negative covariance makes risk contributions negative); inverse vol is its diagonal version.
Kelly on the whole portfolio is leverage only and leaves Sharpe unchanged; per leg, the diagonal half-Kelly overweights the small, high-Sharpe put-spread leg and loses OOS.

Verdict: refuted. The IS pick (mean-variance, IS 3.36) scores OOS 2.89, below live weights (2.91). The 50% shrunk variants gain at most .06 OOS, which is within noise, and IS ranks them below the unshrunk ones. Backlog 13 and 14 closed.

## Sharpe-3 round 41: wheel entry day and fixed-premium strike (2026-12-24) — refuted

Scripts: `engine/experiments/sharpe3_wheel_items.py` (runs the live QQQ wheel and its variants on the cached 15:50 chains, lev 1),
`backend/sharpe3_round41.py` (swaps the wheel leg inside the four-signal portfolio: p4' = p4 - stack + variant wheel + other stack legs,
then the round-33 turbulence gate and + .5 earnings yield). Backlog 1 and 18.

Variants: puts sold only on Friday signals, only on Monday signals (weekend theta); the 7-day put whose mid / spot is nearest a fixed
premium (0.2%, 0.3%, 0.4%, 0.6%) instead of the 0.20 delta. The live rerun matches the cached wheel leg (corr 1.000).

| wheel | wheel IS | wheel OOS | p4' IS | p4' OOS | + turbulence + .5 EY IS | OOS | OOS no-10-best |
|---|---|---|---|---|---|---|---|
| live (0.20 delta, every signal) | 1.73 | 1.83 | 2.83 | 2.57 | 2.98 | 2.91 | 2.50 |
| puts Friday only | 1.28 | 1.15 | 2.45 | 2.16 | 2.59 | 2.50 | 2.05 |
| puts Monday only | 1.10 | 1.71 | 2.49 | 2.54 | 2.82 | 2.83 | 2.41 |
| premium 0.20% | 0.76 | 1.16 | 2.58 | 2.13 | 2.61 | 2.44 | 2.00 |
| premium 0.30% | 1.49 | 1.35 | 2.96 | 2.24 | 3.00 | 2.53 | 2.09 |
| premium 0.40% | 1.21 | 1.14 | 2.72 | 2.09 | 2.73 | 2.40 | 1.95 |
| premium 0.60% | 1.38 | 1.49 | 2.68 | 2.32 | 2.73 | 2.62 | 2.20 |

Verdict: refuted. Restricting entry days cuts trades and Sharpe in both halves; Friday-only is worst, so there is no weekend-theta edge.
The fixed-premium strike drifts with volatility (closer to the money when vol is low, further when high); the only IS winner (0.3%, 3.00 vs 2.98)
loses .38 OOS and the no-10-best falls in every variant. The 0.20 delta stays. Backlog 1 and 18 closed.

## Sharpe-3 round 42: ITM covered call, semivariance delta, skew timing, conformal strike, meta-labeling (2026-12-24) — refuted

Scripts: `engine/experiments/sharpe3_wheel_items2.py` (live QQQ wheel variants, lev 1, cached 15:50 chains; writes `_wheel_r42.csv`),
`backend/sharpe3_round41.py _wheel_r42.csv` (swaps the wheel leg inside the four-signal portfolio, then the round-33 turbulence gate and + .5 earnings yield).
Backlog 4, 11, 12, 24, 25.

- 4 ITM covered call: call delta .65 / .75 instead of .50 on assigned shares.
- 12 semivariance delta: trailing 21d downside / upside semivariance (shifted) above its IS median: 0.15-delta put, else 0.25.
- 11 skew steepening: 7d put IV at 0.20 delta minus 0.50 delta; sell only on days it rose (or only on days it fell) vs the prior session.
- 25 conformal strike: strike = spot × (1 + 10% quantile of trailing 252 vol-normalized 5-session returns × current 21d vol).
- 24 meta-labeling: logistic on 5d return, 21d vol, VXN; label = next 5 sessions > -2.5%; fit on IS (weights .22 / -.27 / .14, weak); sell only where p > IS 30th percentile.

| wheel | wheel IS | wheel OOS | p4' IS | p4' OOS | + turbulence + .5 EY IS | OOS | OOS no-10-best |
|---|---|---|---|---|---|---|---|
| live | 1.73 | 1.83 | 2.83 | 2.57 | 2.98 | 2.91 | 2.50 |
| call delta .65 | 1.59 | 1.80 | 2.79 | 2.55 | 2.94 | 2.88 | 2.47 |
| call delta .75 | 1.58 | 1.75 | 2.81 | 2.52 | 2.98 | 2.83 | 2.43 |
| semivariance delta | 1.71 | 1.39 | 2.82 | 2.29 | 3.04 | 2.59 | 2.15 |
| skew steepening only | 1.03 | 1.56 | 2.21 | 2.38 | 2.57 | 2.75 | 2.34 |
| skew flattening only | 1.14 | 1.46 | 2.28 | 2.37 | 2.61 | 2.64 | 2.20 |
| conformal strike | 1.42 | 1.61 | 2.59 | 2.44 | 2.77 | 2.80 | 2.38 |
| meta-label | 1.39 | 1.65 | 2.61 | 2.49 | 2.80 | 2.81 | 2.39 |

Bug caught: the first conformal run scaled the 5-session quantile by √5 twice (strikes ~2× too far OTM): wheel OOS Sharpe 4.02 on 1.6% vol
and ~6%/yr return vs the live 14% vol, 12-36%/yr. Year split exposed it; fixed and rerun (row above).

Verdict: refuted. No variant beats live OOS; the only IS winner (semivariance delta, 3.04) loses .32 OOS. Skew-change timing cuts trades
in both directions with no edge either way. Backlog 4, 11, 12, 24, 25 closed.

## Sharpe-3 round 43: rebuilt legs: calendar vol-of-vol gate, broken-wing butterfly, deep-ITM call, sticky strike (2026-12-24) — refuted

Scripts (cached chains, no fetch): `engine/experiments/sharpe3_legs_r43.py` (ttt_stack_legs prelude; calendar and hedge rebuilt),
`engine/experiments/sharpe3_itm_call.py` (deep-ITM call overlay on share-held days), `engine/experiments/sharpe3_wheel_items2.py`
(sticky strike variant). Each variant is a wheel-equivalent column (live wheel leg + new leg - live leg) swapped into the four-signal
portfolio by `backend/sharpe3_round41.py <csv>`, then the round-33 turbulence gate and + .5 earnings yield. Backlog 2, 3, 9, 10.

- 9 vol-of-vol gate: no new weekly double calendar when the 21d std of daily log VXN changes (shifted) is above its IS q quantile.
- 2 broken-wing put butterfly in place of the monthly 2/8% put spread (take 4x): long lo, 2x short mid, long far, monthly + 3% re-strike days, no take profit;
  the plain put spread without take profit as control.
- 3 deep-ITM call: on share-held days hold equal-delta ~0.80 delta ~60 DTE calls instead (rolled under 21 DTE), half-spread + $0.65 a contract
  each way, freed cash at the T-bill. shortcut: share count = wheel equity / spot at entry. Overlay annual return IS -1.2%, OOS -1.9% (823 held days).
- 10 sticky strike: after a down close, sell the strike the 0.20 delta pointed at the session before (closer to the money).

| variant | p4' IS | p4' OOS | + turbulence + .5 EY IS | OOS | OOS no-10-best |
|---|---|---|---|---|---|
| live | 2.83 | 2.57 | 2.98 | 2.91 | 2.50 |
| calendar vol-of-vol gate q.7 | 2.85 | 2.41 | 3.04 | 2.77 | 2.35 |
| calendar vol-of-vol gate q.8 | 2.81 | 2.41 | 2.99 | 2.76 | 2.35 |
| calendar vol-of-vol gate q.9 | 2.78 | 2.55 | 2.96 | 2.87 | 2.47 |
| butterfly 2%/5%/10% | 2.21 | 2.35 | 2.40 | 2.73 | 2.30 |
| butterfly 2%/6%/12% | 2.34 | 2.42 | 2.53 | 2.81 | 2.39 |
| butterfly 3%/6%/12% | 2.26 | 2.37 | 2.46 | 2.75 | 2.33 |
| put spread, no take profit (control) | 2.89 | 2.50 | 3.05 | 2.82 | 2.41 |
| deep-ITM call for shares | 2.70 | 2.43 | 2.87 | 2.75 | 2.34 |
| sticky strike after down days | 2.02 | 2.59 | 2.28 | 2.92 | 2.52 |

Verdict: refuted. IS winners (vol-of-vol gate q.7 3.04, no-take-profit spread 3.05) lose OOS; the butterfly caps the crash payoff the hedge
exists for; the deep-ITM call pays more extrinsic than the freed cash earns; sticky strike ties OOS but is far worse IS, so it would never be picked.
Backlog 2, 3, 9, 10 closed. Every backlog item testable on disk is now tested; only 5 (variance-swap replication) waits on ThetaData.

## Sharpe-3 round 44: short sleeves (de-SPAC shells, ATM-offering shorts at fee >= 10%) (2026-12-24) — ATM short: lead, tail-driven; de-SPAC: refuted

Scripts: `engine/experiments/sharpe3_short_sleeve.py` (daily sleeves from `short_leads_real_borrow.py` events, real IBKR borrow fee each held day,
25 bp a side, equal entry notional, raw and hedged with a long SPY of the same marked notional), `backend/sharpe3_round44.py` (sleeve scaled to
10% IS vol, weight picked on IS from 0.1-1.0), `backend/sharpe3_round44b.py` (robustness). Base = turbulence-gated four-signal portfolio + .5 earnings
yield: IS 3.22 / OOS 2.88 / no-10-best 2.47. SEC full-text search returns HTTP 500 for the live quarter (2026Q4); that quarter is treated as empty.
Report: [sharpe3_round44_short_sleeves](../engine/reports/sharpe3_round44_short_sleeves.md).

| sleeve | alone IS | alone OOS | corr | w (IS) | mix IS | mix OOS | no-10-best |
|---|---|---|---|---|---|---|---|
| de-SPAC short raw (194 events) | 0.53 | -0.01 | -0.04 | 0.4 | 3.29 | 2.87 | 2.46 |
| de-SPAC short SPY-hedged | 0.71 | 0.25 | 0.08 | 0.2 | 3.24 | 2.88 | 2.47 |
| de-SPAC short, cover when fee doubles, raw | 0.16 | 0.32 | -0.04 | 0.2 | 3.23 | 2.91 | 2.50 |
| de-SPAC short, cover when fee doubles, SPY-hedged | 0.27 | 0.50 | 0.05 | 0.1 | 3.21 | 2.90 | 2.49 |
| ATM short fee >= 10% raw (817 events) | 0.61 | 0.67 | -0.20 | 0.7 | 3.46 | 3.16 | 2.78 |
| ATM short fee >= 10% SPY-hedged | 0.96 | 1.09 | -0.01 | 0.5 | 3.33 | 3.12 | 2.73 |

ATM short robustness (mix OOS / no-10-best; raw | SPY-hedged): fixed w .3 3.00/2.60 | 2.97/2.56; w 1.0 3.10/2.70 | 3.04/2.64;
+25 bp a side 3.11/2.71 | 3.06/2.66; +75 bp 3.01/2.61 | 2.95/2.55; enter one session later 3.06/2.66 | 3.00/2.60;
drop 10 best events 3.03/2.63 | 3.00/2.60; **drop best 5% of events: sleeve alone OOS -0.13 | 0.02, mix 2.90/2.49 | 2.85/2.43**;
drop 10 worst events 3.28/2.91 | 3.27/2.89. Event return (hedged): median +2.9%, win 61%, worst 5% -35%, best 5% +34.5%; ~6 positions open per day.
Mix by year (hedged, w .5 vs base): 2020 4.31/4.35, 2021 2.61/2.51, 2022 2.92/2.78, 2023 3.90/3.64, 2024 1.21/1.17, 2025 3.32/3.22, 2026 3.96/3.84.

Verdict: de-SPAC shorts refuted (no OOS lift). The ATM-offering short is the first sleeve to take the mix past 3 OOS (3.12-3.16), and it helps in 6 of
7 years and survives +25 bp a side and a one-day-late entry (3.0-3.1). It is not Sharpe 3: the edge sits in the best 5% of events (without them the
sleeve is flat OOS), no-10-best stays 2.6-2.8, and +75 bp a side or a later entry drops it to ~3.0. Names trade $1-10M a day and are hard to borrow
(fee >= 10%), so capacity is small and borrow recalls are not modelled. Next: paper-trade it (fill price, borrow actually located, recalls) before any sizing.

Addendum (same day): auditor-resignation shorts (8-K Item 4.01 resignations, no SPAC/name-change deal, entry >= $5, hold 126 sessions, 266 events)
as a sleeve on the same base. Refuted. Raw: event median -3.4%, alone IS 0.50 / OOS -0.81, IS-picked w .8 drops the mix OOS to 1.34. SPY-hedged:
event median +7.1% but alone OOS 0.02; IS-picked w .2 gives mix OOS 2.77 (below the 2.88 base); without the best 5% events alone OOS -0.38.
ATM + auditor events pooled in one equal-notional sleeve (SPY-hedged): mix OOS 2.83-2.94 across weights, so pooling dilutes the ATM lead
instead of spreading its tail risk. Script `backend/sharpe3_round44b.py` (event sets atm, aud, atm+aud).

## Sharpe-3 round 45: credible buyback (share-count shrinker book) as a sleeve (2026-12-24) — refuted

Script `backend/sharpe3_round45.py` (execs `backend/buyback_book_perfect.py`, inputs in `backend/_bb/` copied from the project folder).
Backlog 33 (credible buyback = companies that actually retire shares): best cell of the shrinker book (shares shrink < -2%, low-vol half,
large third, inverse-vol weight), monthly, scaled to 10% IS vol, added to the turbulence-gated four-signal portfolio + .5 earnings yield.
Sharpe on monthly returns x sqrt(12) (reference on this measure: IS 3.36 / OOS 3.07 / without 3 best months 3.21; daily OOS is 2.88).

| sleeve | alone IS | alone OOS | corr | w | mix IS | mix OOS | without 3 best months |
|---|---|---|---|---|---|---|---|
| shrinker book (IS pick) | 0.94 | 1.11 | 0.43 | 0.1 | 3.34 | 3.06 | 3.18 |
| shrinker book | | | | 0.5 | 3.18 | 2.98 | 3.03 |
| shrinker book minus SPY | 0.96 | -0.67 | -0.20 | 0.3 | 3.68 | 2.91 | 2.90 |
| shrinker book minus SPY (IS pick) | | | | 1.0 | 4.06 | 1.99 | 1.74 |

Verdict: refuted. The raw book is mostly beta (corr 0.43) and lowers the mix at every weight; minus SPY it wins IS (4.06) and loses OOS
(alone -0.67), the classic IS-fit trap. Item 33's 8-K join adds nothing the share-count rule does not already capture.

## Sharpe-3 round 46: variance-swap-replicated variance risk premium as a size gate (2026-12-24) — refuted

Script `backend/sharpe3_round46.py` (backlog 5). No ThetaData fetch needed: model-free 30d QQQ implied variance (CBOE VIX method, r = 0) from the
cached 15:50 chains `engine/.cache/chain_1550/QQQ/days` (1,753 days 2020-2026; every day has expirations out to 42-53 DTE). Replicated vol median
24.1%, correlation with VXN 0.987, median gap +0.27 vol points, so the "true replication" adds almost nothing over round 39's VXN proxy.
Gate as round 39: halve (or x1.5) the turbulence-gated four-signal portfolio when the prior day's premium is in its trailing 252d (min 126) decile; + .5 EY.

| premium decile | days IS / OOS | p4 inside IS / OOS | mix IS | mix OOS | no-10-best |
|---|---|---|---|---|---|
| reference (no gate) | | | 3.22 | 2.88 | 2.47 |
| swap - realized bottom x.5 | 70 / 137 | 2.41 / 3.04 | 3.19 | 2.80 | 2.37 |
| swap - realized bottom x1.5 | | | 3.23 | 2.86 | 2.45 |
| swap - realized top x.5 | 60 / 130 | 4.26 / 2.19 | 3.17 | 3.00 | 2.59 |
| swap - realized top x1.5 | | | 3.19 | 2.67 | 2.24 |
| swap - GARCH bottom x.5 | 92 / 139 | 2.91 / 3.06 | 3.14 | 2.79 | 2.36 |
| swap - GARCH bottom x1.5 (best IS) | | | 3.26 | 2.91 | 2.50 |
| swap - GARCH top x.5 | 85 / 100 | 4.41 / 5.52 | 3.11 | 2.64 | 2.23 |
| swap - GARCH top x1.5 | | | 3.20 | 3.00 | 2.59 |

Verdict: refuted. The IS pick (GARCH bottom x1.5) reads OOS 2.91 / no-10-best 2.50, a tie with the reference; the swap - realized decile flips
sign between IS and OOS, as the VXN proxy did. Backlog 5 closed.

## Sharpe-3 round 31 final: weekly implied-volatility signals, full 2020-2026 sample (2026-12-25) — refuted

Fetch finished: `backend/_iv_wk`, 208 dates, top 200 stocks by dollar volume. Every 5th trading day from 2025-10 on, every 10th before
(thinned because of ThetaData session contention; signals are carried forward daily with a max age). Direct ThetaData login (THETA_DIRECT=1),
single fetcher enforced by a file lock, 25-minute stall watchdog. Test: `IV_DIR=_iv_wk IV_AGE=21|10 python sharpe3_iv.py` (long-short decile books, 25 bp).

Signal alone (IS 2020-03..2022 / OOS 2023+, no-10-best OOS), IV_AGE 21:

| signal | IS | OOS | no-10-best OOS | corr with p4 | p4 + .5 z OOS |
|---|---|---|---|---|---|
| call-put IV spread | -0.64 | 0.04 | -0.61 | 0.19 | 2.37 |
| put skew | -0.19 | 0.37 | -0.19 | 0.02 | 2.49 |
| IV premium over realized | 0.12 | 0.08 | -0.61 | 0.08 | 2.43 |
| term structure (far - near) | 0.53 | -0.27 | -0.95 | -0.12 | 2.45 |

Four-signal portfolio alone: IS 2.95 / OOS 2.53 / no-10-best 2.10. IS-picked weight is 0 for three signals; term gets 0.75 on IS (3.14) and
falls to OOS 2.38 / no-10-best 1.93. IV_AGE 10 is worse (call-put IS -0.96, term OOS -0.61; IV premium k .25 gives OOS 2.50 vs 2.53).
By year, no signal has a consistent sign (call-put 2023 +2.37 but 2021 -1.59, 2025 -1.75).

Verdict: refuted. None of the four option-implied cross-sectional signals is positive out of sample after removing the 10 best days, and
every blend lowers the four-signal portfolio out of sample. The interim skew lead (+1.08 on the partial weekly sample) did not survive the IS years.

### Stock-offering (at-the-market) short: paper trade started (2026-12-25)
The round-44 lead (mix 3.12 OOS but 2.73 without the 10 best days) now runs as a forward paper trade (`engine/experiments/atm_paper.py`,
Celery `atm-paper-daily`): new 8-K at-the-market offerings with the backtest filter, IBKR fee and shares recorded daily, short at the next
open if fee >= 10%, 21 sessions vs SPY. Open; judged after >= 30 closed shorts. `engine/reports/atm_paper.md`, log 209. Rerun on the corrected reference 3.17 / 2.82 / 2.41: raw w .7 OOS 3.06 / no-10-best 2.67; without the best 5% of trades 2.81 / 2.40 (= reference).

### High IBKR borrow fee (>= 100%) as a short signal: refuted (2026-12-25)
807 fee crossings (>= $10, 2015-2026): short median -6.9% over 20 sessions after the real fee; the stock lags SPY (long side -2.2%) but by less than the ~8% fee.
Every mix weight lowers the Sharpe-3 reference. `engine/reports/high_fee_short.md`, log 210.

### Reg SHO joiner short as a Sharpe-3 mix sleeve: refuted (2026-12-25)
31 clean events (fee >= 100%, >= $10): sleeve Sharpe OOS 0.14, every weight lowers the mix (IS-picked w .4: OOS 2.68 vs corrected reference 2.82). `engine/reports/regsho_short_mix.md`, log 211.

### Sharpe-3 round 47: crypto funding carry sleeve: refuted (2026-12-25)
BTC+ETH basis carry minus T-bill: mix OOS 3.34 at IS-picked w 2, but only with 10x notional on a 0.6%/yr-vol spread; carry negative
after T-bill in 2025-26, and T-bill + 1% financing removes the gain (OOS 2.83 vs reference 2.82). `engine/reports/sharpe3_round47_crypto_carry.md`, log 212.

### Follow-on offering short sleeve: refuted (2026-12-25)
158 underwritten follow-ons (>= $10, 8-K full-text search): no post-offering drift, sleeve OOS -0.48, mix OOS 2.76 vs reference 2.82.
`engine/reports/followon_short_mix.md`, log 213.

### Reverse-split short sleeve with real borrow: refuted (2026-12-25)
313 shortable liquid reverse splits: median +3.4% but squeezes (worst 5% -71%) cancel it; sleeve OOS ~0, mix no better than reference 2.82.
`engine/reports/rsplit_short_mix.md`, log 214.

### Short sleeves with a 10% close stop: lead, mix OOS 3.21 but tail-driven (2026-12-25)
Stock-offering short + reverse-split short with a 10% stop: IS 3.45 / OOS 3.21 / no-10-best 2.84 vs reference 3.17 / 2.82 / 2.41; survives
costs and a one-session delay, not dropping the best 5% of trades (2.73). Stop level picked out of three. `engine/reports/short_stop_mix.md`, log 215.
Stop plateau (log 215): the combined mix holds OOS 3.15-3.21 across 7.5-15% stops; without the best 5% of trades still 2.68-2.73.
Pooled short sleeves (log 216): adding Reg SHO, high-fee and auditor shorts to the stock offering + reverse split sleeve dilutes it (mix OOS 2.46-2.80); refuted.
Sharpe-3 round 48 (log 217): short sleeve + noise band on the reference mix, OOS 3.28 (new best); still 2.61 without the short sleeve's best 5% of events.

## 2026-12-25 — bitbo.io chart list (from its public sitemap, https://charts.bitbo.io/sitemap.xml; pages themselves are behind a Cloudflare check, not scraped)
About 230 chart pages. Sorted for the bitbo TODO (rebuild from free data, test on top of the saved BTC sleeve):
- ALREADY TESTED (CryptoQuant work, same metric): stock-to-flow, colored-s2f, s2fx, sf-multiple, sf-power-law, sf-rainbow, stock-to-flow-bands-price; mvrv, mvrv-bands, mvrv-crosses, net-unrealized-profit-loss, realized-price, sth-realized-price, lth-realized-price, rp-lth-sth, sth-mvrv, lth-mvrv, sopr, sth-sopr, lth-sopr, cdd, vdd-multiple, puell-multiple, hash-ribbons, nvt, supply-in-profit, sharpe-ratio, funding-rate, tether-mkt-cap-mom/yoy, price-drawdown-from-all-time-high.
- NEW, TESTABLE WITH FREE DATA (price, Coin Metrics, FRED, alternative.me):
  - price cycle models: ma-200w, 300w-ma, ma-200w-cycles, mayer-multiple (200d), colored-mayer-multiple, 50-200-day-ma, sma1458, pi-cycle-top-estimate, pi-cycle-bottom, golden-ratio, long-term-power-law, power-law-oscillator, power-law-rainbow, rainbow, 4y-multiple, cycle-low-multiple, never-look-back-price, 499/500-day-halving-window, price-after-halving.
  - momentum: daily-rsi, monthly-rsi, macd, rsi-macd, ichimoku-cloud, avg-daily-returns, yearly-roi.
  - realized-price family: realized-mayer-multiple, realized-price-momentum, 50marp, 50marp-momentum, 180-day-rp-change, 5m-2yr-rp, 10yr-realized-price, sth-rp-standard-deviation-bands, mvrv-bands-lth, supply-in-profit-ratio(-lth).
  - holder / value models: cvdd, balanced-price, terminal, thermocap-multiple, reserve-risk, dormancy_flow, revived-supply, ancient-supply*, dormant-coins, lth-rate-of-spending, lth/sth supply change, long/short-term-holder-supply (need age data: Coin Metrics community has partial, BGeometrics 2022+).
  - sentiment / macro: fear-greed (+ 100-day MA; alternative.me free API, 2018+), dxy, vix, fed-balance-sheet, fed-funds, us-m2, cpi, 10yr-treasury, btc-gold, equities-correlation, sp500-btc, bitcoin-dominance.
  - flows: etf-flows-vs-new-btc, etf-holdings-vs-new-supply (2024+ only), mstr-nav-premium.
- NOT SIGNALS (calculators, holdings pages, admin, account): cagr/loan/retirement calculators, *-holdings, mstr-btc-*, halving-dates, price-history, profile/*, admin/*, etc.

## 2026-12-25 — More chart sites: lookintobitcoin, BGeometrics, CoinGlass, Newhedge (+ bitbo), rebuilt and tested (test_i.py, fetch_c.py)
Chart lists from each site's public sitemap, in engine/experiments/onchain_btc/site_chart_lists/: bitbo ~230, lookintobitcoin 103, BGeometrics 215, CoinGlass on-chain 499, Newhedge 726 (mostly variants: address tiers, holdings, per-coin copies).
Access (no scraping of protected data):
- lookintobitcoin.com: pages open; robots.txt disallows /api (the chart data). List only.
- charts.bgeometrics.com: robots allows all; free users get a public static JSON per chart cut to the last 4 years (paid login for full history). Same data and window as the bitcoin-data.com free API already used (2022-12+).
- coinglass.com: pages open, chart data from its paid API. List only.
- newhedge.io: robots allows pages but Cloudflare challenge (403); its /api/v2/metrics is disallowed. List only.
- bitbo: Cloudflare (428); sitemap public. List only.
New free data: alternative.me Fear & Greed API (2018-02+), Coin Metrics AdrActCnt, TxCnt, AdrBalCnt (2010+).
Rebuilt 25 indicators; BTC Sharpe 2014-19 / 2020-23 / 2024+, saved sleeve 1.47 / 1.77 / 1.36. On top of it (AND):
- price > 200w MA 1.47 / 1.67 / 1.36; 50d > 200d 1.36 / 1.58 / 1.06; investor tool (< 5 x 2y MA) 1.34 / 1.77 / 1.36; golden ratio (< 1.6 x 350d) 1.27 / 1.39 / 1.51; power law < 2x fair 1.30 / 1.76 / 1.36, < fair 1.29 / 1.40 / 1.42; MVRV Z < 6 1.43 / 1.87 / 1.36; MVRV Z 2y < 3 1.12 / 1.23 / 1.25; thermocap < 20 1.21 / 1.50 / 1.46; delta cap floor 1.47 / 1.77 / 1.36; realized price rising 1.32 / 1.52 / 1.18; RSI14 > 50 1.48 / 1.76 / 1.36; MACD > signal 1.65 / 1.67 / 0.99; Ichimoku above cloud 1.44 / 1.73 / 1.25; halving window 0-500d 1.20 / 1.35 / 0.93, 0-550d 1.35 / 1.52 / 0.76; Fear & Greed < 75 0.48 / 1.54 / 0.97, > 100d MA 0.83 / 1.55 / 0.75, < 25 contrarian -0.48 / 0.45; active addresses 30d > 365d 1.55 / 1.70 / 0.22; active address sentiment 1.17 / 1.53 / 1.33; non-zero addresses rising 1.42 / 1.37 / 0.19.
- Closest: Mayer multiple 1-2.4 1.58 / 1.82 / 1.38 and Pi cycle top 1.61 / 1.82 / 1.36. Robustness (2014-16 / 2017-19 / 2020-21 / 2022-23 / 2024+): Pi top changes 12 days in 12 years (the 2017 and 2021 peaks); 1.8x hurts 2017-19 (1.41 vs 1.75), 2.2x changes nothing. Mayer < 2.4 changes 49 days, all at tops; Mayer > 1 mixed (2020-21 and 2022-23 worse); 1.1 floor -> 1.01 in 2022-23. Top exits too rare to trust (same as the earlier top-exit test).
REFUTED: no new chart improves the saved sleeve in all periods. Now (2026-12-22): Mayer 0.70, 200w MA $68.7k, power-law fair $160k, MVRV Z -0.05, Fear & Greed 12 (extreme fear), 976 days since the 2024 halving.
Not rebuildable free: HODL / realized-cap HODL waves, address-balance tiers, LTH/STH supply (long history), CVDD, balanced/terminal price, reserve risk, dormancy, whale shadows (need coin-age data).

## 2026-12-25 — Separate BTC strategies (user: "find me multiple good bitcoin strategy"; test_j.py, fetch_d.py, strategies.csv)
New free data: FRED public CSV (DTWEXBGS, VIXCLS, WALCL, WTREGEN, RRPONTSYD, M2SL, DGS10, T10Y2Y, DFII10, FEDFUNDS, T5YIE), yfinance gold/QQQ/ETH/SPY/TLT/oil, Coinbase Exchange public daily candles (2015-07+, Coinbase premium vs Binance), Binance public hourly klines (2017-08+).
Standalone, 100% of a BTC budget, 10 bp per switch; CAGR / Sharpe / max DD for 2014-17 | 2018-21 | 2022-23 | 2024+; corr with the saved sleeve 2018+:
- SAVED SLEEVE 95/1.72/-32 | 73/1.50/-34 | 40/1.62/-13 | 32/1.36/-12.
- GOOD AND DIFFERENT: capitulation DCA (buy 1/52 weekly while NUPL < 0, sell all at NUPL > 0.6) 38/1.33/-26 | 14/1.58/-5 | 25/1.38/-10 | 7/1.12/-8, corr 0.41. Choppiness index < 50 AND 20d trend 72/1.67/-22 | 35/1.02/-30 | 31/1.36/-18 | 19/1.14/-11, corr 0.62. Funding carry (spot long + perp short while 7d funding > 0, 20 bp per switch) per $ of capital with 50% perp margin: 2018-21 8.3% / Sharpe 7.9, 2022-23 3.6% / 5.9, 2024+ 5.3% / 10.6, max DD -1%, corr 0.05 (T-bills 1.1 / 3.5 / 4.3%: excess +1 to +7%/yr; needs a crypto derivatives venue, exchange risk; CME basis via IBKR not tested -> TODO).
- REDUNDANT (corr ~0.8 with saved, lower Sharpe): Donchian 55/20 1.40 / 1.29 / 0.70 / 0.72; Ichimoku 1.52 / 1.37 / 0.92 / 0.79; 20d trend alone; RSI14 > 50.
- WEAK OR BROKEN: 12-month momentum (DD -77%), MACD (2022+ 0.21 / 0.31), halving window, Coinbase premium > 0 (0.94 / 0.84 / 0.41 / 1.01), Fed net liquidity rising, DXY < 50d, VIX < 20, BTC/gold > 200d, QQQ > 200d alone, hash ribbon, yearly-high breakout, days since ATH, turn of month, weekdays only.
- SESSIONS (Binance hourly, by cost per switch; Sharpe 2017-19 / 2020-21 / 2022-23 / 2024+): at 0 bp no session beats buy-hold in every period (US 13-21 UTC 0.73 / 1.49 / 0.10 / 0.37 vs hold 0.63 / 1.59 / 0.19 / 0.35; Asia 0-8 -0.87 / 0.14 / -0.27 / 0.47; weekends 0.47 / 0.51 / -0.53 / 0.43). Only hint: last 2h of the US day (19-21 UTC) -0.02 / 2.29 / 0.66 / 1.23 at 0 bp, 0.12 in 2024+ at 2 bp, negative at 5 bp. Correction of an earlier line: sessions are not killed by costs alone; there is no consistent gross edge either, and the one hint needs < 2 bp per switch (maker or futures fills). TODO if wanted: 19-21 UTC on CME micro futures with real fills.
BTC books on the BTC budget (Sharpe 2014-17 / 2018-21 / 2022-23 / 2024+, worst DD): saved only 1.72 / 1.50 / 1.62 / 1.36 (-34%); saved + capitulation 50/50 1.82 / 1.64 / 1.66 / 1.51 (-28%): better in all 4 periods, DD about halved after 2022; saved 60 / capitulation 40 1.82 / 1.60 / 1.67 / 1.47; saved + chop-trend 50/50 1.80 / 1.43 / 1.65 / 1.39; all three 1/3 each 1.88 / 1.52 / 1.71 / 1.49.
In the full mix (wheel lev 0.5 + RSI2 + cluster .5; saved sleeve 0.25 with x1.5 near cost, gated QQQ > 200d): + capitulation 0 / 0.10 / 0.20 / 0.30 gated 38.1 / 2.37, 39.0 / 2.38, 39.9 / 2.38, 40.8 / 2.38 (2024+ 30.1 / 2.20 -> 32.9 / 2.29), worst DD -9.7 throughout; ungated 0.20 40.8 / 2.41 / -9.6 (2020-23 Sharpe 2.53, 2024+ 31.9 / 2.26). CANDIDATE: capitulation DCA at 0.20, not gated by QQQ (bottoms happen when QQQ is weak). Now: NUPL -0.03, the capitulation DCA has been buying weekly since 2026-12-07.

- User saved (2026-12-25): BTC capitulation DCA as a technique, 20% of the account, not gated by QQQ (techniques.md row replaces the optional 0-5% capitulation sleeve). Mix 40.8 / 2.41 / -9.6.

## 2026-12-25 — STH SOPR Multiples 30DMA/365DMA as its own trade (user: "looks tradable"; test_k.py)
Real STH-SOPR (BGeometrics, multiple from 2023-10-18) and a 2014+ proxy (price / 155d avg as the STH cost; multiple corr with the real one 0.77). CAGR / Sharpe / max DD.
- Real, 2024 | 2025-26 | 2023-10+: buy-hold 121/1.76/-26 | -29/-0.50/-66 | 18/0.58/-66; saved sleeve 107/2.46/-8 | 5/0.38/-11 | 45/1.67/-14. Multiple > 1 AND rising (vs 7d ago): 96/2.34/-15 | 12/0.83/-12 | 36/1.46/-15, in market 23%. Multiple > 1 alone 0.83 all; rising alone 0.65; < 1 contrarian 0.02.
- As a second sleeve (real window, corr with saved 0.65): saved 50 / STH 50 Sharpe 1.73 (2025-26 0.70 vs 0.38); saved + capitulation + STH 1/3 each 1.85 vs saved + capitulation 1.84.
- Long history (proxy, Sharpe 2014-17 / 2018-21 / 2022-23 / 2024+): > 1 AND rising 1.38 / 0.88 / 0.43 / 0.93 vs saved 1.72 / 1.50 / 1.62 / 1.36; saved 50 / proxy 50 1.62 / 1.33 / 1.09 / 1.31 (worse in every period); 70/30 1.68 / 1.43 / 1.35 / 1.37.
Verdict: PAPER CANDIDATE, not saved. Tradable on its own in 2023-26 (Sharpe 1.46, beats holding) and it helped in the 2025-26 chop, but 3 years only and the long-history proxy says it adds nothing. Track: long when the multiple is > 1 and higher than 7 days ago. Now: multiple 0.984 (below 1) -> out.

## 2026-12-25 — Threshold crosses as BTC entries (user: "buyable when it crossed 1", "others are buyable when they cross a threshold"; test_l.py, test_m.py, cross_scan.csv)
STH SOPR multiple crossing up through 1 (30-day cooldown; buy next day). Real multiple 2023-10+: 6 crosses (2023-10-26, 2024-02-13, 2024-11-01, 2025-05-08, 2026-04-27, 2026-07-21); 30d after +16.8% (win 83%) vs +2.2% any day; 90d +17.9% vs +8.0%; 180d +29.8%, 5/5 up. Proxy 2014+ (15 crosses): 60d +27.0% vs +11.1%, 90d +29.1% (win 80%) vs +18.3%. Good entry.
As a trade it fades: proxy, buy the cross and sell below 1, Sharpe 1.57 / 1.46 / 0.79 / 0.27 (2014-17 / 2018-21 / 2022-23 / 2024+); hold 90d 1.23 / 0.80 / 0.37 / 0.14. Real, hold 90d 2023-10+ Sharpe 1.11 vs saved 1.67. Third sleeve next to saved + capitulation: 1.75 / 1.53 / 1.31 / 1.02 vs 1.82 / 1.64 / 1.66 / 1.51 (real window 1.62 vs 1.84). Not added.
Every long-history indicator (25), best cross threshold (IS deciles) and direction picked on 2014-19, judged on 2020-26 by the 90d return after the cross (any day 2020-26 +15.0%): 10 of 25 kept a positive edge with >= 4 events, about what luck gives (12). Held with the most events: hash ribbon crosses up 1.04 (20 events, +31% vs +15%), RSI14 crosses up 72 (18, +26%), price up 29% in 20d (10, +30%, win 90%), Puell crosses down 1.78 (6, +38%), DXY crosses up 0.99 of its 50d (21, +20%). Failed out of sample: MVRV / NUPL cross down 2.68 / 0.627, STH multiple proxy cross 0.984 (+3%), Fear & Greed cross down 37 (-1%), active addresses, exchange flows, 1y Sharpe, realized-price Mayer.
Survivors as trades, Sharpe 2014-17 / 2018-21 / 2022-23 / 2024+ (book = saved + capitulation 1.82 / 1.64 / 1.66 / 1.51): hash ribbon hold 90d 2.18 / 1.04 / 0.43 / 0.43; RSI 72 hold 60d 1.95 / 0.99 / 1.02 / 0.46; price +29% hold 60d 1.42 / 0.91 / 0.85 / 0.49; Puell hold 60d 1.23 / 0.51 / - / 1.50. Book 2/3 + each 1/3: lower Sharpe in 2018-21 and 2022-23 for every one; only Puell 60d higher in 2024+ (1.68). REFUTED as additions: crosses mark good entries but the saved sleeve already holds those moves.

## 2026-12-25 — Threshold crosses on the remaining charts of both CryptoQuant dashboards (test_n.py, cross_scan_dash.csv)
Same method as test_m: best decile threshold and direction picked in-sample, judged out of sample by the return after the cross (buy next day). Groups by data length: long history (pick 2014-19, judge 2020-26, 90d hold); Binance taker/funding (pick 2017-21, judge 2022-26, 90d); Binance futures archive (pick 2022-23, judge 2024-26, 30d); BGeometrics (pick 2023-24, judge 2025-26, 30d).
Result: 13 of 35 kept a positive edge with >= 4 events, fewer than luck (~18). REFUTED as a set.
- Kept (edge vs any day out of sample, events): Puell incl. fees crosses down 1.75 +11.0% (7, win 86%; same signal as test_m Puell 1.78); USDT market cap 30d change crosses down 17% +14.9% (6, win 83%); Garman-Klass vol crosses up 0.99 +22.2% (4); ADX crosses up 28.8 +2.4% (33); taker buy ratio 30d crosses down 0.486 +15.1% (7, win 57%); taker 7d vs 90d +3.1% (13); all-account L/S crosses down 1.72 +1.4% (19, win 42%); top-trader L/S +5.8% (4); futures power +0.9% (13); STH MVRV crosses up 1.14 +1.9% (6, win 33%); CDD z +3.9% (8); supply in profit / 90d +4.1% (5); RHODL +2.9% (4).
- Failed: Bitcoin Composite Index (-12.8%, 14 events), Bull-Bear cycle (-16.6%), investor cap / MVRV (-17.4%), adjusted MVRV z (-12.6%), NUPL z (-7.4%), +DI minus -DI, funding 7d / 30d, L/S vs 90d avg, OI 7d change, futures sentiment, STH SOPR, LTH SOPR, SOPR, LTH MVRV, LTH realized price, binary CDD, STH SOPR multiple (real, cross down), LTH/STH SOPR ratio; NVTS and STH realized-price drawdown too few events.
- Only repeat across both scans: Puell crossing down through ~1.75-1.78 (miner revenue cooling after a spike). As a 60d trade next to the book it lowered Sharpe in 2018-21 (see test_m entry), so not added.
- WATCH (manual entry timing, not a rule): STH SOPR multiple 0.984 on 2026-12-22; a cross back above 1 has been followed by +16.8% in 30 days on average (6 of 6 real crosses since 2023-10 positive at 180d).

## 2026-12-25 — Z-score thresholds and indicator MA crossovers on all 60 indicators (test_o.py, cross_scan_z.csv; user: "try with z-index thresholds and different crossovers")
Each indicator as a rolling z-score (365d; 180d for short histories), crosses up/down at -2, -1.5, -1, -0.5, 0, +0.5, +1, +1.5, +2; plus the indicator's own MA crossovers 7/30, 30/90, 30/365, 50/200, both directions. Best of ~26 triggers per indicator picked in-sample (>= 5 events), judged out of sample, same groups and holds as test_n.
Result: 27 of 60 kept a positive out-of-sample edge, coin-flip median 30 (95th pct 37). No skill as a set. REFUTED.
- Biggest kept, all with few events: Puell z crosses up +2 +55% (4 events, 4/4 up), power-law ratio z crosses down +2 +21% (5), 1y Sharpe z crosses down +1.5 +21% (8), exchange supply 30d change z crosses down +2 +12% (10), funding 7d z crosses up +1 +8% (10), Fear & Greed z crosses down +1 +9% (15), hash ribbon z crosses up 0 +7% (27), LTH/STH SOPR ratio MA30 > MA90 +8% (4), LTH SOPR z up -0.5 +7% (11).
- Biggest failures: STH SOPR multiple proxy z down +0.5 -30%, realized-price Mayer -26%, active addresses -11%, drawdown -11%, MVRV z up 0 -8.5%, Mayer z up 0 -7%.
- Compared with the decile thresholds (test_m 10/25, test_n 13/35) the z-score and MA-cross versions are no better. Threshold-cross timing on these charts is not a reliable edge beyond the saved rules.
