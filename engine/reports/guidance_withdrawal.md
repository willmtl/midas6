# Guidance withdrawals (List 9 #5)

Script: `engine/experiments/list9/guidance_withdrawal.py`. Output: `guidance_withdrawal.txt`.

## Setup
- Events: EDGAR full-text 8-K search, 2016-10..2026-11, phrases "withdrawing/withdrew/withdraw its guidance",
  "withdrawing its full-year/financial/previously issued guidance", "suspending its guidance", "withdraw its previously issued".
  One event per ticker per 180 days. px >= 3. 88 events (86 tickers): 66 in the COVID wave (2020-02..2020-06), 17 IS ex-COVID, 5 OOS (2024+).
- Reaction: filing-day close vs prior close. Entry: next open. Forward 5/21/63 sessions minus SPY.
- Control: same tickers' other -5% days with no withdrawal nearby (n 5,131). The planned earnings-gap control (guidance kept)
  was dropped: an EODHD call per ticker; the same-ticker drop control answers the same question.

## Results (medians; means are tail-driven)
| set | n | 5d | 21d | 63d |
|---|---|---|---|---|
| all | 88 | -1.5% | +0.2% | +0.8% |
| COVID wave | 66 | -1.6% | +3.2% | +0.8% |
| ex-COVID IS | 17 | -2.5% | -2.8% (win 29%) | -2.3% |
| ex-COVID OOS | 5 | +2.8% | +5.7% | +3.3% |
| ex-COVID, filing day <= -5% | 10 (8 IS / 2 OOS) | -0.2% | +3.1% | +3.4% |
| control -5% days | 5,131 | -0.2% | -1.1% | -3.1% |

Filing-day reaction: median -1.3% (all), -1.6% ex-COVID.

## Verdict: refuted / unproven
- 75% of events are one cluster (COVID 2020), which drifts down for a week then rebounds with the market recovery: not a repeatable event.
- Ex-COVID IS shows a downward drift (21d -2.8%, 29% win) but OOS (n 5) goes the other way. Fails IS-and-OOS. Puts not priced.
- Control mean is broken (+164% at 5d) by bad split data in some control ticker; medians and ex-top10% means are fine and are what is used.

## What would unblock / improve it
- More non-COVID events: phrase list misses "no longer providing guidance", "will not provide guidance", press releases attached as EX-99 only.
  Wider phrase net + 10-Q text would give n >= 40 ex-COVID.
