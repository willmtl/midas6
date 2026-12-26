# Ideas 4, 6, 8, 11: wheel execution measurements (2026-12-26)

Script: `engine/experiments/ideas100c/n_exec.py` (Docker, `deck-stack exec backend`). Trades are the live stack wheel's, from the
rerun (`stack_var.py` VAR=base: `engine/.cache/studies/n100c_diag_base.json`). That is 153 puts sold, 29 calls sold, 17 assignments, and 55 early closes.
Data, all on disk: `chain1m/QQQ` 1525_* minute quotes (15:25-16:00 on the sale day), `chain_1550/QQQ`, `bars1m_m/QQQ` (1-minute bars with
extended hours), and `dividends/QQQ`. These are measurements against each idea's own kill line, so no mix run was needed.

## 4. Limit ladder (post at the 15:40 mid, step 1 cent a minute toward the bid, cross at the 15:50 bid)

There are 97 wheel put sales with minute quotes, 2020-03 to 2026-12. The 15:50 put bid-ask is a median 4.9% of mid, so the half-spread is 0.76 bp of strike.

| fill rule | gain vs 15:50 bid, median | mean | > 0 | < 0 | IS median | OOS median | worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| conservative (a later minute's bid >= our limit) | +0.15 bp | +0.80 | 52% | 33% | +0.58 | +0.00 | -5.83 |
| touch (limit <= that minute's mid) | +0.58 bp | +0.98 | 60% | 28% | +0.69 | +0.17 | -5.83 |

The losses come from the price drifting away during the 10 minutes before the cross. **Verdict: killed.** Under the conservative fill
the median is +0.15 bp, below the 0.5 bp kill line, and the OOS median is 0. The touch rule clears 0.5 bp only in IS. Quotes only, no
prints: the real queue could be better or worse.

## 6. Put-call parity switch (sell the call and buy shares when the put's spread is wider)

Same 97 sales. The put bid-ask is a median 4.9% of mid; the same-strike call's is 4.8%. The switch rule (put spread > 1.5x call spread)
fires on 26 sales. The synthetic is: call bid + K e^(-rT) - S ask + dividends in the life, minus $0.005 a share a side, minus an extra
stock round trip when the call expires out of the money.
- All sales: the synthetic is a median 10.7 bp of strike below the put bid.
- Switch days: median -2.2 bp; the sum is -70 bp over 26 weeks, which is -0.72 bp per sale week.

**Verdict: refuted.** The synthetic never pays (kill line +0.3 bp a week). Buy-write stock costs and the call's own spread eat the gap.

## 8. Expiry pin (put still open at expiry with QQQ within 0.3% of the strike at 14:00)

There are 3 cases in 6.8 years, 0.4 a year:
- Closing at the 15:50 ask costs a median 7.0 bp of strike in extrinsic.
- No after-hours flips (out of the money at 16:00, in the money by 17:30).
- 2 of the 3 settled in the money at 16:00 anyway.

**Verdict: killed**, under the 5 cases a year line. There is nothing to manage.

## 11. Ex-dividend early assignment on the wheel's calls

Only 4 wheel calls were open over a QQQ ex-date:
- 2 were in the money the session before (2021-12, 2025-12).
- Both had extrinsic of 4.50 and 1.50, well above the dividend of 0.49 and 0.79. Early exercise was not rational.

Dividend at stake is 0 bp a year, so the backtest's no-early-exercise assumption hides nothing. **Verdict: killed** (under the 2 bp a year line).
Logged and stopped.
