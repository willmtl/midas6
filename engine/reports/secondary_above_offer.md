# Secondary offerings that trade above the offer price

**Idea:** After a follow-on offering, a stock that holds above the offer price on the first two sessions has strong demand, so buy it (or buy calls).

**Test:** `engine/experiments/secondary_above_offer.py`, output in `secondary_above_offer.txt`.
- Source: EDGAR full-text search for 8-K EX-99 press releases matching `"announces pricing" "public offering" "common stock"`, 2017-01 to 2026-11. The offer price is parsed from the release text.
- One month (2023-08) returned HTTP 500 on every retry and is missing.
- Sample funnel:
  - 2466 hits.
  - 1550 dropped as illiquid (offer < $10 or 20d median dollar volume < $20M).
  - 36 dropped with no bars; 73 with no price parsed; 14 with the price outside 0.6-1.2× the prior close.
  - **218 usable deals left** (median discount −3.4%).
- Day definitions: s1 is the first session after the filing date and s2 the next one.
  - Held: both s1 and s2 close above the offer (61% of deals).
  - Broke: both close below (26%).
- Return: excess vs beta×SPY from the s2 close, in bp.

**Result:**

| group | n | mean | median | t | IS 2020-23 mean/median | OOS 2024+ mean/median |
|---|---|---|---|---|---|---|
| held, +5 | 134 | −14 | +30 | −0.19 | −22 / −13 | +33 / +101 |
| held, +20 | 134 | +6 | −72 | +0.05 | +55 / +170 | +11 / −130 |
| broke, +5 | 56 | −4 | +3 | −0.05 | | |

- The held-minus-broke spread, paired by month (+20 sessions), averages +442 bp, but t is only 1.07 with n 27.
- The biggest +20 moves are single biotech names (KURA, TNDM, AXTI, NOVA, VCYT ±1700-4900 bp).
- Some deals appear twice (duplicate press releases on different filing dates, e.g. KURA 2020-12); this is minor.

**Verdict:** refuted at the share level.
- "Held above the offer" carries no forward drift: the +20 median is negative and the IS and OOS signs disagree. The held-minus-broke spread is noisy and driven by its biggest moves.
- No options priced.
