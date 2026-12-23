# List 11 #4: Treasury buybacks, strong take-up vs IEF/TLT

Script: `engine/experiments/treasury_buyback.py`; data FiscalData `buybacks_operations` (free, cached `engine/.cache/treasury/`); output `treasury_buyback.txt`, `_rows.csv`.

## Test
Nominal coupon buyback ops, 10Y+ buckets -> TLT, 5-10Y -> IEF. Cover = offered / max redeemed; strong = top third of earlier same-bucket ops (past only, >= 4 earlier). Enter op-day close, hold 1/5/10 sessions; controls = ordinary ops and all sessions.

## Result
69 ops (2024-11..2026-12), 36 strong; cover median 9.20 (strong 11.75).
- TLT strong n 30: +1d median +0.07% (57% up) vs ordinary -0.04%; +5d -0.35% vs -0.27% (all sessions -0.14%); +10d -0.13% vs -0.70%. Sums flip sign by year (2025 +, 2026 -) and with the top 10% dropped.
- IEF strong n 5 only: medians -0.20/-0.15/-0.76%; rank corr(cover, r5) -0.45 (n 13). TLT corr -0.07 (n 54).

## Verdict
Null / too few. No consistent lasting move after strong take-up; differences are a few bp and flip by year. No IS window exists (buybacks restarted 2024; the 2000-02 program ran before the ETFs and isn't in FiscalData), so nothing can be validated. Recheck after ~2028 when n is ~3x. Options not priced.
