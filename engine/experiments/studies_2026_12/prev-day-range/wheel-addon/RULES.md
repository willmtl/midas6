# Previous-day range rules on the live QQQ wheel: fixed before the first run (Dec 29, 2026)
- Engine: `wheel()` from Midas6 main (894eb2d), called with the live settings (0.20 put, 0.50 call, 7 days, roll, earnings block, mid fills, expiry-day resale).
- Quotes: free QQQ end-of-day chains, Mar 2020 to Dec 12, 2025. First check: match the saved wheel equity (backend/_wheel_equity.csv).
- State of day d: close below / above / inside the high-low range of day d-1. The order fills the next session, or at the expiry close.
- 13 variants below. Tune 2020-03..2022, held back 2023..2025-12.
- Worth adding only if CAGR AND Sharpe beat the plain wheel in BOTH periods, and at most 5% of time-shifted copies do as well in held-back Sharpe.
