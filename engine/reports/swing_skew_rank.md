# swing_skew_rank: put skew to rank competing 4% day entries (idea batch 3 #2)

Script: `engine/experiments/swing_wheel/swing_skew_rank.py` (`fetch` arg = serial ThetaData chain fetch, THREADS=1);
raw output `engine/reports/swing_skew_rank.txt`, rows `engine/reports/swing_skew_rank_rows.csv`.

## Test
- Trades: pullback10 entry, "4% day" rules, from `engine/.cache/swing_entry.csv`: 164 trades, 157 with a skew reading
  (IS 2019-23 113, OOS 2024+ 44). Entry, exit and returns unchanged.
- Skew on the signal session at 15:50 (NBBO mid, expiration nearest 30 days within 14-60):
  skew = IV(25-delta put) - ATM IV; rel = skew / ATM IV.
- Hypothesis: expensive downside skew means a weaker rebound, so skip those names first when slots are full.

## Result
Across all signals the hypothesis is reversed: expensive puts come with stronger rebounds, not weaker ones.
| skew quintile | n | median r | win | worst | IS mean | OOS mean (n) |
|---|---|---|---|---|---|---|
| q1 cheapest | 32 | +9.3% | 72% | -12.0% | +8.7% | +8.4% (18) |
| q5 most expensive | 32 | +20.0% | 94% | -12.3% | +16.5% | +20.0% (1) |
Rank corr skew vs r: IS +0.28, OOS +0.40. Taking out the top 10% per quintile changes nothing.

The raw level mostly measures the regime: 2020 rel 0.16 (n55), 2024-26 rel 0.01-0.09. Q5 is almost all IS (31 of 32).
Controls for that:
- Within the same day (15 days with 2+ signals, 96 trades): rank corr +0.11 (IS +0.09, OOS +0.19). Weak, same sign.
- Against the name's own history (n75): above own median median +14.4%, win 92%, worst -8.7%; below +18.2%,
  win 80%, worst -12.0%. No clear order.

Slot replay (first come across days, ties broken on the same day; sum of r / S, in sleeve points):
| S | file order | low skew first | high skew first | random 200x p5..p95 |
|---|---|---|---|---|
| 3 | +140.6 | +140.7 | +137.2 | +136.5..+145.3 |
| 5 | +130.5 | +129.4 | +126.2 | +123.9..+132.0 |
| 10 | +84.3 | +82.5 | +85.4 | +79.2..+87.6 |
Every tie-break falls inside the random band, IS and OOS alike. Only 15 days ever had more signals than one.

## Verdict: refuted as a ranking rule
Expensive skew does not mark weaker rebounds. If anything it marks stronger ones, but that is mostly the 2020 regime.
With so few tie days, no ranking can move the sleeve. Keep file order. Not adopted.
