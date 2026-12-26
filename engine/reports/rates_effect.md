# Short- and long-term rate effect on every technique (2026-12-26)

User: "lets study the short term and long term rate effect on all our techniques". Script
`engine/experiments/rates_effect.py`, full output `rates_effect.txt`.

## Setup
- Streams: the main strategy (mix_sweep.md, IS Sharpe >= 3.1 weights), the stack, and every sleeve of `mix_unlevered.py`, long and
  short. Daily, 2020-03 to 2026-12. IS = 2020-23, OOS = 2024+.
- Rates (FRED): 3-month bill (DTB3), 10-year (DGS10), 2-year (DGS10 - T10Y2Y), curve (T10Y2Y).
- Regimes use values known at the prior close:
  - bill level: <1 / 1-4 / >=4%;
  - bill 63-day change: cutting / flat / hiking, +-25 bp;
  - 10-year level: <2 / 2-4 / >=4%;
  - 10-year 63-day change: falling / flat / rising, +-25 bp;
  - curve: inverted / normal.
- What each regime cell shows: Sharpe, Sharpe without that bucket's 5 best days, median day, and the share of the stream's top-5%
  days against the share of days. The verdict rests on the tails, not the mean.
- Same day: returns on the 10% biggest rate rises and falls, plus an OLS beta per +10 bp (sensitivity only, not tradable).
- Gate: hold bills in a stream's worst IS trend bucket when that bucket's IS Sharpe < 0, then read OOS once.

## Bug found: the mix scripts' "bills" earn nothing
`combo_longonly3.py:26` sets `bill = bars('BIL').close.pct_change()`. BIL's close is unadjusted, so its monthly distributions are
dropped, and the series sums to about 0% every year (+0.05%, -0.10%, ..., -0.06%). T-bills actually paid 5% in 2023-24.

This series feeds `combo58_*`, `mix_unlevered`, `mix_sweep`, `ev_ebitda_mix` and the other mix scripts.
- The stack accrues DTB3 on its cash (`engine/backtest.py`), so its stream and the main strategy are **total** returns, not
  excess over bills. The main strategy's CAGR (67.3%) is roughly right.
- Every "excess over bills" Sharpe in those reports is a Sharpe on total return, so it is overstated. Main strategy on real
  excess over DTB3:

| | full | IS | OOS |
|---|---|---|---|
| main strategy Sharpe, on total (as reported) | 2.97 | 3.10 | 2.80 |
| main strategy Sharpe, on excess over bills | 2.81 | 3.00 | 2.54 |

- `mix_unlevered`'s fixed slices left idle money in "bills" that earned 0%, which understates those CAGRs.
- The financing charges inside the legs (`- pos * bill`) also come out as about 0, so the legs carry no funding cost.
- Not fixed in the shared scripts yet. A fix would swap `bill` for `fred('DTB3').shift() / 100 / 252` (or adjusted BIL) and rerun
  the mix reports. The weights and rankings should barely move: the bias is the same on every row.

Everything below uses real excess over DTB3.

## Bill carry (main strategy, by year)
| year | DTB3 | total CAGR | bills | excess CAGR | Sharpe total -> excess |
|---|---|---|---|---|---|
| 2020 | 0.13% | 158.4% | 0.1% | 158.1% | 3.97 -> 3.96 |
| 2021 | 0.05% | 25.8% | 0.0% | 25.7% | 1.49 -> 1.49 |
| 2022 | 2.02% | 69.8% | 2.0% | 66.4% | 3.17 -> 3.06 |
| 2023 | 5.07% | 90.5% | 5.2% | 81.1% | 3.69 -> 3.40 |
| 2024 | 4.97% | 35.9% | 5.1% | 29.3% | 1.87 -> 1.58 |
| 2025 | 4.07% | 70.1% | 4.1% | 63.3% | 3.38 -> 3.13 |
| 2026 | 3.78% | 62.3% | 3.9% | 56.2% | 3.27 -> 3.02 |

The short rate's biggest effect is mechanical. Cash securing the wheel earns the bill rate, which adds about 4-5 points of CAGR at
today's rates and nothing at zero rates. A Fed cutting to 2% takes about 2 points of CAGR off the main strategy with no change in
skill.

## Regimes (excess Sharpe / Sharpe without the bucket's 5 best days)
| stream | bill <1% | 1-4% | >=4% | 10y falling | flat | rising | curve inverted | normal |
|---|---|---|---|---|---|---|---|---|
| main strategy | 2.68 / 2.24 | 3.77 / 3.33 | 2.52 / 2.20 | 2.36 / 1.62 | 3.69 / 3.46 | 2.01 / 1.57 | 2.99 / 2.59 | 2.72 / 2.52 |
| stack | 2.26 / 1.83 | 3.63 / 3.17 | 1.72 / 1.33 | 1.62 / 0.87 | 2.86 / 2.59 | 2.25 / 1.85 | 2.02 / 1.56 | 2.50 / 2.29 |
| shares leg | 0.69 / -0.46 | 1.79 / 0.98 | 0.36 / -0.92 | 0.88 / -0.80 | 1.00 / 0.07 | 0.25 / -0.73 | 0.72 / -0.17 | 0.69 / 0.05 |
| buyback day trade | 0.12 / -1.05 | 1.19 / 0.09 | 1.15 / 0.46 | 0.56 / -0.54 | 1.19 / 0.54 | 0.55 / -0.48 | 1.32 / 0.56 | 0.59 / 0.03 |
| noise band long | 1.50 / 0.80 | 1.10 / -0.03 | 0.75 / -0.08 | 0.91 / -1.05 | 0.70 / 0.09 | 1.65 / 1.04 | 1.62 / 0.91 | 0.77 / 0.25 |
| bull call | 0.74 / -0.58 | 1.21 / 0.23 | 0.64 / -0.39 | 0.87 / -0.95 | 1.34 / 0.69 | 0.18 / -0.72 | 1.11 / 0.27 | 0.62 / -0.16 |
| RSI(2) dip-buy | 1.09 / 0.47 | 0.51 / -0.60 | -0.99 / -1.66 | 1.10 / -0.24 | -0.01 / -0.58 | -0.23 / -1.01 | -0.90 / -1.91 | 0.46 / 0.12 |
| BTC sleeve gated | 1.67 / 1.03 | -0.31 / -2.13 | 0.89 / 0.22 | 0.38 / -1.18 | 1.71 / 1.22 | 0.56 / -0.27 | 1.03 / 0.18 | 1.07 / 0.66 |
| BTC sleeve | 1.67 / 1.03 | -0.31 / -2.13 | 1.07 / 0.46 | 0.86 / -0.52 | 1.72 / 1.24 | 0.49 / -0.35 | 1.26 / 0.49 | 1.08 / 0.67 |
| BTC capitulation | 1.61 / 0.92 | -0.68 / -2.12 | 1.07 / 0.53 | 1.47 / 0.46 | 0.85 / 0.01 | -0.03 / -1.00 | 1.39 / 0.78 | -2.76 / -3.87 |

Days per bucket: bill 555 / 383 / 776; 10-year change 325 / 773 / 616; curve 547 / 1167. The short sleeves are in the txt.

How to read it:
- **Level regimes are one path.** Bill <1% is only 2020-22 (all IS) and >=4% is 2022-26, so a level effect cannot be told apart
  from whatever else happened in those years. The curve was inverted only in 2022-24, and every BTC capitulation buy happened
  then (100% of its top days), because that is when NUPL was below 0. That is coincidence, not a rate effect.
- **Main strategy and stack: no regime breaks them.** Excess Sharpe stays >= 1.6 in every bucket, and >= 0.87 without each
  bucket's 5 best days. Best is a flat 10-year (3.69 / 3.46). Worst is a fast-moving 10-year, in either direction (2.36 falling,
  2.01 rising): rate shocks come with QQQ shocks.
- **Stock and option legs (shares, buyback, bull call) are weakest when the 10-year rises 25+ bp over 63 days.** Without their
  5 best days they drop below 0, and their top days still show up in that bucket at about its share of days. So rising long
  yields thin out the ordinary days while the big winners keep coming. That is a mild headwind, not a signal to switch off.
- **RSI(2) dip-buy** has a negative excess Sharpe at bills >= 4% (-0.99) and with an inverted curve (-0.90). Over 2024+ it earns
  about bills (-0.05). See the gate below.
- **The noise band long side** is the only leg that does best when yields rise or bills are hiking (1.65 / 2.52): it rides trend
  days.

## Same-day rate moves (beta per +10 bp, t)
- Main strategy: -8.3 bp per +10 bp in the 10-year (t -1.8; IS -5.4, OOS -14.4) and -10.9 bp per +10 bp in the 2-year (t -2.5;
  IS -16.0, OOS -2.1). A small duration-like exposure through QQQ, unstable in size between IS and OOS.
- BTC capitulation: -12 bp per +10 bp in the 2-year (t -4.6), entirely IS (OOS +1.9). This is the 2022 rate shock.
- Other legs: |t| < 2.5, and the sign flips between IS and OOS.

## Gate test (worst IS trend bucket to bills, OOS read once)
- Main strategy and stack: no IS bucket below 0, so there is nothing to gate.
- Buyback day trade, skip while bills are being cut: OOS 0.98 -> 1.05, and without the 10 best days -0.28 -> -0.21. Noise.
- Buyback day trade, skip with a normal curve: OOS 0.98 -> 0.10. Refuted.
- RSI(2), skip while bills are hiking: OOS -0.05 -> 0.18, and without the 10 best days -1.17 -> -0.99. Still below bills.
- BTC sleeve gated, skip while bills are hiking: OOS 0.52 -> 0.53. Nothing.

## Verdict
- **No rate gate to adopt.** No technique has a trend regime that is negative in-sample and helps out-of-sample.
- The main strategy holds up through zero rates, the hikes, high rates and the cuts.
- **The short rate matters mostly as carry.** It adds about 4-5 points of CAGR at today's rates. Expect about 2 points less CAGR
  if bills fall to 2%, with skill unchanged.
- **Long rates:** fast 10-year moves in either direction cut the main strategy from about 3.7 to about 2.0-2.4 excess Sharpe.
  The stock and option legs lose their ordinary-day edge when yields rise. Both effects are mild.
- **Reporting fix:** main strategy excess Sharpe is 2.81 (OOS 2.54), not 2.97 (2.80). Correct the `bill` series in the mix scripts
  before the next comparison.
- RSI(2) earned about bills out-of-sample, with or without a rate gate. That is another strike against it (see `rsi2_carveout.md`).

## Not covered
- The stack's separate legs (wheel, calendars, put spreads) are not split out, because the cached data only has the combined stack.
- How option pricing moves with the rate (put premium shrinks as r rises) is not separated from the regime effects.
- Only 2020-26, because option data starts in 2020.
