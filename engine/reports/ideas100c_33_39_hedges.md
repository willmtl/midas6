# Ideas 33-39: bought hedges on the main strategy (2026-12-26)

Script: `engine/experiments/ideas100c/n33_39_hedges.py` (harness `bh.py` plus the `n_overlay.py` helpers; Docker, `deck-stack exec backend`).
Each hedge is a new column in the main mix at weight 1. Its premium comes out of the stack. Options are bought at the ask, short legs
are sold at the bid, positions are marked at mid daily, closed at the bid or ask, and settled on the unadjusted close, with $0.65 a
contract. Strikes are picked by Black-Scholes delta. Every hedge also gets a CONTROL row: the same capital is taken from the stack on the
same days, with zero P&L. Kill test: what the hedge paid in the baseline's top-5 drawdowns.

Baseline (rerun main, main weights): 60.3 / 2.66 / -12.4; IS 2020-23 70.5 / 2.93; OOS 2024+ 48.1 / 2.29; without the top 10 days 49.9 / 2.39.
Top-5 baseline drawdowns: 2024-03-04..04-19 -12.4%, 2020-09-01..09-18 -11.6%, 2020-03-03..03-23 -8.9%, 2025-04-02..04-08 -8.5%,
2022-01-13..01-27 -8.1%.

| idea | trades | full CAGR / Sharpe / DD | vs baseline IS / OOS / ex-top10 (CAGR, Sharpe) | max use | verdict |
| --- | ---: | --- | --- | ---: | --- |
| 33 TLT calls, QQQ/TLT corr < -0.3 | 4 | 60.2 / 2.66 / -12.4 | -0.2/-0.00, +0.0/+0.00, -0.1/-0.00 | 98% | killed (fragile, n = 4) |
| 34 drawdown put, 3% under high | 42 | 58.0 / 2.60 / -12.4 | -2.5/-0.06, -2.2/-0.06, -2.1/-0.06 | 98% | killed |
| 34 drawdown put, 4% | 31 | 58.4 / 2.62 / -12.3 | -2.1/-0.04, -1.8/-0.05, -1.7/-0.05 | 98% | killed |
| 34 drawdown put, 5% | 21 | 59.0 / 2.64 / -12.0 | -1.6/-0.03, -1.2/-0.01, -1.2/-0.03 | 98% | killed |
| 35 shares-leg crowding put spread | 2 | 60.0 / 2.65 / -12.4 | -0.7/-0.02, +0.0/+0.00, -0.3/-0.01 | 98% | killed (n = 2) |
| 36 IBIT put spread, funding hot | 2 | 60.2 / 2.66 / -12.4 | +0.0/+0.00, -0.4/-0.01, -0.2/-0.01 | 98% | killed (n = 2) |
| 37 180-DTE 0.05-delta put, flat skew | 25 | 58.9 / 2.63 / -12.2 | -2.0/-0.04, -0.9/-0.01, -1.4/-0.03 | 98% | killed |
| 38 earnings-night 1-DTE put | 28 | 60.2 / 2.66 / -12.4 | -0.1/-0.00, -0.3/-0.01, -0.2/-0.01 | 98% | killed |
| 39 capitulation knife-catch spread | - | - | - | - | blocked (1 entry since IBIT options) |

Every CONTROL row is within 0.1 of the baseline, so in every case the loss comes from the hedge, not from a stack cut. The main
strategy is not margined in any row (max use 98%).

## 33. TLT calls while the 60-day QQQ/TLT correlation is under -0.3

Rule: buy the 0.25-delta, roughly 45-DTE TLT call for 0.2% of equity on the first session of the month, and roll monthly. Quotes are
16:15 `chain_eod`; this was a first look, and the 15:50 fetch was not needed. The gate is on 4% of days (IS 7%, OOS 1%). Only 4 buys,
all in 2020. Per buy median -16 bp of equity, 1 of 4 green, sum -0.43%. In the 2020-09 drawdown it paid -12.8 bp, and it was not on in
the other four. **Verdict: killed.** Cost is greater than payoff, and n = 4 is fragile. Since 2021 the stock-bond correlation is rarely
negative enough to arm it.

## 34. Drawdown-triggered 30-DTE 0.15-delta QQQ put (0.3% of equity)

Main equity (baseline, prior day) 3 / 4 / 5% under its high: buy the put; sell it at a new high or hold it to expiry; buy again while still
under the high.
- 3%: 42 puts, 5% green, sum -10.0% of equity (IS -5.6, OOS -4.4). Top-5 drawdowns: -1, -10, -16, +31, +4 bp.
- 4%: 31 puts, 3% green, sum -8.3%. Top-5: +11, -10, -17, +18, +4 bp.
- 5%: 21 puts, none green, sum -5.9%. Top-5: +41, -10, -17, +18, +5 bp.
- The main drawdowns are short and sharp (8 to 33 sessions), so a put bought after a 3-5% fall is late. It pays only when the drop
  continues for weeks (2024-04, 2025-04). The main mix loses 1.2-2.5 CAGR and 0.01-0.06 Sharpe at every threshold, and max DD moves
  at most 0.4 pt. The result is the same at 3%, 4% and 5%, so it is not a knife-edge. **Verdict: killed.**

## 35. Shares-leg crowding put spread (at least 15 of 20 slots open)

Crowding occurs on 2.2% of days, in 2 episodes, both in 2020. The 14-DTE 0.25/0.10 spreads were sized to the leg's trailing 60-day
QQQ beta times its notional. Both lost: -157 bp in total, +13 bp in the 2020-03 drawdown. The leg's trailing beta has median -0.26 on
the per-slot stream, so a beta-sized hedge is near zero most of the time. **Verdict: killed** (n = 2; no tail gain).

## 36. IBIT 30-DTE 0.25/0.10 put spread when Binance funding is in its top decile

Funding is above its trailing 365-day 90th percentile (prior day) on 7% of days. Since IBIT options started (2024-11-19) that is
21 days in 13 episodes. With one spread at a time, a 30-day hold, and the BTC sleeves required to be on, only 2 spreads were bought
(2024-12, 2026), and both expired worthless: -0.80% of equity. Neither fell in a top-5 drawdown. **Verdict: killed** (n = 2;
the idea's own kill line is fewer than 3 episodes, and only 2 were tradeable).

## 37. 180-DTE 0.05-delta QQQ put when the 25-delta skew is flattest

Skew is the IV of the 0.25-delta put minus the 0.50-delta put on the expiry nearest 30 DTE (`chain_eod` 16:15); median 3.5 vol points.
Flattest decile = under the trailing 252-day 10th percentile (prior day): 14% of days, 91 episodes. Rule: buy at most one put every
21 sessions for 0.25% of equity, and sell at 30 DTE left. Fills are 16:15 `dte450` quotes, because there are no 15:50 quotes past
60 DTE. 25 puts, none green, sum -6.0% (IS -4.6, OOS -1.4). Top-5 drawdowns: +16, -2, 0, 0, +27 bp. A flat skew did not come before
the crashes: 2020-03 and 2025-04 had no put on. **Verdict: killed** (cost greater than payoff in 2020-26).

## 38. 1-DTE 0.10-delta QQQ put on nights when at least 2 of the top 5 report

Uses the point-in-time top 5 from `top100_pit.json` and earnings dates with before-open / after-close timing. 32 such nights;
28 puts bought; 4 had no next-session expiry (2020). There are no earnings files for TSLA, BRK-B or BABA, so nights when they are in
the top 5 are undercounted (shortcut). Next-day QQQ median -0.18%. Put return median -100%; 2 paid off. Net cost
-0.93 bp a month, just inside the 1 bp kill line, but no payoff: 0 bp in every top-5 drawdown, and the yearly sums are negative except
2022 and 2023. **Verdict: killed** (no payoff; the cost is small but buys nothing).

## 39. Knife-catch put spread on the capitulation sleeve

The capitulation sleeve has entered 3 times in total (2020-03-18, 2022-06-15, 2026-12-09), and only once since IBIT options exist.
**Verdict: blocked** (n = 1, under the idea's kill line of 3).

**Net:** no bought hedge pays for itself. Every hedge loses money in total and does not cut the main strategy's drawdowns, which are short
and sharp.
