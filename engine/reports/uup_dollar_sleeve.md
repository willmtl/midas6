# UUP as a dollar sleeve (shares vs call spreads)

Script: `engine/experiments/uup_dollar_sleeve.py`, output `uup_dollar_sleeve.txt`. Stack = live-stack equity curve (stack_ns.pkl), 2020-03..2026-12.

## Underlying check (UUP shares)
- Daily corr UUP~stack -0.10, UUP~SPY -0.15.
- Worst 10% stack weeks: UUP median +0.39% IS (up 70%), +0.33% OOS (up 56%); all weeks median +0.11/+0.14%.
- Worst 10% stack months: IS median +1.69% (5/5 up), OOS median -0.42% (2/4 up). SPY-worst months still +2.4% OOS (n4).
- Blend vs same cash in T-bills: UUP is indistinguishable from cash.
  w 10%: UUP 28.4% CAGR, Sharpe 1.79, DD -9.4 vs T-bills 28.5%, 1.79, -9.5. OOS DD: UUP -8.7 vs T-bills -8.2.
  w 20%: UUP DD -8.3 vs T-bills -8.4 (all), OOS -8.1 vs -7.2.
  Any drawdown cut comes from holding less stack, not from the dollar.

## Verdict
Refuted at share level: UUP adds nothing over T-bills at the same allocation, and the month-level hedge failed OOS in stack
drawdowns (the stack's 2024+ drawdowns were not dollar-up events). Call spreads not priced (no fetch): a convex version
of a hedge that doesn't pay in the stack's bad months can't beat it after UUP's wide option bid-ask (~$0.05 on $0.2-0.5 premiums).
