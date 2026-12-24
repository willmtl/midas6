# EWY skew and returns after Korea lifts its short-sale ban (List 12 #77, 2026-12-24)

Script `engine/experiments/korea_short_ban.py`, raw `korea_short_ban.txt`. Data: ThetaData EOD option quotes (EWY, EWT, EWJ, months
around each lift, run under the shared ThetaData slot lock); daily bars. Skew = 30-DTE IV of the ~0.95·S put minus ATM IV
(Black-Scholes on mids, r 4%).

**Events**: 2021-05-03 (partial lift, KOSPI200 / KOSDAQ150 names) and 2025-03-31 (full lift). Controls: EWT (Taiwan), EWJ (Japan).

**Returns from the lift-day open, %:**

| lift | | 5d | 21d | 63d |
|---|---|---|---|---|
| 2021-05-03 | EWY | +3.65 | +3.50 | −1.72 |
| | EWT / EWJ | +0.97 / +1.69 | +0.14 / +0.35 | −0.39 / −1.18 |
| 2025-03-31 | EWY | −4.22 | +4.84 | +34.14 |
| | EWT / EWJ | −6.39 / −9.85 | +0.73 / +5.55 | +22.62 / +9.88 |

**Skew** (vol pts, session −5 → +5 → +21): 2021 EWY 3.35 → 3.55 → 3.78, EWJ 4.84 → 5.15 → 5.14, EWT 5.10 → 5.43 → 4.58: no
EWY-specific change. 2025: the 2 April tariff crash swamps everything (EWT ATM IV 18.6 → 55.4); EWY −5 skew missing, +21 chains
not usable.

- EWY beat both controls over 5d and 21d in 2021, and over 21d/63d vs EWT in 2025, the opposite of a feared sell-off. But n is 2,
  the 2025 window is the tariff shock and Korea's own politics (2025 election rally), so this is not evidence.
- **Verdict: inconclusive (2 events), no skew effect**: nothing to trade in EWY options around a ban lift.
- Unblock/next: a cross-country set of short-ban lifts (2008-09, 2011-12, 2020 Europe/Asia) needs pre-2020 option data we do not have.
