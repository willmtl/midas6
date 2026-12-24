# Dated-futures basis vs perp funding conflict: does BTC move more than options charge? (List 12 #94, 2026-12-24)

Script `engine/experiments/list12_btc/basis_funding.py` (raw `basis.txt`, `basis_funding.parquet` in the working folder).

**Proxies**:
- Basis: CME basis has no free history, so the basis is the Binance coin-M current-quarter continuous future vs spot,
  annualized to the last-Friday quarterly expiry. The roll week (DTE < 7) is skipped.
- Funding: Binance USD-M BTCUSDT daily funding (sum of 8h), annualized.
- Option charge: IBIT options only exist from 2024-11, so the charge is Deribit DVOL (30d BTC implied).

**Method**:
- Each series gets a z-score against its own trailing 180 days, lagged one day.
- Basis and funding correlate 0.66, so the strict rule (opposite-sign |z| > 1) fires on only one day each.
- A conflict is instead defined as a z gap > 1.5 with opposite signs.
- Outcome: realized |log move| over 7 and 30 days, divided by the implied move (iv·√(h/365)).
- Splits: IS 2021-03..2023, OOS 2024+.

**Result (30d move / implied, median; first day of each episode)**:
| state | IS episodes | IS | OOS episodes | OOS |
|---|---|---|---|---|
| basis hot, funding cold | 15 | **0.99** | 13 | **0.52** |
| basis cold, funding hot | 11 | 0.17 | 25 | 1.14 |
| other | 36 | 0.37 | 46 | 0.85 |

- Counting all days instead of first days, "basis hot, funding cold" beats "other" in both halves (IS 0.99 vs 0.63,
  OOS 0.89 vs 0.56). Those days overlap heavily, though (21 and 25 days in 15 and 13 episodes, on 30-day windows).
- The first-day view is the honest one-event-per-dislocation count, and there each conflict state flips sign between IS and
  OOS. A 30d ATM straddle bought at DVOL breaks even near 0.80 implied (√(2/π)).
- OOS, both conflict states had a negative r30 (-13% and -9% median vs +1.4% other). That is a direction effect on 25 and
  13 episodes, not a volatility one, and it was not in IS (-2.8% / -0.3%).

**Verdict**: **Refuted**. Neither conflict direction reliably signals a move larger than options charge, once counted per
episode. Caveat: the test uses proxies (Binance basis, not CME; DVOL, not IBIT quotes). The OOS negative-r30 pattern is
logged as a lead only, with no IS support.
