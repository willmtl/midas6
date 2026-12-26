# Oil on the main strategy: gates, sleeves, short-oil sleeve (2026-12-26)

Scripts: `engine/experiments/oil/oil_gate.py` (candidates) and `oil_gate2.py` (robustness). Raw output: `oil_gate.txt`, `oil_gate2.txt`.
User asks: "explore oil more", "oil price could change our strategy or gate some of them", "we should probably be short oil rn".
Baseline = adopted main (goal_round6: overlays x0.5 after VIX / VIX3M > 1.05), with weights refit: 66.0% / Sharpe 2.91, IS 73.5 / 3.10, OOS 56.8 / 2.65, DD -11.9%.
Oil inputs, all prior close: WTI spot (FRED DCOILWTICO), OVX (FRED OVXCLS), curve proxy = USO 63d minus USL 63d return (USO holds the front month, USL a 12-month strip).
Goal rule = full and OOS CAGR and Sharpe and ex best 10 days >= main; strict = also IS.

## Round 1: 8 oil conditions x (overlays x0, x0.5, stack x0.5) + 7 sleeves at 5/10/20%

| candidate | full | OOS | ex10 | goal / strict | bootstrap P(better) |
|---|---|---|---|---|---|
| main | 66.0 / 2.91 | 56.8 / 2.65 | 2.65 | | |
| overlays x0 while WTI 63d > +25% (14% of days) | 67.9 / 2.98 | 62.8 / 2.83 | 2.73 | goal | 68% |
| overlays x0.5 while WTI 63d > +25% | 70.1 / 2.94 | 61.2 / 2.72 | 2.69 | strict | 68% |
| overlays x0 while WTI 20d < -15% | 68.0 / 2.92 | 58.4 / 2.66 | 2.66 | strict | 55% |
| overlays x0.5 while OVX > 1.5x its 1y median | 67.7 / 2.92 | 59.5 / 2.67 | 2.67 | strict | 52% |
| overlays x0.5 while WTI 63d < -25% | 66.8 / 2.92 | 58.4 / 2.67 | 2.66 | goal | 49% |
| overlays cut in contango or backwardation | 53-68 / 2.84-2.94 | 2.52-2.72 | | no | |
| stack x0.5 on any oil condition (8) | 51-65 / 2.82-2.93 | 2.42-2.71 | | no | |
| XLE sleeve 5% | 64.6 / 2.88 | 55.2 / 2.66 | 2.62 | no | corr +0.14 |
| USO sleeve 5% | 64.5 / 2.90 | 56.6 / 2.73 | 2.64 | no | corr +0.02 |
| XLE down wheel sleeve 10% | 63.2 / 2.92 | 54.1 / 2.69 | 2.66 | no | corr +0.09 |
| XLE / USO only while backwardated 5-20% | 64.9-65.9 / 2.85-2.93 | | | no | |
| SCO (2x inverse crude, buy-only short oil) 5% / 10% | 60.3 / 2.72, 54.5 / 2.40 | 2.48 / 2.23 | | no | |

Cutting overlays on both a big oil rise and a big oil fall passes. That points to "oil is volatile", not to a direction.

## Round 2: the WTI 63d > +25% overlay cut
- Band (refit): passes at 63d > +15/20/25% and 126d > +30/40% (126d > +40% x0: 69.5 / 2.98, OOS 62.8 / 2.82, bootstrap 77%). It fails at 63d > +30/40%, 42d > +25/30%, and every 126d threshold below +30%. Patchy.
- Fixed main weights (no refit), x0: 65.4 / 2.98 (CAGR below main), IS 69.0 / 3.11, OOS 60.8 / 2.80.
- Placebo, 300 random 63-session gates with the same 14% of days on: real beats 96% on OOS CAGR and Sharpe and 94% on full Sharpe, but only 42% on IS CAGR and 71% on IS Sharpe.
- By year (fixed weights), overlay P&L given up on gated days: 2020 +2.0%, 2021 +1.2%, 2022 +5.3%, 2023 +2.2%, 2024-25 never on, **2026 -7.4%** (main +65.2%, gated +78.1%).
- Main minus gated: 10 biggest gains given up +27.3%, 10 biggest losses avoided +19.8%, net +3.3% over 7 years.
- Today: WTI 63d -12.4%, gate off.

## Verdict
**Refuted as a rule; watch only.** The whole OOS gain is one episode, the 2026 oil rally, when the overlays lost 7.4%. In every earlier year the gate gave up overlay gains. The placebo is beaten only OOS (the 2026 window), not IS. The other passes are coin flips (bootstrap 49-55%).
- No oil sleeve helps. Low correlation does not pay for lower return.
- Short oil via SCO is the worst sleeve tested, and `oil_timing.md` finds no short-oil-now signal.
- Recheck the WTI 63d > +25% cut if a second oil-rally episode hurts the overlays.
