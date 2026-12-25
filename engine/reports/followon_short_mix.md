# Underwritten follow-on offering short as a Sharpe-3 mix sleeve: refuted (2026-12-25)

Idea: sibling of the at-the-market offering short (round 44, the only sleeve that lifts the mix): short larger names (open >= $10,
20-day median dollar volume >= $1M) after an 8-K containing "underwritten public offering of common stock" (EDGAR full-text search,
2019-10..2026-11, first per ticker per 90 days). Mechanics as `high_fee_short.py` (EVENTS=followon): short at the first open after
the filing, 20 sessions, real IBorrowDesk fee daily, 25 bp a side, raw and SPY-hedged; mix by `SETS=followon sharpe3_round44b.py`.
539 filings, 158 traded (names without IBorrowDesk rows or with price gaps dropped). Full output: `followon_short_mix.txt`.

| version | event median | win | sleeve Sharpe IS / OOS | IS-picked mix IS / OOS / no-10-best |
|---|---|---|---|---|
| raw short | -0.37% | 49% | 0.03 / -0.48 | w .3: 3.21 / 2.76 / 2.35 |
| SPY-hedged | +0.34% | 52% | 0.33 / -0.40 | w .2: 3.18 / 2.76 / 2.35 |

Reference (corrected): 3.17 / 2.82 / 2.41.

Verdict: refuted. The pricing 8-K comes after the deal has priced, so the offering discount is already in the entry open; on >= $10
names there is no post-offering drift to short. The at-the-market short's edge is specific to small, continuously diluting issuers.
