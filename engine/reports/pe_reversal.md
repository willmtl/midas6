# When does a stock that is cheap vs its own P/E history turn up? (2026-12-25)

Scripts: `experiments/pe_reversal_fetch.py`, `experiments/pe_reversal.py` (needs `pe_zscore.py` run first). Event = first month-end with z < -1.5 on both P/E
measures, S&P 500 member: 731 events, 2013-01 to 2026-12. Triggers bought at the next close, returns minus the equal-weight members, no costs.

## Verdict: no exact moment; the low comes at the same time as for any other stock, and no trigger beats the market reliably

**Hindsight, 654 events with a full year after:** the low falls after a median of 47 sessions, middle half 6 to 160; 24% within 5 sessions, 37% within 21,
67% within 126, 19% after 189. Not-cheap stocks on the same dates: median 46, middle half 8 to 149. Further drop first: median -13%, worst tenth -40%
(not cheap -10% / -34%). 12 months later 48% beat the universe.

**Tradable triggers, excess return after 126 sessions (of 13 tested):**

| Trigger | Fires after (median) | Already above the low (mean) | Excess 126d | t | to 2019 / 2020+ |
|---|---|---|---|---|---|
| Buy at once | 0 | - | +0.1% | 0.1 | +0.1 / +0.1 |
| Close crosses above 50-day average | 21 sessions | 13% | 0.0% | 0.0 | -0.5 / +0.3 |
| **Close crosses above 200-day average** | 63 | 26% | +1.8% | 1.5 | +1.1 / +2.2 |
| **50-day crosses above 200-day** | 118 | 35% | +1.9% | 1.6 | +1.9 / +1.9 |
| New 60-day high | 46 | 24% | -1.8% | -1.3 | -2.2 / -1.6 |
| RSI(14) back above 30 | 42 | 8% | -0.5% | -0.5 | +1.2 / -1.5 |

- The two 200-day signals are the only ones positive in both halves at 126 sessions, and above the not-cheap control (+0.6%, -0.2%). t 1.5-1.6 as the best of 13 is
  not evidence; medians are +0.4% and +0.8%. The low then held for 12 months in 60% and 69% of cases (50-day: 44%).
- Early strength fades: new 60-day high 21d -1.6% (t -3.5), 50-day average turning up -1.1% (t -2.5), beating the market over 3 months -1.3% (t -2.9).
  Buying the first burst was worse than waiting.
- Market drawdown at the event makes no reliable difference.

## Limits

- t uses calendar-quarter means and ignores overlap between quarters, so it is if anything too high. Survivorship as in `pe_zscore.md`.
- Earnings-day reactions, analyst revisions and forward P/E not tested (no working EODHD key here).
