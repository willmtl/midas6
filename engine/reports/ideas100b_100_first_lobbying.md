# Idea 100: first-time lobbying registrants

**Verdict: REFUTED (in sample only; data ends in 2019Q1).** Idea 100: first-time lobbying registrants as a drift signal.

- Data: Senate LDA quarterly reports of $500k+ only, 2015Q1 .. 2019Q1. The full fetch (lda_fetch.sh, $100k+ band) was still in progress.
- "First time" = the first quarter a client appears with $500k+ of spend, with 2015 as a warm-up year. So it is the first *big* lobbying quarter, not the first registration.
- Event date = when the filing was posted. Clients were matched to tickers by normalized name against SEC company_tickers. Some matches are noisy (SPCX, SKHY, ATH-PA).
- Events: 167 first quarters in 2016-19, 40 with a ticker, 27 with prices.
- Control: 801 filings by already-seen listed lobbyists in the same 2016-19 quarters.
- Minus SPY, median, first-time vs existing lobbyists:
  - 20 sessions: -2.35% (hit 37%, p10 -10.2%) vs -0.46% (hit 47%).
  - 60 sessions: -1.04% (hit 48%) vs -0.94%. No difference.
  - 120 sessions: +3.88% (hit 56%, p10 -21.8%) vs -1.31%. The same +3.88% median holds with the 3 best and 3 worst removed.
- Read: a small 20-session dip with n 27, no lasting drift, and the sign flips by 120 sessions. Nothing for a long-only book: "avoid" only matters for names the stack holds.
- No out-of-sample period exists (no events from 2024+). Re-run when the LDA fetch reaches 2019-2026 and the $100k band, which would also allow a true first-registration definition.
- Variants tried: 3 horizons, plus a trimmed check at 60 and 120 sessions.

## Output

```
filings 5438, clients 532, matched to a ticker 135
first big-lobbying quarters 2016+: 167, with ticker 40; existing-lobbyist filings 2016+ with ticker 933
  first-time listed names: COR(2016-01-20), BDX(2016-01-20), ADM(2016-01-20), CMS(2016-04-20), VTRS(2016-04-20), SPCX(2016-07-20), WY(2016-10-17), DE(2017-04-19), CNC(2017-04-20), BBY(2017-04-20), GAP(2017-04-20), ACM(2017-04-20), EHTH(2017-04-20), JPM(2017-04-20), SLM(2017-04-20), WM(2017-07-18), RELX(2017-07-18), CME(2017-07-19), CRM(2017-07-19), AA(2017-07-20), SNN(2017-07-20), TEL(2017-07-20), DBD(2017-10-19), LUV(2017-10-19), FITB(2017-10-19), UBER(2017-10-20), ATH-PA(2018-01-22), ENB(2018-01-22), MU(2018-01-31), SYF(2018-04-19), SWK(2018-04-20), MGM(2018-04-20), CTSH(2018-07-20), IVZ(2018-08-01), DGX(2018-10-20), SKHY(2018-10-22), AMD(2018-10-22), AIG(2019-01-22), HUN(2019-01-22), CE(2019-04-11)
  first-time  x20 : n  27 med  -2.35% p10 -10.23% p90  +4.91% mean  -2.80% hit 37%
  existing    x20 : n 801 med  -0.46% p10  -8.01% p90  +7.05% mean  -0.35% hit 47%
  first-time  x60 : n  27 med  -1.04% p10 -13.52% p90 +11.33% mean  -1.33% hit 48%
  existing    x60 : n 801 med  -0.94% p10 -12.13% p90 +11.16% mean  -0.68% hit 46%
  first-time  x120: n  27 med  +3.88% p10 -21.76% p90 +17.21% mean  -0.92% hit 56%
  existing    x120: n 801 med  -1.31% p10 -17.16% p90 +14.56% mean  -1.39% hit 46%
  first-time x60 without the 3 best and 3 worst: med -1.04% hit 48% (n 21)
  first-time x120 without the 3 best and 3 worst: med +3.88% hit 57% (n 21)
```
