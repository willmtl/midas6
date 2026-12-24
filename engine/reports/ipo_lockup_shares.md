# IPO lockup sized by shares released: no day-180 drop, even for large releases (2026-12-23)

Script `engine/experiments/ipo_lockup_shares.py`, full output `ipo_lockup_shares.txt`. Follows `ipo_lockup.py` (day-180 proxy, no effect).

**Data.** The size of the release comes from the Polygon IPO calendar (`ipos_all.parquet`): shares_outstanding after the IPO
and max_shares_offered. Release ratio = (outstanding - offered) / offered, which is the locked shares per share of float. No 424B4 parsing was needed.
Coverage: 854 of 1,087 IPOs (79%), listed 2019-06..2026-05, US common stock, offer price >= $4 and != $10.
Ratio median 4.2x, p10 1.6x, p90 11.7x. Limits: actual lockup dates and early-release clauses were not collected, so day 180 is still the event date.
Shares offered excludes the greenshoe, and not every share outstanding is locked (some are directed or already free). The ratio is therefore an upper bound.

**Result.** Abnormal return vs IWM, ratio terciles (~210 events each), pt:

| window | large-release mean / median | IS <=2023 | OOS 2024+ | rank corr(ratio, abn) |
|---|---|---|---|---|
| day 180 [0,+5] | +1.67 / +1.47 | +2.37 | +0.64 (median -1.29) | +0.01 |
| day 180 [0,+20] | -4.03 / -2.99 | +0.82 | -11.09 (trim5 -11.51) | -0.06 |
| placebo day 210 [0,+20] | -2.22 / -4.58 | -1.26 | -3.73 | -0.08 |
| placebo day 150 [0,+5] | -1.24 / -1.47 | -1.38 | -1.05 (median +0.30) | n/a |

- The large-release tercile does not drop in the 5 sessions after day 180: it rises in IS, and the OOS median is only -1.3.
- The 20-session OOS drop (-11) does not appear in IS (+0.8). It also matches the placebo days, where big-insider-stake names drift down at day 210 as well, so it is a young-IPO drift, not the lockup.
- The ratio does not rank returns at any window (|rank corr| <= 0.13).
- Side note: day 150 [0,+5] is down in every tercile in both halves (median -1.6 to -4.3, 59-70% down). This may be early lockup releases tied to the first earnings report. The prior ipo_lockup.py placebo also showed this. It is worth a separate test with real lockup dates.

**Verdict: refuted.** The share effect fails IS/OOS consistency, so no ThetaData put-spread pricing was run, per the rule.
To do it properly would need real lockup expiry dates and early-release terms. These come from the 424B4 "Shares eligible for future sale" section (EDGAR full-text, per filing) or a paid lockup calendar.
