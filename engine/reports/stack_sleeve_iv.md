# IV as the tie-break for the 4% up-day top-100 swing sleeve (2026-12-24)

User: Barchart IV screeners (highest IV, IV trend rising, IV range high, IV rank/percentile high, unusual activity), then "do it" on the
one open use: implied volatility as the tie-break when the sleeve has more signals than free slots.

Code: `engine/experiments/swing_wheel/stack_sleeve_iv.py`, output `stack_sleeve_iv.txt`.
- Trades: current sleeve file (`swing_entry.csv`, pullback-10% entry, +20% / 21 sessions / no stop), 5 slots x 6%, live stack
  (wheel + 3 double calendars when VIX > 13 + both put spreads), same `sleeve()` as `stack_mix_new.py`.
- IV: ATM ~30 DTE IV at the last month-end at least 3 days before entry (`backend/_iv_month`, copied to `engine/.cache/iv_month`).
  IV rank = percentile vs the name's own last 12 month-ends.
- Data gap: 35 of 84 month-end files are empty (mid-2020 to Apr 2023), so 62% of trades have IV and IV rank exists only 2024+.

## How often the tie-break decides anything

162 trades, only 15 entry days with more than one signal, and 73 trades taken. Any order swaps 2-3 trades out of 73.

| order | full CAGR / Sharpe / maxDD | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| stack alone | 46.24 / 2.35 / -10.91 | 48.53 / 2.48 / -8.24 | 43.32 / 2.18 / -10.91 |
| + sleeve, file order (current) | 49.34 / 2.45 / -11.06 | 52.73 / 2.57 / -8.24 | 45.05 / 2.29 / -11.06 |
| + sleeve, high IV first | 49.65 / 2.46 / -11.06 | 52.99 / 2.58 / -8.24 | 45.44 / 2.30 / -11.06 |
| + sleeve, low IV first | 49.34 / 2.45 / -11.06 | 52.99 / 2.58 / -8.24 | 44.75 / 2.29 / -11.06 |
| + sleeve, high IV rank first | 49.37 / 2.45 / -11.06 | 52.73 / 2.57 / -8.24 | 45.12 / 2.29 / -11.06 |
| + sleeve, 5 random orders | 49.27-49.50 / 2.45 | 52.68-52.99 / 2.57-2.58 | 44.63-45.19 / 2.28-2.29 |

High IV first is +0.3 CAGR, inside the random-order range from 3 swapped trades. Noise.

## Per trade by IV tercile (n, mean %, share <= -10%, share >= +20%)

| tercile | IS 2020-23 | OOS 2024+ |
|---|---|---|
| low IV | 18, +17.9, 0%, 67% | 16, +8.9, 6%, 12% |
| mid IV | 18, +14.5, 0%, 50% | 14, +14.4, 0%, 57% |
| high IV | 18, +16.8, 6%, 72% | 14, +12.8, 0%, 57% |

Low IV is the best tercile IS and the worst OOS: no stable order. IV rank (OOS only): 31% / 50% / 43% hit +20%, no order.

## Verdict

Refuted. Slots are almost never contested, so no tie-break (IV or anything else) can move the sleeve; IV doesn't sort trades either.
Keep the current file order.

## The other Barchart screens

- IV rank/percentile high: this test plus Sharpe-3 round 22 (IV level, IV premium, skew): refuted.
- Unusual options activity (volume vs open interest): Sharpe-3 round 30 (option/stock volume, signed flow, pre-earnings flow): refuted.
- IV range high / highest IV: see `barchart_high_iv_scanner.md`.
- IV trend rising (month-to-month change in single-stock IV, An-Ang-Bali-Cakici 2014): not tested. *Blocked*: the month-end
  IV cache is empty for 35 of 84 months (2020-05..2023-04), so only ~30 OOS months; refetching needs ThetaData time.
