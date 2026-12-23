# GDX put + GLD call after an oil shock with gold flat

**Prior work:** RESEARCH_LOG ~7522.

**Idea:** An oil spike with flat gold raises miners' costs, so GDX should lag GLD. The trade is a GDX put plus a GLD call.

**Test:** `engine/experiments/gdx_gld_oil_shock.py`, output in `gdx_gld_oil_shock.txt`.
- Shock day: USO |z| > 2 with GLD |z| < 0.5, de-clustered by 5 sessions, 2006-2026.
- Measures GDX − beta×GLD over 1/5/10/20 sessions. The control is all days.

**Result:** Oil UP (n39) goes the wrong way: GDX beats beta×GLD.

| horizon | mean | median | t | IS | OOS |
|---|---|---|---|---|---|
| 5d | +92 | +139 | 1.80 | +209 | +229 (n5) |
| 20d | +151 | | 1.17 | +380 | +310 |

- Oil DOWN (n51), 20d: −40 mean, −88 median, t −0.5; IS −249, OOS +171. Unstable.
- Control (all days), 20d: −67 bp, t −7.7. GDX drifts below beta×GLD in general.

**Verdict:** Refuted. The shocks add nothing in the hypothesized direction, and the opposite (GDX up) has only n10/n5 in IS/OOS, too thin to trade.
