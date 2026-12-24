# Does offshore BTC vol (Deribit) lead IBIT listed option pricing? (List 12 #95, 2026-12-24)

Script `engine/experiments/list12_btc/vol_lead.py`. Data: Deribit DVOL hourly (public API, cached `dvol_BTC_1h.parquet`),
IBIT 15:50 chains 2024-11-20 -> 2026-12-21 (522 sessions).

**Setup**: IBIT at-the-money implied vol at 15:50 ET is the mean of the call and put mid IVs (Black-Scholes, r=0), at the expiry
nearest 30 days and the strike nearest spot. DVOL is sampled at the last hourly bar ending at or before 15:50 ET. Tests:
(1) same-window: daily change of IBIT IV on the daily change of DVOL; (2) lead: today's DVOL change, and today's IBIT-DVOL gap,
against tomorrow's IBIT IV change. Split into first and second halves (no IS before 2024-11 exists).

**Result**:
- Levels track closely: correlation 0.98, median gap -0.7 vol points.
- Same window: beta 1.10, correlation 0.87. IBIT reprices in the same session.
- Lead: tomorrow's IBIT change on today's DVOL change has beta -0.06 and correlation -0.05 (first half -0.09, second half -0.04).
  On the biggest DVOL up days (top 20%), the next-day IBIT change has a median of -0.49 / -0.63 vol points vs -0.34 / -0.23 on
  other days. That is slight mean reversion, not a lead.
- Gap: correlation -0.26 between today's IBIT-DVOL gap and tomorrow's IBIT change. IBIT IV drifts back toward DVOL. This
  is most likely noise in a single-strike mid IV (one quote, bid/ask of 1-2 vol points) rather than a tradable mispricing. It
  is not tested net of the straddle bid/ask.

**Verdict**: **refuted**. At the 15:50 snapshot, IBIT option vol moves with Deribit in the same session (beta about 1) and shows
no next-day lag to trade. Only intraday timing (minutes) could still show a lead; that needs intraday IBIT option quotes.
