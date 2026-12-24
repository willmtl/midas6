# List 12 #101: NTR on the nitrogen fertilizer PPI alone (engine/experiments/ntr_ppi.py)

Side result of #57 (engine/reports/nitrogen_gas.md), tested on its own. Rule: 3-month change in log nitrogen fertilizer PPI
(FRED PCU325311325311), past-only terciles over 60 months, long NTR in the top third / short in the bottom third, entry on the
first session on or after the 20th of the month after the PPI month, hold 21 sessions. NTR bars start 2018-02.
Full table: engine/reports/ntr_ppi.txt.

| version | 2018-19 | IS 2020-23 sum (ex-top 10%) | OOS 2024+ sum (ex-top 10%) | OOS median, win |
|---|---|---|---|---|
| NTR raw | +, n 19 | +118.8 (+48.4) pt, n 40 | +46.2 (+46.3) pt, n 28 | +1.68%, 61% |
| NTR minus SPY | + | +92.5 (+41.1) | +39.0 (+38.2) | +1.75%, 61% |
| NTR minus XLB | | +93.0 (+44.1) | +12.7 (+40.6) | +1.38%, 54% |
| NTR minus MOS | | -71.2 (-42.1) | +16.0 (+13.9) | +0.55%, 50% |
| NTR minus CF | | -34.2 (-14.7) | -18.3 (-16.3) | +0.45%, 54% |
| NTR, entry on the 28th | | +96.2 (+49.0) | +54.0 (+25.1) | +1.69%, 67% |
| NTR, entry one month later | | +128.1 (+52.3) | | |
| MOS raw | | +190.0 (+38.0) | | |
| CF raw | | +153.0 (+63.8) | +64.5 (+17.9) | +1.11%, 54% |

## Verdict (2026-12-24): lead, but a sector effect, not an NTR effect
- Holds in all three periods, survives removing the top 10% of trades, survives hedging with SPY, and survives entering a week
  or a month later (so it is not a release-day timing artefact).
- It is not NTR-specific: hedged with MOS or CF it is gone (IS -71 / -34 pt). MOS and CF earn as much or more on the same signal.
  So it is fertilizer-sector momentum after the nitrogen PPI rises, and NTR is just one holder of it.
- Limits: about 7 years and one big fertilizer cycle (2021-22) inside IS; about 68 trades, one per month; stock returns only,
  no option pricing. Next: equal-weight fertilizer basket (NTR, MOS, CF) minus SPY on the same rule, then a monthly call
  spread on the basket's most liquid name priced from cached chains.

## Fertilizer basket minus SPY (2026-12-24)
Basket = equal weight NTR+MOS+CF, rebalanced daily (2018-02+); MOS+CF also from 2005, years this rule was never looked at.

| version | pre-2020 mean / median bp, n | IS 2020-23 sum (ex-top 10%) | OOS 2024+ sum (ex-top 10%) | OOS median, win |
|---|---|---|---|---|
| basket raw | +18 / +177, n 19 | +153.5 (+61.8) | +47.0 (+17.0) | -0.24%, 43% |
| basket minus SPY | +20 / +58, n 19 | +127.3 (+62.1) | +39.7 (+11.0) | +0.76%, 61% |
| basket minus SPY, entry on the 28th | +95 / +30 | +117.0 (+34.3) | +45.9 (+48.3) | +2.18%, 70% |
| basket minus SPY, one month later | +3 / +25 | +147.5 (+46.3) | +49.2 (+20.0) | +1.24%, 64% |
| MOS+CF minus SPY, 2005+ | **-10 / +7, n 141** | +144.8 (+43.9) | +39.5 (+6.1) | +0.54%, 57% |
| MOS+CF minus SPY, 2005+, one month later | **-54 / -58, n 141** | +160.6 (+49.5) | +59.8 (+26.4) | +1.29%, 61% |

### Verdict: refuted as a lasting edge
- 2005-2019, 141 monthly trades on MOS+CF minus SPY: about zero (mean -10 bp, median +7 bp; one month later -54 / -58).
  The rule only works from 2020, and those years hold the one big fertilizer cycle (2021-22 up, 2022-24 down).
- From 2020 the gain sits in the short side: after the PPI falls, the basket lags SPY by a median 1-4% (bottom-third trades);
  longs after a rise are about flat versus SPY. Without the top 10% of trades, 2024+ is small (+6 to +20 pt) except the
  entry-on-the-28th version (+48 pt), which is one choice out of several.
- So the NTR result (#101) is the 2020+ fertilizer cycle, not a repeatable signal. No options test; not adopted.

## Revised verdict (2026-12-24, after review): forward lead, regime since 2020
- Failing before 2020 does not rule it out: the fertilizer market changed in 2020-22 (gas price shocks, the Russia/Belarus
  export disruption, the PPI turning volatile), and a rule can be new to that regime. The test that counts is out of
  sample 2024+, and there NTR alone holds: +46.2 pt, +46.3 without the top 10% of trades.
- "Sector effect" is not a disqualifier: trade the sector (NTR or the NTR+MOS+CF basket), not NTR versus its peers.
- Weak points: one cycle (2021-24) carries most of it; the basket minus SPY falls to +11 pt in 2024+ without its top 10%;
  the edge sits mostly on the short side (after the PPI falls).
- Next: paper-trade forward, one trade a month from the ~20th PPI release, short side first; stop it if 12 trades
  sum negative. No options test yet.
