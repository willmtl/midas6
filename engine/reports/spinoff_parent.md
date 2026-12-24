# Parent after a spin-off: does the first post-separation move continue? (List 7 #6, 2026-12-23)

Script `engine/experiments/spinoff_parent.py`, raw `spinoff_parent.txt`. Prior: `engine/experiments/spinoff.py` (child drift).

**Setup.** Hand list of 32 large US spin-offs 2020-2025 whose parents have listed options. Day 0 = ex-date, found as
the parent's most negative open gap vs prior close within 30 sessions of the child's first bar. The child's first bar is
often when-issued trading: a first run that used it put the ex-date drop inside the forward windows, so it was invalid.
Skipped: T/WBD and IAC/ANGI (child ticker history reused before 2020) and NCR/NATL (no gap found).
First move m0 = parent day-0 open→close minus SPY. Continuation = parent day-0 close → +5/+10/+20 sessions, excess of
SPY, signed by m0. n = 29 (RTX/CARR and RTX/OTIS are the same event, counted twice).

| window | IS 2020-23 (n 23) signed median / continue | OOS 2024+ (n 6) | all, best 2 dropped |
|---|---|---|---|
| +5 | -0.65% / 39% | -1.26% / 17% | -1.00% |
| +10 | +0.75% / 57% | +1.54% / 67% | +0.50% |
| +20 | +1.34% / 52% | +2.74% / 67% | +0.34% |

- **No continuation.** In the first week the first move mostly reverses (34% continue overall). At 10 and 20 days the
  result is a coin flip, and the OOS median turns negative (-2 to -3%) once the best 2 events are dropped
  (GEV +21.8%, RXO +12.8%).
- The raw parent drift after the spin is a small positive median excess (+0.75 to +1.3% over 10/20 days) with tails both
  ways. That is too small for a debit spread.
- **Options not priced:** the share effect fails both the IS and OOS gates. OCC deliverables were not needed. Adjusted
  series (parent + child) exist from the ex-date; the standard parent-only series are the ones to use if this is ever revisited.
- Unblocks / next: nothing worth doing; n is capped by the number of large spin-offs (about 5 a year).
