# Stock-and-cash benchmark for the whole options book (list 8 #2)

Script: `engine/experiments/swing_wheel/stack_delta_benchmark.py`. Output: `stack_delta_benchmark.txt`.

**Question.** How much do the live stack's options ('A+3D take 4x, wait') add beyond their equity exposure? The benchmark holds each prior session's dollar delta of the book as QQQ shares and the rest as T-bills.

**Method**
- Every open leg comes from `stack_ns.pkl`: wheel short puts, A, D and H. That is 10,200 leg-sessions.
- Each leg's delta uses the implied vol from its 15:50 mid. 0.4% of leg-sessions have no usable quote; those carry the leg's last good IV.
- Held wheel shares plus the covered call count as 0.90 × equity. That is the wheel sleeve's QQQ beta on held days.
- The benchmark is rebalanced daily to the prior-session dollar delta, net of 1 bp on the notional traded. Total rebalancing cost: 2.75 pt.
- The swing sleeve is left out of both sides.
- Average book delta: +0.31 × equity (median +0.28; 5th–95th percentile −0.38 to +0.97). H contributes −0.24 and the shares +0.43.

## Results

| | stack CAGR / Sharpe / maxDD | benchmark | QQQ |
|---|---|---|---|
| full 2020-26 | 46.2% / 2.34 / −11.0% | 33.9% / 2.18 / −9.3% | 18.9% / 0.81 / −35.6% |
| IS 2020-23 | 48.5% / 2.47 / −8.2% | 37.4% / 2.33 / −8.0% | |
| OOS 2024+ | 43.4% / 2.17 / −11.0% | 29.6% / 1.98 / −9.3% | |

**Excess return (stack − benchmark)**
- Full period: +62.9 pt in total.
- Median day: +3.3 bp (IS +3.4 bp, OOS +2.9 bp).
- The tails are fat both ways: the top 5% of days add +111.6 pt and the worst 5% subtract −112.8 pt. Excluding the top 5% days, the excess is −48.7 pt.
- By year (pt): 2020 +4.2, 2021 −0.2, 2022 +11.5, 2023 +15.9, 2024 +3.0, 2025 +11.9, 2026 +16.7.

**Protection in bad weeks**
- On the 20 worst QQQ weeks, the stack's returns sum to −14.2% and the benchmark's to +2.7%.
- Worst single week: stack −9.07%, benchmark −6.53%.
- Average of each one's own 10 worst weeks: stack −4.72%, benchmark −3.46%.
- Example weeks:
  - 2020-03-20: stack −0.1%, benchmark +3.9%.
  - 2020-03-13: stack +1.6%, benchmark +8.7%.
  - 2025-04-04: stack −5.5%, benchmark −2.2%.
- Why the benchmark gains in crashes: a daily-rebalanced delta copy of the puts behaves like dynamic hedging. As hedge put deltas grow, it shorts more into the fall. It also pays no premium.

## Verdict

**The options earn their keep on return but not on protection.**
- They add about 12 CAGR pt over their own delta, held as shares and cash, in both IS and OOS.
- The edge is a steady premium carry (median day +3 bp; every year except 2021 positive).
- The delta-matched stock-and-cash book protects better in the worst weeks (+2.7% vs −14.2% on the 20 worst QQQ weeks) with a similar maxDD.
- The protection gap is 16.9 pt over the 20 worst QQQ weeks. The two March-2020 weeks account for 11.0 pt of it. Without them the benchmark still leads by about 6 pt.
- So the H/A hedges are not what makes the worst weeks better. The return comes from selling options (wheel puts, D).
- The excess is tail-driven both ways (ex-top-5% days negative), as expected for an options book. Don't read the +62.9 pt sum as a smooth edge.

## Caveats
- The covered-call delta is a fitted constant, not per-day greeks: the dump has no CC legs.
- Daily rebalancing at the close is idealised. Real rebalancing would be less frequent and would lose some of the benchmark's crash convexity.
- Margin and cash needs are ignored.
