# T+2 vs T+1 settlement after call-aways in a cash account (List 12 idea 27)

Script: `engine/experiments/t1_settlement.py`; raw output: `t1_settlement.txt`.

**Question.** In a cash account, a cash-secured put needs settled cash. Shares called away at expiry settle on d+2 under
T+2 (before 2024-05-28) and on d+1 under T+1. How often does T+1 let the wheel sell its next put a session earlier, and
what is that session worth?

**Method.**
- Replay: the live QQQ wheel on 15:50 chains (the `_cmp_1550_wheel.py` call), 2020-03 to 2026-12.
- Scope: only call-aways block entry. Assignments buy shares, and option trades have settled T+1 since 2021.
- For each call-away followed by a put sale on the next session, compare two puts, both held to expiry on the close:
  - the put actually sold on d+1;
  - the same moneyness and tenor sold on d+2 at the 15:50 bid.

**Results.**
- 18 call-aways (2.6 a year). In 11 of them (1.6 a year) the next put was sold on the very next session. Those are the
  entries T+1 brings forward; the other 7 waited for a signal anyway.

| | n | premium (d+1 vs d+2, % of strike) | P&L gain from selling earlier: median | win | p10 / p90 | sum |
|---|---|---|---|---|---|---|
| IS < 2024 | 6 | 0.478% vs 1.414% | -0.955% | 17% | -1.77% / +0.14% | -5.17% |
| OOS 2024+ | 5 | 0.347% vs 0.212% | +0.154% | 60% | -0.97% / +0.25% | -1.02% |

- Largest gaps: 2023-01-12 -1.95%, 2020-09-25 -1.58%, 2025-11-25 -1.54%. Without the 3 largest, the sum is -1.12% of
  strike and the median is +0.025%.

**Verdict.** No effect worth modeling.
- T+1 moves about 1.6 entries a year forward by one session.
- Selling one session earlier is worth about 0 at the median. The totals come from 3 volatile days going the wrong way
  (the d+2 put happened to be richer, IS 2020-22).
- The backtest's "sell next session" assumption is fine for both regimes. The live account is not constrained by this.
