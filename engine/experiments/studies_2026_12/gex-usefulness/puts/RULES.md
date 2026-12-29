# Low-gamma warning for selling puts: rules fixed before the first run (2026-12-28)

- Data: SPY and QQQ end-of-day chains with bid/ask, May 2012 to Dec 2025; SqueezeMetrics S&P 500 GEX; VIX closes.
- Trade: each trading day sell one cash-secured put at the bid, $0.65 commission, hold to expiry, settle at intrinsic on the close.
  Grid from the wheel spec: 10, 16, 30 delta (nearest, within 40% of target); about 7, 30, 45 days (nearest expiry within 5-9, 25-35, 40-50).
- Quotes dropped if the bid is 0 or the spread exceeds the larger of $0.10 and 25% of the mid.
- Return unit: profit / strike (cash set aside). No interest on cash.
- Warning: previous day's GEX/price^2 percentile (trailing 252 days) below 1/3. Same definition as the condor test.
- Primary: SPY, 16 delta, 7 days. The other 17 cells are supporting evidence.
- The warning works if skipped trades earn less than kept ones (circular-shift p < 0.05), AND the kept trades have a better
  average, AND the skipped trades lose money (if they are still profitable, skipping gives up income).
- VIX check: share of VIX > 25 (previous day) trades the warning would skip, and what those trades earned; the four VIX x gamma groups;
  the same on the VIX study's own weekly QQQ trades.
- Not modelled: assignment into shares and the covered-call half of the wheel.
