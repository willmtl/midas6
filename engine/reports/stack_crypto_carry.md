# Crypto funding carry (2026-12-23, Sharpe-4 goal)

Script `engine/experiments/swing_wheel/stack_crypto_carry.py`, raw `stack_crypto_carry.txt`, data Binance public API cached in
`engine/.cache/crypto/`. Long spot + short USDT perp, earns 8h funding; daily P&L = funding + spot ret - perp ret, on capital 1.3.

| stream | all CAGR / Sharpe / DD | OOS 2024+ | excess of T-bill: all / OOS Sharpe |
|---|---|---|---|
| BTC carry always on | 8.6 / 6.50 / -1.8 | 5.5 / 9.39 | 4.10 / 1.94 |
| ETH carry always on | 10.0 / 6.04 / -1.4 | 5.4 / 8.69 | 4.10 / 1.65 |
| SOL carry always on | -2.7 / -0.13 / **-42.5** (FTX 2022 basis blow-out) | 3.7 / 3.39 | |
| (1-k) mix + k BTC/ETH carry, k .25 | 45.8 / 3.20 / -7.1 | 34.2 / 2.72 | 2.96 / 2.34 |
| k .5 | 32.7 / 3.57 / -4.4 | 24.0 / 2.97 | 3.20 / 2.38 |
| k .75 | 20.5 / **4.58** / -2.1 | 14.4 / 3.68 | **3.85 / 2.52** |
| mix alone | 60.0 / 3.01 / -9.7 | 45.0 / 2.60 | 2.83 / 2.31 |

- Raw Sharpe 4 is reached (4.58 full period at 75% carry), **but it is a cash artefact**: carry is ~T-bill + 1-5%, almost no
  variance. Excess of T-bill the blend is 3.85 full / 2.52 OOS; carry's own excess Sharpe fell from ~5.3 (2020-23) to ~1.8
  (2024+) as funding compressed. Same artefact as BIL (sharpe3.py round 10b).
- On margin (the way every other overlay is charged) carry adds nothing: funding ~ margin rate.
- Tail risk not in BTC/ETH history but real: exchange default (FTX), SOL -42% basis blow-out.
- Verdict: no honest Sharpe 4. Carry funded from capital lowers CAGR (60 -> 20%) for a cash-like Sharpe gain.
