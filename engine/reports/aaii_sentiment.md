# aaii_sentiment: AAII bull-bear spread as a contrarian signal (video n4sIKJ_sNfs)

Claim: deep pessimism in the AAII weekly survey is a buy signal; euphoria is a warning.

Data:
- Weekly AAII survey, 1987-07 to 2024-06-27. The CSV is the GitHub mirror psinopoli/AAII-Sentiment, because AAII's own file sits behind a login and a bot wall.
- Checked against AAII's records: bear 0.70 on 2009-03-05, bull 0.66 on 1987-08-21.

Test:
- Entry at the close of the session after the Thursday survey date.
- Forward SPY over 4, 13 and 26 weeks, 1993-2024.
- Control: SPY at least 10% below its 252-day high.

Numbers: `aaii_sentiment.txt`. Cells are mean / median / hit rate.

| 4w forward SPY | all | 93-99 | 00-13 | 14-19 | 20-24 |
|---|---|---|---|---|---|
| all weeks | +0.72 / +1.38 / 63% | +1.42 | +0.24 | +0.80 | +1.02 |
| spread <= -20 (n 116) | +1.92 / +3.06 / 72% | +1.32 (n 5) | +1.67 | +2.29 (n 9) | +2.19 |
| spread >= +30 (n 164) | +0.17 / +0.68 / 57% | | | | |
| dd <= -10% and spread > -20 (n 262) | -0.21 / -0.09 / 48% | | | | |

- **It replicates at 4 weeks.** Spread <= -20 beats all weeks by +1.2 points (median +1.7). It does so in 00-13, 14-19 and 20-24; 93-99 has only 5 weeks.
- **It is not just a drawdown proxy.** Drawdown weeks without pessimism do worse than the base rate at 4 weeks. Pessimism without a drawdown (n 37) still does +2.0%.
- **It fades with horizon.** At 13 weeks it is +3.1 vs +2.4. At 26 weeks it is +5.6 vs +4.9, and in 20-24 it trails the base (+7.0 vs +8.4). Bearish >= 50% is worse than the base at 13 and 26 weeks in 00-13 (2008).
- **The signal is very clustered.** 116 weeks, but 2008-09 has 27 and 2022 has 30, so it is about 20 independent episodes. Dropping the 5 best weeks cuts the 13-week mean from +3.1% to +2.1%.
- Euphoria (spread >= +30) lags at 4 weeks (+0.17 vs +0.72) but still makes money. It is not a sell.

**Verdict:** a real but small and clustered 4-week contrarian tilt. Not adopted:
- For the wheel it would be a "sell more puts after a panic" tilt. Raising put delta and leverage in high IV rank is the same timing and is already tested (log line ~1952).
- The data is not freely automatable past 2024-06 (AAII requires membership).
- About 20 episodes is too few to size on.

Worth keeping as context only. If revisited, test it as a put-delta tilt conditional on IV rank, to see whether it adds anything beyond IV.
