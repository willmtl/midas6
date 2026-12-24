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
