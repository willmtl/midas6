# Three untested short-option follow-ups (2026-12-24)

Scripts: `engine/experiments/short_leg_carry.py` (ideas 1, 2), `engine/experiments/intraday_short_cond.py` (idea 3).
Raw outputs: `short_leg_carry.txt`, `short_leg_carry_summary.txt`, `intraday_short_cond.txt`,
`intraday_short_cond_summary.txt`, `intraday_short_cond_detail.txt`. Cached ThetaData 5-minute NBBO only, no new fetch.
Costs: sell at bid, buy at ask, $0.65 a contract each side. Halves: in-sample 2020-23, out-of-sample 2024+.

## Bias found and fixed
`intraday.frame` drops a strike once either right has bid 0. At the closing mark that hides the leg that went
worthless on big-move days, so those (losing) trades silently disappeared: the SPY short straddle first showed a
fake Sharpe 5-6. Fixed with `quotes()` (raw chain, bid 0 kept) + `close_px()` (intrinsic when unquoted).
`qqq_overnight_condor.py` has the same bias (`price()` returns None on KeyError); it only flattered that study,
so its refuted verdict stands. 0DTE studies that settle at intrinsic are unaffected.

## 1. Overnight with fewer legs (single short call / put, straddle, strangle; SPY 1,706 nights, QQQ 1,194)
Refuted as an option edge.
- Only unhedged SPY short puts are positive in both halves; best put .25, 15:55 -> 10:00: +1.2 bp, t 1.9,
  Sharpe 0.7, worst -312 bp. Delta-hedged it is ~0 or negative: the gain is long-delta market drift, not premium.
- Short calls negative. SPY short straddle overnight: executable -1.1 bp, mid +1.2 bp (spread eats it).
  QQQ worse (straddle 15:55 -> 15:55 executable -6.7 bp).
- SPX overnight not tested: no cached SPXW multi-day chains.

## 2. Buying instead of selling intraday (straddle 09:45 -> 15:55)
Refuted, both sides lose after costs.
- SPY long straddle -4.5 bp (t -3.8), hedged -4.7; QQQ -7.0 (t -4.4).
- SPY short straddle intraday: executable -1.7, mid +1.4.

## 3. New intraday conditions (0DTE, entries 11:00 / 12:30 / 14:00, held to the close, no stops; SPY, QQQ, SPXW)
Conditions: morning realized/implied vol, morning trend, opening-range break, VIX bucket, daily ADX, calm.
Structures: condor .20/.05, iron fly .50/.10, put spread, call spread, trend spread, fade spread.
- All days, closing at the 15:55 quotes (executable): negative for every structure and entry. Positive all-days
  rows are only "settle" (held to expiry, no closing spread); SPY 14:00 iron fly settle +5.0% of risk, t 3.8,
  but in-sample +0.1 vs out-of-sample +9.6 (2024+ only) and executable negative every year. Holding SPY to
  expiry also carries the after-hours assignment risk. SPXW (cash-settled, the realistic hold) all-days settle
  rows are weak (best +0.6%, t 0.9).
- Multiple testing: 1,476 rows (non-mid). t >= 3: 16; t <= -3: 107. Conditions mostly find losers.
- The one cluster: VIX > 30 at 12:30-14:00 (SPXW trend spread 12:30 settle +7.1%, t 5.4, n 56, executable
  +6.2%, t 4.2; SPY put spread 12:30 settle +5.8%, t 5.2, n 93; QQQ condor/put spread similar).
  But VIX > 30 days are ~80% 2020 + 2022 (SPY: 47 + 27 of 93); out-of-sample has ~16 days. Iron fly under
  VIX > 30 flips (in-sample +22.8, out-of-sample -9.6). Tails: worst -42 to -100% of risk.
- Verdict: no tradable rule. VIX > 30 midday short premium on SPXW is a lead only, regime-concentrated; would
  need many more high-VIX days (paper-trade next time VIX > 30) before any money.
