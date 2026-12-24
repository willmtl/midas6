# beat_drop: beat EPS but fell >= 5% (video 2xHsRbm_xiQ)

Claim: in 13,098 US events over 25 years where a stock beat estimates yet fell >= 5%, the sell-off continues: about -0.7% excess at 3 months, t -4, and under half outperform.

Test:
- Data: EODHD earnings + cached daily bars, 3,317 tickers (delisted names included where cached), 96,361 events from 2000, price >= $5.
- Reaction: close(R+1) / close(R-1) - 1.
- Forward: excess vs SPY from close(R+1) over 5 / 20 / 60 sessions.
- The pool is not a clean CRSP universe, so the comparison is relative to other events in the same pool.

Numbers: `beat_drop.txt`.

| 20d / 60d mean excess | all | 00-13 | 14-19 | 20-23 | 24+ |
|---|---|---|---|---|---|
| beat & drop <= -5% (n 9,812) | -0.24 / +0.12 | +0.22 / +1.73 | -0.45 / -0.41 | -0.47 / -0.16 | -0.05 / +0.08 |
| beat & up >= 0 | +0.04 / +0.17 | +0.39 / +1.27 | -0.03 / -0.24 | -0.15 / +0.15 | +0.02 / -0.34 |
| miss & drop <= -5% | -0.38 / -0.51 | | | | |
| all events (base rate) | -0.19 / -0.32 | +0.14 / +1.14 | -0.27 / -0.71 | -0.40 / -0.62 | -0.13 / -0.78 |

- **Against all events, beat-and-drop is no worse.** At 60 days it is better (+0.12% vs -0.32%). At 20 days it is about the same (-0.24% vs -0.19%), t -1.9.
- The video's "under half outperform" is true here too (46%), but it is true of every bucket: medians are negative because single-stock excess returns are right-skewed. It is not specific to beat-and-drop.
- The only consistent tilt is about -0.2 to -0.3 points at 20 days vs beat-and-up in 14-19 and 20-23. It is gone at 60 days and in 24+.

**Verdict:** refuted in our data. There is no beat-and-drop continuation beyond the pool's base rate. Not useful as a flagship veto.

Caveat: this isn't CRSP. Coverage is what EODHD and our cache hold, and the per-bucket t ignores clustering on the same dates.
