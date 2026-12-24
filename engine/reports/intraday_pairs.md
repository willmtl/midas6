# Intraday pairs (video Y-xX2Vv-rgc)

**Claim:** pairs trading on S&P 500 stocks, tested out of sample from 2017-12 to 2026-08 over 9,007 trades:
- 5-minute bars: 17bp a trade before costs. Sharpe 3.3 gross, 2.3 at 5bp a leg, 1.3 at 10bp a leg. Every year positive.
- Daily bars: about 11bp a trade, roughly what it costs to trade. 30-minute bars earn about a quarter of the 5-minute figure.

**Test:** `engine/experiments/intraday_pairs.py`, run with `BAR=15` and `BAR=5`. Outputs: `intraday_pairs_15m.txt` and `intraday_pairs_5m.txt`.
- Universe: the top 200 US names by dollar volume each January, ETFs and ETNs dropped. Polygon bars, adjusted, regular session only.
- Spread: the residual of a rolling regression of log A on log B over 18 sessions; pairs with a hedge ratio at or below zero are skipped. The z-score uses the last 7 sessions.
- Trades: enter when |z| > 1.5, exit when |z| < 0.5, held from 1 hour to 11 days.
- Pair selection: every quarter, the best 15 pairs (no stock in more than two), picked from the 300 most correlated pairs. Scores come from the prior 6 months: 50% reversion speed, 30% variance ratio, 20% Sharpe of the rule.
- Costs: net = gross - 2c, where c is the cost per leg per side.
- Shortcuts:
  - No sector map: correlation stands in for same-sector pairs.
  - Only the fastest speed is run; the video says its selection chose it 91% of the time.
  - The portfolio Sharpe is a monthly book of 15 slots, with P&L booked at exit.

| Bars | Trades | Gross bp/trade | Median | Gross w/o top 1% | Net at 2bp/leg | Net at 5bp/leg | Book Sharpe gross / 2bp / 5bp |
|---|---|---|---|---|---|---|---|
| 15m | 8,795 | +2.5 | +20.9 | -3.5 | -1.5 | -7.5 | +0.38 / -0.23 / -1.15 |
| 5m | 10,670 | +6.4 | +19.1 | +0.4 | +2.4 | -3.6 | +0.99 / +0.38 / -0.57 |

**By year (5m, gross):** positive in every year except 2017, from +1.7bp (2022) to +12.5bp (2026). Net at 5bp a leg is negative in every year except 2026 (+2.5bp).

**Concentration:**
- The edge sits in the 1% tail: with the top 1% of trades removed, the 5m average gross is +0.4bp a trade.
- The top 10 of 317 pairs make 66% of the gross P&L.
- Leaders: GOOG/GOOGL (1,778 trades at +4.8bp, a share-class pair that loses money at any real cost), AABA/BABA, MA/V, DHR/TMO, BAC/JPM.

**Verdict:**
- The direction holds: 5m bars earn about 2.5 times as much as 15m bars, as the video says (faster bars do better).
- The size does not: 6bp gross is not 17bp, the typical trade has no edge once the top 1% is removed, and the result is negative at 5bp a leg.
- Refuted at realistic costs; not adopted.
- New cache: `engine/.cache/m5y/` holds 5-minute bars for the top-200 names, 2017-2026 (1,240 ticker-years), published to the shared cache.
