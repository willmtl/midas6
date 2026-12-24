# Wheel call strike after a fast QQQ drop (List 12 #100 follow-up, 2026-12-24)

Script: `engine/experiments/wheel_fast_drop_calls.py` (new `cfloor` option in `engine/experiments/wheel.py`).
Raw output: `wheel_fast_drop_calls.txt`. Stack = live wheel + monthly put spread + double calendar (mid).
Fast drop = QQQ close >= X% under its highest close of the prior 8 sessions; the rule stays on K sessions after the last trigger.

| variant | CAGR / max DD all | IS 2020-23 | OOS 2024+ | 2020 crash | 2022 bear | 2025 tariff | weekly diff vs live, IS (without top 10%) | OOS (without top 10%) |
|---|---|---|---|---|---|---|---|---|
| live rule | 36.6 / -10.5 | 39.4 / -9.8 | 33.2 / -10.5 | +44.1% | +29.7% | +22.3% | 0 | 0 |
| floor at basis, 8% drop, 20 or 60 sessions | 32.8 / -10.4 | 40.1 / -9.8 | 23.9 / -10.4 | +44.1% | +32.6% | +6.0% | +2.1 (+0.0) | -22.0 (-1.1) |
| no calls under basis, 8% drop, 20 sessions | 34.3 / -17.4 | 37.4 / -10.5 | 30.5 / -17.4 | +44.1% | +22.5% | +15.5% | -5.3 (+0.1) | -5.1 (+0.0) |
| no calls under basis, 8% drop, 60 sessions | 34.4 / -20.7 | 37.5 / -20.7 | 30.5 / -18.0 | +44.1% | +0.2% | +15.9% | -2.6 (+1.7) | -5.2 (+0.5) |
| floor / no calls, 10% or 12% drop, 20 sessions; floor 60 sessions | identical to live | | | | | | 0 | 0 |
| no calls under basis, 10% or 12% drop, 60 sessions | 33.4 / -18.3 | 33.5 / -18.3 | 33.3 / -10.5 | +44.1% | +9.8% | +22.4% | -15.9 (+0.1) | +0.4 (+0.1) |
| floor at basis, always | 25.9 / -32.8 | 27.1 / -32.8 | 24.4 / -10.5 | +44.1% | -27.9% | +5.9% | -30.7 (-0.0) | -20.8 (+0.7) |
| no calls under basis, always | 28.0 / -34.3 | 25.0 / -34.3 | 32.0 / -19.7 | +44.1% | -30.3% | +15.9% | -37.8 (-9.4) | -1.1 (+2.6) |

Trigger days: 8% drop 51, 10% 24, 12% 13 (2020-03, 2020-09, 2022-01/06, 2025-04).

## Verdict: refuted
- No variant beats the live rule in both halves. Without the top 10% of weeks every difference is about 0: the effect
  sits in a handful of weeks, and those weeks hurt.
- The synthetic loss (calls sold at the low, exercised on the rebound) does not show up in the live wheel: at 10%/12%
  the rule almost never binds (shares rarely held under basis on a call day right after the drop), and the 2020 crash is
  identical in every variant.
- Where it binds it costs: the floor at basis after an 8% drop gives up 16 points in the 2025 tariff episode (far
  out-of-the-money calls collect little while the stock stalls); holding calls lets shares ride down in 2022
  (drawdown -17% to -21% vs -10%). Always-on versions repeat the older hold_under result (much worse).
- Keep the live call rule. `cfloor` stays in wheel.py (off by default).
