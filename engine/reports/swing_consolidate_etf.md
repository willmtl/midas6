# Consolidating correlated swing positions into one sector ETF call spread: refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 15`. Output: `swing_options_l12.txt`.
List 12 idea 15.

## Setup
- Pairs: two overlapping 4% day pullback10 swings whose best-fit sector ETF is the same (best 60-day correlation among XLK XLE XLF XLI XLV XLP SMH IWM KRE XOP QQQ SPY), with correlation ≥ 0.6.
- This gives 116 pairs: XLK 56, XLF 53, others 7. 111 are IS and only 5 are OOS, mostly the 2020-21 clusters.
- Replacement: from the second entry until the later exit, swap both stock halves for an ETF ATM / +5% call spread. The spread is bought at the ask and unwound at the bid, using EOD quotes, sized to about the same delta (n = 1 / (0.5 × ETF price)).

## Results (P&L % of the replaced capital)
| | IS n 111 mean / med / worst | OOS n 5 mean / med |
|---|---|---|
| keep both stock halves | 12.65 / 12.82 / -10.60 | 11.33 / 11.63 |
| ETF shares instead | 9.59 / 8.41 / -6.86 | 3.83 / 3.57 |
| ETF call spread | -11.23 / -9.68 / -22.19 | -2.17 / -4.02 |

- Cash released by the spread: 87% of the replaced capital.
- Stock-specific upside lost (stock minus ETF shares): median +2.84%, best +15.67%.

## Verdict
Refuted. The ETF captures only part of the move: it gives up 2.8 pts of median even as shares. The spread loses money, because ETF option quotes at the 16:15 close are very wide. For example, on XLF 2020-04-07 the spread was bid 0.75 / ask 1.62 on a 1.06 width, so it cost 1.24 and exited at 0.11 even though the ETF rose 10%. Even with mid fills, the shares row already shows that stock-specific upside beats the released cash.

## Caveats
- EOD ETF option quotes (16:15) overstate the cost. 15:50 chains exist only for QQQ / SPY / IWM, not for the sector SPDRs.
- OOS n 5.
