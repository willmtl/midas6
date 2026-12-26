# Deribit 25-delta risk reversal -> IBIT bull call vs bear put debit spread (12-25 #96)

Script: `engine/experiments/ideas100b/n96_deribit_rr.py` (harness `mixh.py` + `xh.py`, option helpers `_lib.py`); raw output `ideas100b_96_deribit_risk_reversal.txt`.
Baseline (main strategy): 67.3% CAGR / 2.97 Sharpe / -12.5% DD; OOS 2024+ 55.3% / 2.80. Not tested as an overlay (the spreads lose).

Data: Deribit BTC option trades, 08-09 UTC only, from 2024-11-21 (`deribit/options_trades`), so everything is out of sample: trailing 60-day
rank terciles, halves H1 to 2025-11 / H2 2025-12+. IBIT options from `chain_1550` (15:50 quotes), Fridays.

| # | idea | verdict | key numbers |
|---|---|---|---|
| 12-25 #96 | risk reversal extremes pick the IBIT spread (calls rich -> bull call, puts rich -> bear put) | REFUTED | RR (20-40 day, 25-delta call IV minus put IV) median -3.2 vol pts, 494 days. BTC next 20d by tercile: H1 puts-rich -0.71%, middle -2.39%, calls-rich +0.36%; H2 -0.38%, -5.67%, -0.93% (no stable order). 92 Fridays with both spreads: H1 the better spread is the bear put in *every* tercile, so the rule = always bear put: H1 median -45.0% (mean +2.4%, ex best 3 -9.5%), H2 test median -84.4% (mean +4.4%, ex best 3 -8.2%). Always bull call: median -100% both halves |

## Notes
- The RR does not separate good from bad weeks for BTC or for the spreads. The "rule" reduces to a bear put every week, which only
  reflects BTC falling in 2025-26, and even that has a median loss of most of the debit.
- Calls-rich weeks (top tercile) had the best bear put H2 median (-8.8%, n 21), the opposite of the idea.

## Method
- Each Deribit print: Black-Scholes delta from its IV and index price (rate 0). RR of day D = amount-weighted IV of calls with delta
  0.15-0.35 minus puts with delta -0.35..-0.15, 20-40 days to expiry. Known before the US close of D.
- Spreads on Fridays: expiry nearest 30 days (21-45), buy the 0.50-delta leg at the ask, sell the 0.25-delta leg at the bid (strikes by
  delta from the 15:50 quotes), held to expiry at intrinsic on the expiry close; return on the debit.
- Rule: per tercile pick the spread with the better H1 median, test on H2.
