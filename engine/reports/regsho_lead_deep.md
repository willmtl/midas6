# Reg SHO short lead, deeper look: wider event set, holding period, IWM hedge, borrow fee (2026-12-24)

Follow-up on the leads in `regsho_short_borrow.md` and `regsho_iv_rank.md`. The lead was breakout joiners >= $10, optionable and shortable at IB: plain 20-session short, median +4.4%, n 53.

## Setup
- Events: every Nasdaq threshold-list joiner, 2019-09 to 2026-11 (first day on the list after 10 sessions off):
  - price >= $2 and 20-day dollar volume >= $1M;
  - 40 sessions of clean bars;
  - shortable at IB on entry.
  - That gives 944 events. Flagged: 20-session-high breakout within 5 sessions.
- Mechanics as `regsho_short_borrow`: short at the next open, cover at the close h sessions later, split-adjusted, real IBKR borrow accrued /360, 20 bp a side.
- Hedged = plus a long IWM position of the same notional. IS <= 2023, OOS 2024+.
- Scripts:
  - `engine/experiments/regsho_lead_deep.py` (output `regsho_lead_deep.txt`, `_rows.csv`);
  - `engine/experiments/regsho_fee_split.py` (`regsho_fee_split.txt`).

## Results
**1. The n 53 lead does not hold on the wider set.**
- Breakout joiners >= $10 without the optionable filter (n 307): median +0.7%, IS -1.2%, OOS +4.8%.
- Non-breakout joiners: about 0.
- By year it is positive only in 2022 and 2025-26 (2020 -3.2, 2023 -1.8). It is a 2024+ regime, not a stable edge.

**2. Holding period and hedge do not fix it.**
- 5/10/20/40 sessions are all near 0 in IS.
- The IWM hedge adds about +0.4 pt.

**3. Squeeze flag (IB shares available fell >= 50% in the 5 sessions before entry):**
- IS: the flagged events are worse (median -2.3%, win 25%, n 28).
- OOS: the flagged events are better (+5.2%).
- Not a consistent filter.

**4. Entry borrow fee sorts it, monotonically, in both halves.** This is the new lead.

Medians after paying the fee. ex5 = mean with the top 5% removed.

| Set (shortable, 20 sessions, IWM-hedged) | n | median | ex5 | IS median / ex5 (n) | OOS median / ex5 (n) | worst |
|---|---|---|---|---|---|---|
| >= $10 all joiners, fee >= 10% | 297 | +1.7 | +2.1 | +1.0 / -0.7 (114) | +3.6 / +4.1 (183) | -93 |
| >= $10 all joiners, fee >= 25% | 161 | +3.8 | +3.0 | +0.9 / +0.1 (58) | +7.4 / +5.3 (103) | -93 |
| >= $10 all joiners, fee >= 50% | 106 | +6.0 | +4.3 | +1.4 / -0.3 (42) | +8.6 / +7.5 (64) | -93 |
| >= $10 all joiners, fee >= 100% | 63 | +11.0 | +7.8 | +6.3 / +5.5 (17) | +11.4 / +8.7 (46) | -93 |
| >= $10 breakout, fee >= 100% | 46 | +12.0 | +9.9 | +6.9 / +4.2 (10) | +12.5 / +11.3 (36) | -93 |
| >= $2 all joiners, fee >= 100% | 188 | +7.1 | +0.4 | +3.0 / -2.1 (55) | +7.7 / +1.9 (133) | -173 |

- Joiners >= $10 with a fee >= 100% are positive in both halves, by median and by ex5, even after paying that fee.
  - Plain, without the hedge: IS +4.8 / OOS +9.9.
- Below $10 the right tail of squeezes eats it: ex5 is near 0, worst -173%.
- By year, fee >= 50%, >= $10: 2019 -7.9 (n 1), 2020 -6.8 (n 4), 2021 +10.8, 2022 -4.8, 2023 +1.0, 2024 +1.5, 2025 +13.1, 2026 +16.1.
  - Most of the gain is 2025-26; IS is small (n 17 at fee >= 100%).

## Verdict
- The original lead (breakout, optionable >= $10) is refuted on the wider set: n 307, IS -1.2%.
- New lead: Reg SHO joiners >= $10 with an IBKR borrow fee >= 100% at entry, shorted 20 sessions and IWM-hedged.
  - Median +11%, ex-top5% +7.8%, positive in IS and OOS.
  - Why it might work: the market prices the overvaluation into the fee, but not all of it.
- Caveats before trading:
  - The threshold was picked after seeing the results (though the fee buckets rise monotonically).
  - IS n is only 17.
  - Most years with weight are 2025-26.
  - Worst -93% per position, so position size must be small (for example 2-3% of the book per name, which caps a single blow-up near -3%).
  - The fee can jump while the position is held; it is paid here, but a recall (forced buy-in) is not modelled.
- Next step: paper trade, using the live IBKR fee and availability at entry.
