# Buyback authorization size: day-after open-to-close drift, a paper-trade lead (2026-12-24)

Last untested buyback angle (hook follow-up to `buyback_followthrough.md`). Code `engine/experiments/buyback_authsize.py`
(fetch + parse + multi-day tests) and `buyback_authsize_lag.py` (entry timing, open-to-close, robustness). Raw
`buyback_authsize.txt`, `buyback_authsize_lag.txt`, rows `buyback_authsize_rows.csv`.

Data: EDGAR full-text search, 4 new-program phrases ("new share/stock repurchase program/authorization"), 8-K body or EX-99
press release, 2016-10..2026-09: 2,393 filings, 1,932 with a dollar amount (largest "$X million/billion" in a sentence that
mentions repurchase plus authorize/approve/program), 1,325 with a point-in-time market cap (buyback panel row before the filing),
one per ticker per 90 days. Size = authorization / market cap; median 6.8%. Prices: Polygon grouped days (opens and closes).

## Multi-day drift after the reaction: none
- Close of the filing session to +5/+21/+63: big authorizations look strong (5 sessions, 5-10%: IS +1.46% t 2.8, OOS +1.05% t 2.9),
  but it is all the first session (most filings come after the close): close-to-close on that session +1.1..+1.7%, OOS t 4.4.
- Entry at the next close, hold 5/21: every bucket about 0 or negative (OOS >= 10%: -0.15% at 5, medians negative at 21).
- The activist_13d book per bucket: no cell beats SPY 2021+ (Sharpe 0.75).

## Day-after open to close: the lead
Most of the first-session move is the overnight gap (OOS >= 10%: +1.17% mean). But the stock keeps rising from the open to the close
of that session, and only for big authorizations (excess vs SPY):

| | IS 2016-2020 | OOS 2021-2026 |
|---|---|---|
| size >= 10% | n 99, mean +0.33%, med +0.42% | n 312, mean +0.63%, med +0.28%, t 3.0 |
| size 5-10% | n 110, mean +0.63%, med +0.54%, t 2.2 | n 321, mean +0.48%, med +0.43%, t 2.2 |
| size < 5% (control) | n 134, mean +0.04%, med +0.19% | n 317, mean +0.04%, med +0.08% |

- The control: small authorizations announced the same way (often with earnings too) show no drift. Big beats small in every
  overnight-gap bucket (gap < -2%: +1.16% vs +0.47%; -2..+0.5%: +0.46 vs +0.12; +0.5..+3%: +0.35 vs -0.05; > +3%: +0.66 vs -0.33).
- Size >= 5%, net of 10 bp: IS mean +0.39% med +0.35% trimmed 5%/5% +0.43% (n 209); OOS mean +0.45% med +0.21% trimmed +0.36% t 3.0
  (n 633). Positive median in 10 of 11 years (2020 -0.33%); weak 2024 (med +0.04%) and 2025 (+0.15%), 2026 +0.67%.
- By market cap: under $1B is noise (IS med -0.54%, OOS -0.14%, hit 35-49%). $1-5B: IS med +0.92% (n 82), OOS +0.50% (n 223).
  Over $5B: IS +0.34% (n 96), OOS +0.30% (n 264). All sizes at 20/30 bp: OOS median +0.11% / +0.01%; that's why the rule drops small caps.
- No look-ahead: everything used (8-K text, stale market cap) is public before the open traded. Filings accepted after 17:30
  carry the next day's date, which only delays some trades by a day.

## Candidate rule (paper trade first)
New-program 8-K, authorization >= 5% of market cap, market cap >= $1B: buy at the next session's open (market-on-open), sell at
its close (market-on-close), optionally short the same dollars of SPY over the same hours. About 80 trades a year since 2021,
one day each. Expected about +0.4-0.6% median per trade gross on the $1B+ set.
Risks: tail-dependent in 2024-25, possible overlap with generic post-earnings intraday continuation (the small-authorization
control argues against it), real open fills vs the official open print, and parse errors on the dollar amount (the rows CSV has
the text-derived amounts; spot-check before trading).
Next: live/paper-trade log by scanning EDGAR 8-Ks each morning before the open; check fills against the official open.

## Iteration 2 (user: "make these trades better"; 20-session hold in bull markets; options; stack overlay)
- 20-session hold by SPY regime (`buyback_authsize_regime.py`, raw `buyback_authsize_regime.txt`): refuted. OOS 2021+, entry next
  open, SPY above its 200-day average: size >= 5% / $1B+ excess med -0.60% (n 368), the < 5% control -0.16%; bear-regime
  numbers are positive but the control is too and in-sample disagrees. No bull-market pickup.
- Intraday path (`buyback_authsize_intraday.py`, Polygon 5-minute bars, raw `buyback_authsize_intraday.txt`, 633 events):
  the drift starts in the opening auction/first 15 minutes. Entry at 09:45 instead of the open: OOS med +0.37% -> +0.01%.
  Stops 1/2/3% cut the median (OOS 2%: -0.38%). Early exit (09:40) keeps OOS med +0.27% with sd 2.1% vs 3.5%, but in-sample
  early exits are ~0 (med +0.00%) while the full day is +0.56%: keep the close exit. Rule = market-on-open, market-on-close.
- Overlay on the live stack (`buyback_authsize_overlay.py`, raw `buyback_authsize_overlay.txt`; stack "A+3D take 4x, wait"
  2020-03..2026-12, 44.9% / 2.36 / -11.0%): SPY-hedged, 10 bp, w = share of stack equity per trade day (372 trade days,
  correlation with the stack -0.13).
  | w | CAGR | Sharpe | DD | 2020-23 Sharpe | 2024+ Sharpe |
  |---|---|---|---|---|---|
  | 0 (stack) | 44.9% | 2.36 | -11.0% | 2.53 | 2.17 |
  | 0.10 | 48.1% | 2.49 | -11.1% | 2.64 | 2.31 |
  | 0.25 | 52.9% | 2.59 | -11.2% | 2.71 | 2.45 |
  | 0.50 | 60.8% | 2.56 | -13.1% | 2.61 | 2.50 |
  | 1.00 | 76.3% | 2.23 | -20.5% | 2.16 | 2.31 |
  At 20 bp, w 0.25: 50.8% / 2.51. Tail check (no-average rule), w 0.25: without the best 5/10/20 trade days Sharpe 2.48 / 2.39 /
  2.27, so the gain over the stack rests on about 10-20 of 372 days; trade-day P&L median +0.34%, quartiles -1.2% / +1.7%.

## Iteration 3: filters (earnings, market cap, size)

Raw: `buyback_authsize_earn.txt`, `buyback_authsize_overlay.txt`. Trade unchanged: buy next-session open, sell close, short SPY, 10 bp.

**Earnings timing** (EODHD report date within 3 days of the filing):

| | n | mean | median | t | mean without top 5% |
|---|---|---|---|---|---|
| IS with earnings | 113 | +0.53% | +0.89% | 1.8 | +0.23% |
| IS standalone | 59 | +0.32% | +0.23% | | +0.19% |
| OOS with earnings | 316 | +0.66% | +0.50% | 3.1 | +0.16% |
| OOS standalone | 135 | +0.29% | +0.32% | 1.4 | +0.00% |

Control: every $1B+ earnings reaction session, open to close vs SPY: median -0.08% IS (n 18,355), -0.13% OOS (n 32,122).
So the buyback edge is not generic post-earnings drift. But as a stack overlay (w 0.25) the earnings-only subset gives
Sharpe 2.57 vs 2.59 for all events: fewer trade days cancel the higher per-trade edge. **Not a useful filter.**

**Market cap** (the one filter that helps):

| | IS median | IS 5%-trimmed mean | OOS median | OOS 5%-trimmed mean | overlay w 0.25 | without best 10 days |
|---|---|---|---|---|---|---|
| $1-5B (n 305) | +0.82% | +0.72% | +0.40% | +0.64% | 54.0% / Sharpe 2.64 | 2.43 |
| > $5B (n 360) | +0.24% | +0.36% | +0.20% | +0.27% | 46.5% / 2.38 | 2.25 |
| all $1B+ | | | | | 52.9% / 2.59 | 2.39 |

The $1-5B tier earns about 2x per trade in both halves. Over $5B it barely adds to the stack (2.38 vs 2.36).
Rule update: **trade $1-5B names only** (or size > $5B at half weight).

**Authorization size**: >= 10% of market cap vs 5-10%: same OOS median (+0.34%), overlay 2.55 vs 2.45. Bigger is
slightly better, not enough to cut the 5-10% bucket.

## Iteration 4: enter in extended hours right after the 8-K is accepted (the big improvement)

Script `engine/experiments/buyback_authsize_ext.py`, raw `buyback_authsize_ext.txt`, rows `buyback_authsize_ext_rows.csv`.
Acceptance time = EDGAR ACCEPTANCE-DATETIME; Polygon 5-minute bars with pre/post market (`bars5m_ext/`). Entry = open of
the first bar starting >= acceptance + 5 min; exit = close of the usual trade session (session after the filing session);
excess vs SPY over the same window. Cost 40 bp for extended-hours entries, 10 bp for the 09:30 open.

Acceptance windows (665 events): post-market 323, pre-market 291, regular 44, after 20:00 7.
Same events (pre + post filings with an extended-hours bar within 30 min of acceptance, n 344):

| | entry | n | net median | 5%-trimmed mean | worst 5% |
|---|---|---|---|---|---|
| IS <=2020 | acceptance + 5 min | 76 | +1.50% | +2.04% | -5.1% |
| IS <=2020 | next 09:30 open | 76 | +1.06% | +1.01% | -5.0% |
| OOS 2021+ | acceptance + 5 min | 268 | **+1.12%** | +1.09% | -9.1% |
| OOS 2021+ | acceptance + 30 min | 221 | +0.78% | +1.13% | -8.4% |
| OOS 2021+ | next 09:30 open | 268 | +0.43% | +0.42% | -5.6% |

- Median move already done at entry +0.62% OOS; move by the next open +2.54%. The 8-K is still early.
- By year (net median, extended-hours entry): positive 9 of 10 years (2020 -1.7%); beats the open entry 8 of 10.
- Liquidity: the entry bar trades a median $64k (25% under $17k). The edge holds in bars >= $100k (OOS net median +0.98%,
  n 114), so it isn't a thin-bar artifact, but size per trade must stay small (limit orders, a few $10k).
- Fill caveat: the bar open is a trade print, not our ask. 40 bp assumes a wide extended-hours spread; still unmeasured.
- Needs automation: parse the 8-K amount within ~5 minutes of acceptance (EDGAR feed + the same regex), market cap from the panel.

Verdict: **lead upgraded.** About 45 trades/yr at ~+1.1% net median vs ~85/yr at +0.4% from the open. Next step: paper log
of live extended-hours quotes (bid/ask at acceptance + 5 min) to measure the real cost.

## Iteration 5: at-the-money calls instead of stock (refuted)

Script `engine/experiments/buyback_authsize_options.py`, raw `buyback_authsize_options.txt`. 539 of 678 events had a
ThetaData 5-minute chain. Buy the at-the-money call (put-call parity strike) of the first Friday >= 4 days out at the
09:35 ask, sell at the 15:50 bid.

| | n | call ask-to-bid median | call mid-to-mid median | bid-ask spread / premium, median | stock open-to-close median |
|---|---|---|---|---|---|
| IS <=2020 | 151 | -21.4% | +11.1% | 35% | +0.56% |
| OOS 2021+ | 388 | -37.2% | -0.0% | 50% | +0.49% |

The spread on these mid-cap weeklies is far bigger than the ~0.5% move. Even at mid it's flat OOS (theta plus
the 09:30-09:35 move we miss). Calls don't scale the trade; stock (extended-hours entry) stays the form.
