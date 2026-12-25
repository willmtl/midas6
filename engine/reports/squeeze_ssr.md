# Short-squeeze way in on the SEC Rule 201 short-sale restriction: refuted (the other way round)

**Verdict: refuted as a way in.** Rule 201 triggers when a stock trades 10% under the prior close: for the rest of that day and all
of the next, shorts can only sell above the best bid. On heavily shorted names that should starve the sellers and set off a
bounce or a squeeze. Log 21 (`rule201_puts.py`) tested put pricing after the trigger, never a long entry.
Names with short interest >= 15% of shares, close >= $1, 20-session dollar volume >= $1M, no split, 2020+. Trigger day: low <=
0.9 x prior close. Near miss: low 0.90-0.93 x prior close (no restriction), same names. All: 10% sample of all name-days.
Buy the trigger-day close or the next open; hold 1 / 3 / 5 sessions, stop none / -15%; cost 0.5% round trip >= $5, 1.5% under.
IS 2020-23, OOS 2024+. Script `engine/experiments/squeeze_ssr.py`, output `squeeze_ssr.txt`.

| buy close, no stop, median IS / OOS | hold 1 | hold 3 | hold 5 |
|---|---|---|---|
| Rule 201 trigger (n ~3,700 / 3,500) | -0.9% / -1.3% | -2.3% / -2.4% | -1.8% / -3.1% |
| near miss (n ~5,000 / 5,200) | -1.0% / -1.0% | -1.3% / -1.2% | -1.0% / -1.3% |
| all name-days (sample) | -0.7% / -0.8% | -0.7% / -0.9% | -0.8% / -0.8% |

- Walk-forward (best config by earlier years, always buy close hold 1): next-year median -1.2%, mean ex-top 5% -2.0% (n 5,536);
  ex-2021 and ex-GME/AMC/BBBY the same.
- The restriction does not stop the selling: triggered names fall 1-2 points more than near misses over 3-5 sessions, in both
  halves and ex-top 5%. That is a short-side fact (shorts can still sell on upticks), not a way in. Shorting them would pay
  borrow on >= 15% SI names (often hard to borrow), not tested here.
