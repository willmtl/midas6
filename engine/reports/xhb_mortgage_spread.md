# XHB on mortgage rate vs 10y divergence (Freddie Mac PMMS)

**Idea:** When the 30y mortgage rate rises relative to the 10y Treasury, housing affordability is hit beyond what rates explain, so XHB should lag.

**Test:** `engine/experiments/xhb_mortgage_spread.py`, output in `xhb_mortgage_spread.txt`.
- Rates: FRED MORTGAGE30US (weekly PMMS) and DGS10.
- Signal: 4-week change in the spread, 1042 weeks from 2007.
- Entry at the next session close. Measures XHB − beta×SPY over 5 and 20 sessions.

**Result:**
- Correlation of the spread change with XHB excess at 20d: all +0.013, pre-2020 +0.057, IS −0.117, OOS −0.005.
- Top-20% widening at 20d: mean +30.6, median −22.8 bp, t 0.62; IS +37.5, OOS −44.1.
- Bottom 20% (spread narrowing): +52.8, t 1.22; OOS +3.
- "Mortgage up, 10y flat/down" (n28): median −20.8; pre-2020 +919, IS −404, OOS −134. Driven by a few events and unstable.

**Verdict:** Refuted at the ETF level; no options priced.
