# Larry Williams volatility breakout (video 0y8yBvqJyXU, "Tested NQ")

**Rule.** Buy stop at the open + 0.5 × yesterday's range. Sell stop at the open - 0.5 × that range. The stop is the opposite level. Flat at the close.

**What the video claimed** (NQ futures, 5-minute bars, 2021-10 to 2026-11): 946 trades, 54% win, PF 1.29, every year 2022-26 positive, PF 1.28-1.29 for multipliers 0.4-0.7.

**What we assumed.**
- QQQ and SPY regular-session 5-minute bars, 2017-2026.
- One trade a day. A bar touching both triggers counts as a full stop-out.
- 1 bp a side. Returns at 1x.
- Script `engine/experiments/larry_breakout.py`, raw output in `larry_breakout.txt`.

**Results.** `w/o best 5%` is the CAGR with the best 5% of days removed.

| | Trades | Mean | Win | PF | CAGR | w/o best 5% | Max DD | Sharpe |
|---|---|---|---|---|---|---|---|---|
| QQQ k 0.5, all | 1,897 | +3.7bp | 52% | 1.13 | +6.5% | -12.8% | -32.7% | +0.57 |
| QQQ 2017-21 | 951 | -0.0bp | 49% | 1.00 | -0.8% | -17.3% | -32.7% | -0.01 |
| QQQ 2022+ | 946 | +7.5bp | 55% | 1.27 | +14.5% | -8.0% | -13.0% | +1.12 |
| QQQ, video window 2021-10+ | 995 | +6.9bp | 55% | 1.24 | +13.2% | -8.6% | -13.0% | +1.05 |
| QQQ k 0.4 / 0.6 / 0.7 | | +3.9 / +3.4 / +4.1bp | | 1.13 / 1.12 / 1.16 | | | | |
| SPY k 0.5, all | 1,878 | -2.7bp | 49% | 0.89 | -5.3% | -18.6% | -55.3% | -0.51 |
| SPY video window | 988 | +0.6bp | 51% | 1.03 | +0.7% | -14.0% | -13.8% | +0.12 |

- **Robustness.** The result is not sensitive to the multiplier, as the video says.
- **The video's window replicates.** In 2021-10+ QQQ shows PF 1.24 against the claimed 1.29.
- **Before 2022 it is flat or losing.** QQQ by year: 2018 +27%, 2019 -3.5%, 2020 -24%, 2021 -0.5%, then 2022 +30%. SPY loses over the full sample, -43% in 2020.
- **The gain is a few big trend days.** Without the best 5% of days, every slice is deeply negative.
- **It is the same family as our noise-band momentum lead** (see the `noise-band-lead` note). It adds nothing new.

**Verdict.** The video's window replicates on QQQ but the pre-2022 window doesn't, and SPY fails. Not adopted.
