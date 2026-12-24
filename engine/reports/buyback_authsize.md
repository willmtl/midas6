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
