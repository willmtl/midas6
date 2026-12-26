# Short- and long-term rate effect on every technique (2026-12-26, rerun after the bills fix)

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

## Bug found: the mix scripts' "bills" earned nothing (fixed 2026-12-26)
`combo_longonly3.py` set `bill = bars('BIL').close.pct_change()`. BIL's close is unadjusted, so its monthly distributions were
dropped and the series summed to about 0% every year. T-bills actually paid 5% in 2023-24. Now `bill = fred('DTB3')`, prior day,
/100/252, and the parquet `combo_longonly3_S.parquet` is rebuilt. `combo58_shares_entry.py` and `btc_mix58.py` assert a stale
parquet away.

What it changed:
- The stack's stream (`G = g*base - g*bill`) was a total return, not excess. The other legs were already excess: RSI(2) and CEF
  come from `combo_is_fit.py`, which subtracts DTB3. So "excess" Sharpes on the main mix were partly total-return Sharpes.
- The shares leg's financing (`- nopen/20 * bill`) cost about 0. It now costs DTB3.
- CAGRs barely move, because CAGR adds the bill back.
- The first version of this report subtracted DTB3 again from every stream. That double-counted bills on RSI(2) and CEF, and its
  "RSI(2) earns about bills OOS" line was wrong. Every number below is from the rerun on the fixed parquet, with no extra
  subtraction.

| main mix (mix_sweep IS Sharpe >= 3.1 weights of 2026-12-25) | full | IS | OOS |
|---|---|---|---|
| Sharpe as reported before the fix | 2.97 | 3.10 | 2.80 |
| Sharpe on real excess over DTB3 | 2.83 | 3.02 | 2.56 |

The refit and re-score after the fix are in `bills_fix_rescore.md`.

## Bill carry (main strategy, by year)
| year | DTB3 | total CAGR | bills | excess CAGR | Sharpe total -> excess |
|---|---|---|---|---|---|
| 2020 | 0.13% | 158.5% | 0.1% | 158.1% | 3.97 -> 3.96 |
| 2021 | 0.05% | 25.7% | 0.0% | 25.6% | 1.49 -> 1.48 |
| 2022 | 2.02% | 70.7% | 2.0% | 67.2% | 3.21 -> 3.09 |
| 2023 | 5.07% | 91.3% | 5.2% | 81.9% | 3.74 -> 3.45 |
| 2024 | 4.97% | 36.6% | 5.1% | 30.0% | 1.90 -> 1.61 |
| 2025 | 4.07% | 70.6% | 4.1% | 63.8% | 3.40 -> 3.14 |
| 2026 | 3.78% | 62.9% | 3.9% | 56.9% | 3.29 -> 3.04 |

The short rate's biggest effect is mechanical. Cash securing the wheel earns the bill rate, which adds about 4-5 points of CAGR at
today's rates and nothing at zero rates. A Fed cutting to 2% takes about 2 points of CAGR off the main strategy with no change in
skill.

## Regimes (excess Sharpe / Sharpe without the bucket's 5 best days)
| stream | bill <1% | 1-4% | >=4% | 10y falling | flat | rising | curve inverted | normal |
|---|---|---|---|---|---|---|---|---|
| main mix | 2.68 / 2.24 | 3.79 / 3.36 | 2.56 / 2.24 | 2.37 / 1.63 | 3.73 / 3.50 | 2.02 / 1.58 | 3.04 / 2.64 | 2.73 / 2.53 |
| stack | 2.26 / 1.83 | 3.65 / 3.18 | 1.74 / 1.35 | 1.61 / 0.86 | 2.89 / 2.62 | 2.26 / 1.86 | 2.06 / 1.59 | 2.50 / 2.30 |
| shares leg | 0.69 / -0.45 | 2.51 / 1.82 | 1.21 / 0.41 | 1.04 / -0.55 | 1.54 / 0.93 | 0.71 / -0.15 | 1.99 / 1.37 | 0.87 / 0.30 |
| buyback day trade | 0.13 / -1.05 | 1.32 / 0.26 | 1.35 / 0.72 | 0.71 / -0.36 | 1.31 / 0.69 | 0.66 / -0.33 | 1.51 / 0.79 | 0.68 / 0.14 |
| noise band long | 1.53 / 0.83 | 1.77 / 0.83 | 1.49 / 1.25 | 1.25 / -0.23 | 1.44 / 0.94 | 2.25 / 1.76 | 2.55 / 2.06 | 1.14 / 0.81 |
| bull call | 0.74 / -0.58 | 1.33 / 0.37 | 0.74 / -0.24 | 0.89 / -0.93 | 1.42 / 0.84 | 0.25 / -0.63 | 1.26 / 0.46 | 0.64 / -0.13 |
| RSI(2) dip-buy | 1.12 / 0.51 | 1.51 / 0.60 | 0.46 / -0.07 | 2.01 / 0.98 | 0.74 / 0.24 | 0.61 / -0.06 | 0.75 / 0.02 | 0.99 / 0.68 |
| BTC sleeve gated | 1.67 / 1.03 | -0.06 / -1.78 | 1.07 / 0.44 | 0.49 / -1.02 | 1.81 / 1.35 | 0.64 / -0.18 | 1.23 / 0.43 | 1.14 / 0.73 |
| BTC sleeve | 1.67 / 1.03 | -0.06 / -1.78 | 1.24 / 0.66 | 0.96 / -0.39 | 1.82 / 1.36 | 0.57 / -0.25 | 1.44 / 0.71 | 1.15 / 0.74 |
| BTC capitulation | 1.85 / 1.21 | 0.20 / -1.04 | 1.31 / 0.81 | 1.66 / 0.69 | 1.09 / 0.35 | 0.20 / -0.73 | 1.56 / 0.98 | 1.08 / 0.61 |

Days per bucket: bill 555 / 383 / 776; 10-year change 325 / 773 / 616; curve 547 / 1167. The short sleeves are in the txt.

How to read it:
- **Level regimes are one path.** Bill <1% is only 2020-22 (all IS) and >=4% is 2022-26, so a level effect cannot be told apart
  from whatever else happened in those years. The curve was inverted only in 2022-24, and every BTC capitulation buy happened
  then (100% of its top days), because that is when NUPL was below 0. That is coincidence, not a rate effect.
- **Main strategy and stack: no regime breaks them.** Excess Sharpe stays >= 1.6 in every bucket, and >= 0.86 without each
  bucket's 5 best days. Best is a flat 10-year (3.73 / 3.50). Worst is a fast-moving 10-year, in either direction (2.37 falling,
  2.02 rising): rate shocks come with QQQ shocks.
- **Stock and option legs (shares, buyback, bull call) are weakest when the 10-year rises 25+ bp over 63 days.** Without their
  5 best days they drop below 0, and their top days still show up in that bucket at about its share of days. So rising long
  yields thin out the ordinary days while the big winners keep coming. That is a mild headwind, not a signal to switch off.
- **RSI(2) dip-buy** is weakest at bills >= 4% (0.46 / -0.07) and best when the 10-year falls (2.01). It stays above 0 in every
  bucket. The first version said it went negative and earned only bills OOS; that came from subtracting bills twice.
- **The noise band long side** is the only leg that does best when yields rise or bills are hiking (2.25 / 3.08): it rides trend
  days.

## Same-day rate moves (beta per +10 bp, t)
- Main strategy: -8.3 bp per +10 bp in the 10-year (t -1.8; IS -5.4, OOS -14.4) and -10.9 bp per +10 bp in the 2-year (t -2.5;
  IS -16.0, OOS -2.1). A small duration-like exposure through QQQ, unstable in size between IS and OOS.
- BTC capitulation: -12 bp per +10 bp in the 2-year (t -4.6), entirely IS (OOS +1.9). This is the 2022 rate shock.
- Other legs: |t| < 2.7, and the sign flips between IS and OOS (CEF cheap -11 bp per +10 bp in the 10-year, t -2.6, IS mostly).

## Gate test (worst IS trend bucket to bills, OOS read once)
- Main strategy and stack: no IS bucket below 0, so there is nothing to gate.
- Buyback day trade, skip while bills are being cut: OOS 1.16 -> 1.21, and without the 10 best days -0.03 -> 0.01. Noise.
- Buyback day trade, skip with a normal curve: OOS 1.16 -> 0.21. Refuted.
- RSI(2): no IS bucket below 0, so there is nothing to gate.
- BTC sleeve gated, skip while bills are hiking: OOS 0.71 -> 0.71. Nothing.

## Verdict
- **No rate gate to adopt.** No technique has a trend regime that is negative in-sample and helps out-of-sample.
- The main strategy holds up through zero rates, the hikes, high rates and the cuts.
- **The short rate matters mostly as carry.** It adds about 4-5 points of CAGR at today's rates. Expect about 2 points less CAGR
  if bills fall to 2%, with skill unchanged.
- **Long rates:** fast 10-year moves in either direction cut the main strategy from about 3.7 to about 2.0-2.4 excess Sharpe.
  The stock and option legs lose their ordinary-day edge when yields rise. Both effects are mild.
- **Reporting fix (done):** main mix excess Sharpe is 2.83 (OOS 2.56), not 2.97 (2.80). The `bill` series is fixed; see
  `bills_fix_rescore.md` for the refit.
- RSI(2) earns an OOS excess Sharpe of 1.12 on its own. Inside the main strategy it is still not worth a slice
  (`bills_fix_rescore.md`).

## Not covered
- The stack's separate legs (wheel, calendars, put spreads) are not split out, because the cached data only has the combined stack.
- How option pricing moves with the rate (put premium shrinks as r rises) is not separated from the regime effects.
- Only 2020-26, because option data starts in 2020.
