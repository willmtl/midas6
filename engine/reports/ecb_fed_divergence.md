# FXE after divergent ECB vs Fed rate-path surprises (List 12 #72, 2026-12-24)

Script `engine/experiments/ecb_fed_divergence.py`, raw `ecb_fed_divergence.txt`. Data: EODHD calendar ECB and Fed decision days
2019-2026; US 2y yield EODHD `US2Y.GBOND`; euro-area AAA 2y from the ECB data API (YC dataflow); FXE daily bars.

**Signal**: window = close before the decision to the close of the day after. Divergence = ΔUS2y − ΔEA2y (bp). Residual = the
divergence minus its IS fit on FXE's move in the same window (the part the currency has not already priced). Rule: short FXE when
the divergence is positive (USD rate path up vs EUR), long when negative; hold 5 / 10 sessions after the window.

**Result** (127 decisions: 63 ECB, 64 FOMC; rank corr(divergence, same-window FXE) −0.47, so the euro reacts at once):
- IS 2019-23: divergence f5 sum −9.68, without the top 10% −15.0. Residual f10 +8.32 but −0.06 without the top 10%.
- OOS 2024+: divergence f5 +2.21 but −0.07 without the top 10%; f10 −4.13.
- **Verdict: refuted**: signs flip between horizons and halves, and every positive cell rests on its top 10%. FXE spreads not priced.
- Unblock/next: none needed.
