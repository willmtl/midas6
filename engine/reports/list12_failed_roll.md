# Failed roll: retry next session vs wait for the next original signal (List 12 #6)

Code: `engine/experiments/list12_exec/chain_rules.py`. Data: chain_1550 QQQ 2020-2026, settled on the raw close.

**Test.** Wheel put (7d 0.20, sold at 15:50) every sale day (overlapping). +roll trigger as in `wheel_live.py`: 15:50
spot below the sale-day spot while the put's ask is below the premium; the put is bought back the next session. Assume
the replacement put misses that session. Retry: sell a new 0.20 7d put the session after (at the bid), mark it closed at
the ask on the original expiry, fees in. Wait: flat until the original expiry (when the next original signal comes).

424 of 1747 puts trigger with >= 2 sessions left.

| retry minus wait, $ per contract | n | q10 | q50 | q90 | win | mean |
|---|---|---|---|---|---|---|
| IS, bid/ask + fees | 262 | -205 | +41 | +121 | 68% | -6 |
| OOS, bid/ask + fees | 162 | -213 | +68 | +180 | 73% | +32 |
| IS, mid no fees | 262 | -176 | +49 | +131 | 70% | +9 |
| OOS, mid no fees | 162 | -195 | +76 | +188 | 74% | +40 |
| QQQ down > 1% retry day to original expiry, IS | 60 | -451 | -171 | +19 | 15% | -221 |
| same, OOS | 30 | -523 | -224 | -86 | 0% | -265 |

**Verdict: mixed; retry once is a weak lead, not a rule change.** The retry wins about 70% of the time with a median
+$41 / +$68 per contract, but the left tail is the whole story: when QQQ keeps falling (a fifth of the events) the
retry loses $171-224 median, and the IS mean with real fills is -$6. Waiting gives up premium in calm weeks and dodges
the continuation weeks. No evidence either way strong enough to change the live rule.
