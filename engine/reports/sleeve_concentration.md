# Event sleeves without their biggest episode or best year: do they still add to the funded basket? (List 12 #99, 2026-12-24)

Script `engine/experiments/list12_btc/sleeve_concentration.py` (raw `conc.txt` in the working folder).

**Basket**: live stack daily equity (`stack_iter_check.csv`, column "A+3D take 4x, wait", 2020-03 → 2026-12). Each sleeve is funded
from the stack: (1 - w) x stack + w x sleeve. The comparison that matters is against the same stack scaled down to (1 - w) plus cash,
because that has the same Sharpe as the stack alone.

**Sleeves tested** (the two adopted 2026-12-23 sleeves that are episode/event driven; the other event sleeves in `*_rows.csv` are
already refuted and not in the basket):
- Main BTC sleeve 15%: BTC close > close 20d ago AND NUPL (1 - 1/MVRV, Coin Metrics) > its 180d SMA AND +DI(14) > -DI(14), only while
  QQQ > 200d; prior-close signals. Simplified: no Binance long/short filter (2022-03+ only), no x1.5 scaling, fixed 15%.
- OI-reset sleeve 5%: Bybit OI <= its level 30d ago and >= 10% under its 30d max, then 7 days within a 5% range; buy, hold 20d.

"Episode" = one continuous holding spell. "Family" = the whole sleeve is one family (one issuer: BTC), so the question becomes
"does the sleeve still add without its best spells".

## Results (CAGR / Sharpe / max drawdown)

| | IS 2020-23 | OOS 2024+ |
|---|---|---|
| stack alone | 41.8% / 2.11 / -16.4% | 31.5% / 1.69 / -11.9% |
| stack + main 15% | 47.8% / 2.56 / -14.1% | 31.1% / 1.87 / -10.2% |
| ... without its top 1 / 3 IS episodes | 44.0% / 2.42 ; 38.7% / 2.20 | unchanged |
| ... without its top 1 / 3 OOS episodes | unchanged | 28.4% / 1.75 ; 25.5% / **1.61** |
| ... without best year (2020) | 41.0% / 2.34 | unchanged |
| stack x0.85 + cash | 34.8% / 2.11 / -14.1% | 26.4% / 1.69 / -10.2% |
| stack + OI reset 5% | 40.5% / 2.16 / -15.6% | 31.3% / 1.73 / -11.8% |
| ... without its top 1 / 3 OOS episodes | unchanged | 30.8% / 1.71 ; 29.9% / **1.68** |
| ... without best year (2023) | 39.5% / 2.11 | unchanged |
| stack x0.95 + cash | 39.5% / 2.11 / -15.6% | 29.8% / 1.69 / -11.3% |

Concentration: main sleeve 57 spells in the window, top 1 / 3 = 25% / 57% of summed spell returns (top: 2020-12-13 +89%,
2020-10-11 +61%, 2023-10-17 +53%, 2024-10-27 +46%, 2024-02-08 +39%). OI reset 35 spells, top 1 / 3 = 26% / 62% (2023-01-05 +34%,
2026-08-08 +23%, 2025-04-21 +23%). OI reset by year: 2020-22 about 0, 2023 +64%, 2024-26 +21-23% a year.

## Verdict: tail-dependent, keep both but know it

- Both sleeves survive losing their single best spell in either period (main OOS Sharpe 1.75, OI reset 1.71, vs 1.69 for the
  scaled stack) and their best year in IS.
- Neither survives losing its top 3 OOS spells: main 1.61 (below 1.69), OI reset 1.68 (equal). All of the OOS Sharpe gain sits in
  about three spells per sleeve. That is how a trend/breakout sleeve earns (right tail), not proof the sleeves are fake, but it means
  the OOS evidence is about three independent events per sleeve.
- Drawdown benefit of the main sleeve holds without its top spells (max DD -14.1% IS / -10.2% OOS in every variant, the same as the
  cash-scaled stack): the sleeve dilutes risk rather than adding it.
- Not tested: the full live main-sleeve rule (L/S filter, x1.5 scaling, 25%); stack event sides (wheel, 4%-day swing) cannot be split
  by issuer from the saved daily equity, which needs the stack's per-trade log (unblock: dump per-trade rows from stack_wf).
