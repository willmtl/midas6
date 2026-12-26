# Goal round 12: per-overlay daily sizing (inverse vol, overlay momentum)

Goal: Sharpe >= 3.0 at full CAGR >= main (69.8%), no leverage, no margin. Real bills (DTB3).
Script `engine/experiments/swing_wheel/goal_round12.py`, output `goal_round12.txt`.

Baseline main + VIX gate: full 69.8% / 2.85, IS 79.4 / 3.02, OOS 58.2 / 2.61, ex10 2.58, DD -12.9%.

Each overlay is sized day by day on top of the VIX gate, using prior-day stats. Total capital stays capped at 1 (no margin).
- Inverse vol: x clip(expanding median of 63-day vol / trailing 63-day vol).
- Overlay momentum: x clip(1 + k * trailing 126-day Sharpe / 2, .5, 1.5).

| variant | main weights | keep return refit | main objective refit |
|---|---|---|---|
| inverse vol .5-1.5 | 65.3 / 2.80 | 65.9 / 2.75 | 64.0 / 2.85 |
| inverse vol .5-2 | 65.0 / 2.73 | 64.9 / 2.67 | 61.5 / 2.82 |
| inverse vol .25-2 | 63.5 / 2.70 | 63.8 / 2.64 | 60.3 / 2.80 |
| momentum k .25 | 72.9 / 2.69 | 70.2 / 2.75 | 63.8 / 2.91 |
| momentum k .5 | 74.2 / 2.60 | 70.9 / 2.69 | 61.4 / 2.91 |
| momentum k 1 | 75.3 / 2.58 | 71.1 / 2.70 | 61.6 / 2.92 |

## Verdict
Refuted. Inverse vol cuts the overlays exactly when they pay: OOS falls to 2.2-2.5. Overlay momentum adds return (up to 75%) but adds more vol (DD -15.8%), so Sharpe falls. The momentum refits reach 2.91-2.92 only at 61-64% CAGR. Overlay returns come in bursts, and trailing stats don't predict them.
