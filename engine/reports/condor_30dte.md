# 30 DTE SPY iron condor (video BlvQLYEz3JY, "Backtest Everything")

**The video's pick, from about 100 configurations.** SPY, about 30 DTE, short strikes at 10 delta, wide wings. Enter only when VIX is 15-25. Take profit at 50% of the credit, no stop. Claimed +$18,186 over 5 years. 16 delta claimed +$16,561, 20 delta +$502, and low VIX (8-15) lost money.

**What we assumed.**
- Data: our cached 15:50 SPY chains, 2020-01 to 2026-12.
- One condor at a time. Wings at 5 delta.
- Fills halfway between mid and the far side, plus $0.65 per contract per leg.
- VIX proxy: ATM IV of the 30 DTE chain.
- Return is on risk.
- Script `engine/experiments/condor_30dte.py`, raw output in `condor_30dte.txt`.

| Config | Trades | Mean on risk | Median | Win | w/o best 5% | Worst | $ per lot, 7 years |
|---|---|---|---|---|---|---|---|
| **Video: 10d, 5d wings, VIX 15-25, 50% target** | 82 | -0.9% | +4.5% | 89% | -1.4% | -100% | +135 |
| same, 2020-22 | 43 | -4.5% | +4.4% | 84% | -5.2% | -100% | -2,742 |
| same, 2023+ | 39 | +3.1% | +4.6% | 95% | +2.9% | -27% | +2,877 |
| no VIX filter | 125 | +1.2% | +4.0% | 92% | +0.8% | -100% | +3,810 |
| VIX < 15 only | 81 | +0.4% | +3.7% | 90% | +0.0% | -50% | +1,106 |
| VIX >= 25 only | 26 | +2.9% | +5.0% | 92% | +2.6% | -38% | +1,329 |
| 16 delta | 78 | +0.4% | +6.1% | 85% | -0.1% | -100% | +2,342 |
| 20 delta | 76 | +1.4% | +7.0% | 84% | +0.7% | -100% | +4,426 |
| 3 delta wings | 85 | +1.0% | +3.3% | 92% | +0.6% | -56% | +3,331 |
| hold to expiry | 56 | +3.1% | +6.4% | 86% | +2.8% | -32% | +2,707 |
| 25% target | 110 | -0.7% | +2.3% | 91% | -1.0% | -100% | -299 |

- **Video config.** A typical win is +4.5% of risk ($1.1 credit against about $14 at risk). Two full losses, Feb 2020 (COVID) and Apr 2022, wipe out about 40 wins. Total: $135 a lot in 7 years. Every year from 2023 is positive, but those years had no crash.
- **None of the video's findings hold on our data.** The VIX 15-25 filter is the worst of the filter choices, not the best. 20 delta is not break-even; it is the best of the deltas. The 50% target is worse than holding to expiry (+3.1% a trade).
- **Every variant is small.** The best (hold to expiry) makes about $390 a lot a year on about $1,400 of buying power. The earlier condor and short-premium tests showed the same thin edge.

**Verdict.** Refuted. Near zero after costs, and the video's chosen settings are curve fit. Not adopted.
