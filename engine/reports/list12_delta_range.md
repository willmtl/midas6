# Strike selection by delta range from both quote sides vs mid delta (List 12 #10)

Code: `engine/experiments/list12_exec/delta_range.py`. Data: chain_1550 QQQ 2020-2026, settled on the raw close.

**Test.** Live wheel put: expiry closest to 7 DTE, put nearest 0.20 |delta| at the mid, spread <= 10% of mid. Range
pick: the OTM put whose [|delta| at bid, |delta| at ask] contains 0.20, else whose nearer end is closest, ties to the
narrower range. Both held to expiry.

**Result.** 1747 days; picks differ on 25 (1.4%). Median |delta| range width of the mid pick 0.004 (q90 0.007).

| range minus mid, days they differ, per $100 strike at mid | n | q50 | win |
|---|---|---|---|
| IS | 13 | -0.043 | 38% |
| OOS | 12 | +0.008 | 50% |

Mid pick, all days, per $100 strike at mid: IS median 0.366 win 88%, OOS 0.314 win 87% (the range pick is the same to
three decimals).

**Verdict: refuted, no effect.** QQQ quotes are so tight that the delta range is narrower than the strike grid; the two
rules agree 98.6% of the time and the differences go both ways. Would only matter on wide chains (single names).
