# Short-squeeze dip entry (log 198/199 survivor), tested properly: refuted

**Verdict: refuted.** The dip entry (buy 5% under the next open after a top-0.5% alarm name rises >= 25% in 3 sessions; stop -25%,
target +30%, 10 sessions) was the best of 1,908 configs, so its IS / OOS split overstated it. Picked honestly (walk-forward) it loses;
its neighbours flip sign; a realistic fill kills the in-sample half. Script: `engine/experiments/squeeze_dip_test.py`, output
`squeeze_dip_test.txt`. Events: squeeze_entry3 "early" setups on the top-0.5% / top-2% alarms, 2020+ (3,749); Polygon 5-minute bars;
squeeze_entry4 mechanics and costs (0.5% round trip >= $5, 1.5% under).

## (a) Walk-forward (the honest number)
Each year from 2021, choose the dip config (alarm cut, rise trigger, dip 3-10%, stop, target, time; 4,224 configs) with the best median
over all earlier years (n >= 30), trade it that year only.

| year | chosen on earlier years | n | median |
|---|---|---|---|
| 2021 | top-0.5%, +25%, dip 7%, stop -30%, target +40%, 20 sessions | 8 | -25.9% |
| 2022 | top-0.5%, +15%, dip 6%, stop -35%, target +30%, 20 | 44 | -20.0% |
| 2023 | top-0.5%, +25%, dip 10%, stop -30%, target +30%, 20 | 7 | +5.8% |
| 2024 | top-2%, +25%, dip 10%, stop -35%, target +30%, 20 | 17 | -3.7% |
| 2025 | top-0.5%, +25%, dip 6%, stop -35%, target +30%, 20 | 34 | +1.3% |
| 2026 | top-0.5%, +25%, dip 10%, stop -35%, target +30%, 20 | 4 | -36.0% |
| all next-year trades | | 114 | **-11.3%** (win 45%, mean ex-top 5% -6.4%, ex-GME/AMC/BBBY -11.0%) |

## (b) Neighbourhood (one parameter changed, median IS | OOS)
- Dip depth 3% +0.7 | -0.8, 4% +3.3 | +0.2, **5% +3.1 | +2.1**, 6% -1.0 | +2.0, 7% -1.0 | +2.6, 10% -2.0 | +5.2.
- Target: none -3.2 | -2.2, +20% +16.8 | +6.1, **+30% +3.1 | +2.1**, +35% -1.4 | +0.4, +50% -2.9 | -0.3. The median sits on whatever
  target is chosen: a split outcome capped by the target, not an edge (no target loses in both halves).
- Top-2% alarm -0.1 | -4.8; +15% rise trigger -1.6 | -3.9.
- Of 2,100 top-0.5% dip configs, 13% are positive in both halves.

## (c) Fills and (d) robustness, log 198 config
| fill | IS n / median | OOS n / median | OOS mean ex-top 5% |
|---|---|---|---|
| touch the limit | 120 / +3.1% | 76 / +2.1% | +1.4% |
| trade 1% through it | 100 / -1.2% | 60 / +1.3% | -0.4% |

Per year: 2020 +7.5% (n 64), 2021 -4.2%, 2022 -3.3%, 2023 +8.6%, 2024 -1.0%, 2025 +0.9%, 2026 +20.0% (n 14). The IS half is mostly
2020. OOS median, 12-month block bootstrap: 5% -5.2%, 95% +13.0%.

## (e) Forward paper signals (ledger, all still open on 2026-12-24)
ABSI 12-18 filled, +0.6%; LTBR 12-21 filled, +3.8%; CCOI, CLSK, ONDS, YSS: no 5% dip next day (no trade). 2 trades: nothing to judge.

## Takeaway
No tradable way into squeezes remains. The paper ledger costs nothing and keeps running, but it no longer counts as a lead: 30 forward
signals could not overturn a -11% walk-forward median.
