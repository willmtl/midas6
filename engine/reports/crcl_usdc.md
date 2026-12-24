# CRCL x USDC supply: the 28-day lead is a 2025-26 crypto-bear filter, not a Circle signal (2026-12-24)

Script `engine/experiments/crcl_usdc.py`, full output `crcl_usdc.txt`. Follows `crcl_three.md` (rule: hold CRCL next
session while USDC supply grew over the last 28 days, else cash: +109% vs -44% hold, placebo p 0.06).

**Data.** DefiLlama USDC, USDT and total stablecoin supply (`engine/.cache/usdc_supply_*.csv`,
`stablecoin_supply_*.csv`). A row dated d is the ~00:00 UTC snapshot of d (today's row appears just after midnight
UTC), so lag 1 (rows <= t-1 decide the hold over t) is already ~20 hours stale and tradable. CRCL 2025-06-05..2026-12-22.

## Findings

1. **The "on" gain is one spell.** 11 on-spells / 11 off-spells. On compounds +112%, but +149% of it is
   2025-06-11..06-23 (the IPO run); without that spell on is -15%. Off compounds -74% (-80% without its best spell),
   driven by three long off-spells: 2025-12-31..2026-02-20 (-21%), 2026-05-12..07-23 (-53%), 2026-10-05..12-11 (-46%).
   Median spell: on +3.9%, off -7.4%; spells up 55% vs 36%. So what is left is "avoids long weak stretches" on 22 spells.
2. **Window choice is fragile.** USDC 7/14/28d win (+100/+149/+109%), 21d +16%, 42d -44%, 56d -35%, 90d -25%. 28d
   falls to -21% at lag 5. No smooth plateau.
3. **Controls are mixed.** USDT supply growth loses at every window and lag (-21% to -70%); non-USDC supply loses at
   21d+. Total supply works at 7-21d (+72% to +201%) only through its USDC part. USDC market share: no edge.
4. **CRCL's own trend is worse** (10/20/50d MA, 20/28d momentum: -53% to -19%). USDC and its 20d-MA filter agree
   60% of days; adding the MA filter to the USDC rule only lowers the result (+6% vs +109%).
5. **Lead-lag is weak.** Weekly corr CRCL vs USDC supply: same week 0.31, supply 2 weeks before 0.19, 1 week 0.09
   (81 weeks, SE ~0.11).
6. **It is not about Circle.** Since CRCL's IPO the same 28d rule beats hold on COIN (+64 pt), HOOD (+40), MSTR (+55)
   and BTC (+56): USDC contraction coincided with the 2025-26 crypto bear. Before that it fails: 2023 rule minus hold
   COIN -370 pt, MSTR -323, HOOD -63 (USDC shrank through the 2023 crypto rally). BTC bars here start 2024-12-24
   (Polygon), so BTC is only the recent window.

**Verdict: downgraded from lead to refuted as a CRCL signal.** It is a crypto-bear filter that worked in one regime
(2025-26) and failed badly in the previous one (2023); the CRCL gain sits in one IPO spell, and the window is not
robust. No paper trade.

Not tested: USDC mint/redeem flows from Circle's transparency page (daily issuance vs DefiLlama on-chain supply),
CRCL with rates (reserve income) as the driver.
