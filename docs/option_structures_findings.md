# Option Structures — Backtest Findings

*Saved 2026-12-20. Ten multi-leg structures tested on SPY and QQQ, 2020-03 to 2026-12-18, with gates,
take-profit vs hold-to-expiry, and rolling. Code: `engine/experiments/five_plans.py`; raw tables:
`engine/reports/five_plans*.csv`; details: `engine/RESEARCH_LOG.md`.*

> **Bottom line:** none of the ten structures has an edge. The only thing that works is the
> **plain short put** (~2% OTM, ~40 DTE), **rolled at expiry** when it finishes ITM instead of
> taking the loss. Rolled out to the ~0.25-delta put, held: SPY +0.93% of spot per trade (t 4.3),
> QQQ +1.24% (t 4.3), at mid and at bid/ask, positive in 2020-23 and 2024-26.

## Method
- Legs from the EOD option chain (max DTE in the cache ~60, so no LEAPS). One trade at a time per ticker and plan.
- Fills: `mid` = entries and take-profits at mid, stops and time exits at bid/ask; `ba` = everything at bid/ask.
- P&L in % of spot per trade, and in % of capital (max loss for defined risk, 20% of spot for naked shorts).
- Pass bar (many tests): |t| >= 3.4, same sign in 2020-23 and 2024-26, on both SPY and QQQ, both fills.
- Every plan run as: managed (plan's take-profit / stop / time exit), held to expiry, gated, and rolled.

## Structures (mid, % spot per trade, SPY / QQQ)

| structure | managed | hold to expiry | verdict |
|---|---|---|---|
| Poor man's covered put (diagonal proxy) | -0.26 / -0.12 | loses | refuted |
| Call backspread 1x2 | ~0 / ~0 | ~0 | refuted |
| Big lizard | -0.26 / -0.34 | -0.05 / -0.63 | refuted |
| Put Christmas tree 1-3-2 | -0.21 / -0.43 | better, still fails | refuted |
| Synthetic long + short call | +0.45 / +0.52 | — | worse than shares (+0.80 / +1.07) |
| Batman | loses | — | refuted |
| Bullish seagull | +0.42 / +0.26 | +0.87 / +0.95 | fails the bar |
| Double call butterfly | loses | — | refuted |
| Reverse jade lizard | +0.33 / +0.12 | +0.65 / +0.93 | fails the bar |
| Call ladder | -0.06 / -0.21 | ~0 / -0.33 | refuted |

- **Hold vs take-profit:** holding to expiry beats the managed exits for most plans; stops mostly lock in losses.
- **Gates** (VIX rank >= / < 0.5, above / below SMA200 and SMA50, RSI(14) < 40 / > 60): nothing passes.
  Best: reverse jade above SMA50, SPY +0.49 (t 4.3 mid / 3.6 ba) but QQQ t 2.5.
- **Where the reverse jade's profit comes from:** the short put. Short put alone above SMA50: SPY +0.29, QQQ +0.35;
  plain put beats the jade in total P&L. The call spread adds nothing.

## Rolling (reverse jade, seagull, big lizard, call ladder, short put)
Variants: roll when tested (short |delta| >= 0.5) or at expiry (short leg still ITM on its last session);
new leg ~40 DTE at the same strike or ~0.25 delta; once per leg; with and without the 50% take-profit.

| plan, best roll variant | SPY (t mid / ba) | QQQ (t mid / ba) | worst trade (% cap) |
|---|---|---|---|
| **Short put, roll at expiry to .25d, hold** | **+0.93 (4.26 / 4.23)** | **+1.24 (4.32 / 4.27)** | -23 / -37 |
| Short put, roll at expiry same strike, hold | +1.07 (3.94 / 3.88) | +1.41 (4.06 / 4.01) | -33 / -37 |
| Short put, hold to expiry (no roll) | +0.71 (2.8 / 2.8) | +0.92 (2.4 / 2.4) | -31 / — |
| Reverse jade, roll at expiry same strike + tp | +0.90 (3.4 / 3.1) | +0.90 (2.7 / 3.1) | -44 / -56 |
| Seagull, roll at expiry same strike + tp | +0.81 (3.5 / 3.4) | +0.94 (2.8 / 2.3) | -53 / -67 |
| Big lizard, call ladder | negative on QQQ in every variant | | down to -135 |

- Roll at expiry beats roll when tested; rolling early (delta 0.5) fails on QQQ.
- On the structures, rolling roughly doubles the worst trade: it moves the loss later, it doesn't remove it.
- Short put roll at expiry (.25d): ~52 / 50 trades, ~31 days each, ~37% / 48% of capital per year
  (~7% / 10% of notional; SPY buy-and-hold ~13%/yr).

## The surviving strategy: short put, rolled at expiry (rules as backtested)
1. **Entry:** on the next session's close, sell 1 put ~2% below spot with ~40 days to expiry (SPY or QQQ), at mid. One position per ticker at a time.
2. **During the trade:** no take-profit, no stop. Hold.
3. **On the last session before expiry:**
   - put out of the money: let it expire worthless, keep the full credit, trade over.
   - put in the money (spot below strike): buy it back at the ask and sell a new put in the next expiry ~40 days out, at ~0.25 delta (lower strike), at mid. Usually a net debit: the loss is moved, not erased.
4. **Rolled put:** held to its own expiry, settled at intrinsic (no second roll). Then the next trade starts.
5. **Numbers:** ~51 trades per ticker over 2020-03 to 2026-12, ~31 days per trade, win rate 87% (SPY) / 82% (QQQ). Capital = 20% of spot (margin proxy, not cash-secured); P&L per year is the simple sum of trades, no compounding, no interest on idle cash.
6. **Why it works:** puts ~2% OTM are priced above what SPY/QQQ realize (variance premium). Rolling at expiry, instead of stopping out, keeps the position through V-shaped recoveries (2020, 2022 lows, 2025) where a stop locks in the loss. Rolling to 0.25 delta moves the strike down so the recovery needed is smaller.
7. **What can hurt it:** a slide that continues through the roll (rolled put settles deep ITM: worst -23% / -37% of capital); in a cash-secured account the return on full notional is ~7% / ~10% a year, below SPY's ~13%.

## Open questions / caveats
- Compared with the wheel below: on the wheel, assignment beats rolling.
- One position at a time; EOD quotes, not 15:50 ET; no early assignment or margin modelled.
- Many variants tried: expect some selection bias even with the 3.4 bar.

## When are puts overpriced? (2026-12-20)
- 2017-2026: 30-day implied vol beat the vol that followed on 83% of SPY days and 77% of QQQ days.
- Puts were underpriced when VIX > VIX3M (backwardation), RSI14 < 30, after a 20% IV jump in 5 days, or 7-15% into a drawdown. They were richest when VIX/VIX3M < .85. Nothing reached |t| >= 3.4.
- Entering the short put only on "rich" days never beat selling every cycle (roll@exp t 4.3 ungated vs 1.7-3.8 gated). The big losers were entered in calm markets, so no entry filter catches them.

## Wheel: roll at expiry vs assignment (2026-12-20)
Tested on the 49-name book (`engine/experiments/book_roll.py`). Rolling the ITM put instead of taking assignment
loses or ties: book_new 22.4% CAGR / Sharpe 1.47 with assignment vs 16.2 / 1.30 rolled once and 15.3 / 1.22 rolled up to 3 times;
book_current 17.4 / 1.41 vs 17.4 / 1.48 (once) and 13.4 / 1.11 (3x). Max DD worse in every roll variant. The wheel's
return comes from owning the assigned shares through the recovery; rolling gives that up for no extra premium.
**Rule: in the wheel, take assignment. Roll at expiry only for a standalone short put with no plan to own the shares.**
