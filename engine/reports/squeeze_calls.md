# Short-squeeze way in with calls bought on the alarm day (before confirmation): refuted

**Verdict: refuted.** Squeezes are rare (7.5% of alarms IS hit +50% in 10 sessions) but large, so a call bought on the
alarm day should be the convex way in. Log 187 tried call spreads on 101 alarms; log 191 bought calls only after confirmation.
Events: the same 1,993 first-day top-2% alarm events as squeeze_combo (2020+), 1,848 with a 30-60 DTE call. Buy the nearest
expiry in 30-60 DTE, strike nearest delta 0.50 or 0.25 (Black-Scholes from the mid IV) at the closing ask; sell at the bid after
5 / 10 sessions, or earlier once the bid reaches +100% / +300%. ThetaData EOD quotes (cached `studies/squeeze_eod`).
IS 2020-23, OOS 2024+. Script `engine/experiments/squeeze_calls.py`, output `squeeze_calls.txt`.

| | IS mean | OOS mean | mean ex-top 5% | median |
|---|---|---|---|---|
| delta 0.50 hold 5 take +100% (walk-forward pick every year) | -42.2% | -42.4% | -52.9% | -56% / -59% |
| delta 0.25 hold 10 no target | -61.3% | -64.0% | -81.6% / -80.6% | -100% |
| walk-forward next year (n 1,517) | | | -51.0% | -55%, mean -40.6% |

- Spread: the entry spread is 40% of mid at delta 0.50 and 110% at delta 0.25 (closing quotes, likely wider than 15:50).
- Without the spread it is still nothing: mid-to-mid mean +0.4% (delta 0.50, hold 5; median -20%), -3.5% at hold 10. The
  implied vol on alarm names already prices the squeeze odds. The best trades (+3,100%) don't pay for the rest, ex-GME/AMC/BBBY
  and ex-2021 change nothing.
