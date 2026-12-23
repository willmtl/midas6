# EWJ on US sessions when Tokyo is closed (List 7 #7, 2026-12-23)

Script `engine/experiments/ewj_tokyo_holiday.py`, raw `ewj_tokyo_holiday.txt`. Prior: `boj_ewj_session.md`.

**Setup.** A Tokyo-closed day is a US session with no Nikkei 225 bar (EODHD `N225.INDX`): 159 such sessions since 2016.
Fair value of EWJ's return that day comes from a fit on the 250 prior normal sessions (constant, SPY, FXY for the yen).
**Partial:** Nikkei futures (CME NKD / OSE) are not in our data, so fair value uses US proxies, not the index futures
the idea asked for. Divergence = actual EWJ return minus fair value.

| | IS 2016-23 (n 109) | OOS 2024+ (n 50) |
|---|---|---|
| \|divergence\| median | 33 bp | 36 bp |
| next session x -sign(div) (+ = reverts) | -3 bp, hit 48% | +7 bp, hit 54% |
| next 2 sessions | +6 bp, hit 50% | -50 bp, hit 38% |
| big half of \|div\|, next session | +11 bp (n 53) | +22 bp (n 27), t +0.3 |
| Tokyo reopen gap minus EWJ run while closed | -14 bp | +9 bp |

- **No reversion of the divergence.** IS and OOS have opposite signs, and the next-session dispersion (p10/p90 about
  ±150 bp) is 5x the median divergence. The two biggest divergences (2020-03-20, 2016-12-23, +370 bp) were followed by
  -104 and -62 bp.
- When Tokyo reopens it follows EWJ's run (corr +0.6, slope 0.36 to 0.64) with no exploitable gap left on the US side:
  EWJ already prices the closed market.
- **Options not priced:** the share effect fails. A debit spread on a 33 bp median divergence cannot cover EWJ's option spread.
- Unblocks: a Nikkei futures history (CME NKD daily/intraday) for the fair value the idea specified. Given the result,
  this is low priority.
