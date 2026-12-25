# Sharpe-3 round 47: crypto funding carry as a mix sleeve: refuted (2026-12-25)

Idea: the delta-neutral basis trade (long Binance spot, short USDT perpetual, earn the 8h funding) is nearly uncorrelated with
equities, so a small sleeve should lift the turbulence-gated four-signal portfolio + .5 earnings yield
(reference, corrected for the `core_candle` calendar bug: IS 3.17 / OOS 2.82 / no-10-best 2.41).
Log 107 tested the same carry on the live stack only. Script `backend/sharpe3_round47.py` (carry code from
`swing_wheel/stack_crypto_carry.py`): daily P&L = (funding + spot return - perp return) / 1.3 capital, weekend P&L compounded
into the next session, minus T-bill (BIL), so no cash artefact. Sleeve scaled to 10% IS vol; weight picked on IS.

| series | IS | OOS | OOS no-10-best |
|---|---|---|---|
| BTC+ETH carry minus T-bill, alone | 6.55 | 1.87 | 1.17 |
| mix, IS-picked w 2 | | 3.34 | ~2.96 |

Correlation with the mix -0.04. By year (carry alone): 2020 6.8, 2021 10.0, 2022 0.7, 2023 1.9, 2024 5.4, 2025 -0.6, 2026 -2.2.

Why the 3.34 is not real:
- Size: raw carry vol is 2.0%/yr IS and 0.6% OOS (OOS mean +1.2%/yr over T-bill). w .5 / 1 / 2 need 2.5x / 5x / 10x notional
  per unit of mix capital; the gain is leverage on a tiny spread.
- Decay: from 2025 the carry is negative after T-bill. At the OOS vol scale the 2025+ mix falls below reference
  (reference 3.48; w .5 3.11, w 1 2.65, w 2 1.75).
- Financing: at T-bill + 1% for the carry capital, w 1 gives OOS 2.83 / 2.41 and w 2 gives 2.74 / 2.31, i.e. no gain.
- The IS weight is picked on the 2020-21 funding boom (IS Sharpe 6.55), which has not come back.

Verdict: refuted as a Sharpe-3 route. The edge was a 2020-21 and 2024 bull-market funding premium; it is gone after
T-bill and any realistic financing spread, and the mix gain needs 5-10x leverage.
